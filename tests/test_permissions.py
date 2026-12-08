import json

from claude_bridge.permissions import PermissionProfileStore


def _store(tmp_path):
    return PermissionProfileStore(
        store_path=tmp_path / "profiles.json",
        settings_path=tmp_path / "settings.json",
    )


def test_init_defaults_creates_normal_profile(tmp_path):
    store = _store(tmp_path)
    created = store.init_defaults()
    assert "normal" in created
    assert "normal" in store.list_profiles()


def test_add_and_remove_rule(tmp_path):
    store = _store(tmp_path)
    store.init_defaults()
    assert store.add_rule("normal", "allow", "Bash(*)") is True
    assert "Bash(*)" in store.get_profile("normal")["allow"]
    # adding the same rule twice is a no-op
    assert store.add_rule("normal", "allow", "Bash(*)") is False
    assert store.remove_rule("normal", "allow", "Bash(*)") is True
    assert "Bash(*)" not in store.get_profile("normal")["allow"]


def test_add_rule_unknown_profile(tmp_path):
    store = _store(tmp_path)
    assert store.add_rule("does-not-exist", "allow", "Bash(*)") is False


def test_activate_writes_settings_and_backs_up(tmp_path):
    store = _store(tmp_path)
    store.init_defaults()
    store.save_profile("wide", {"description": "wide open", "allow": ["Bash(*)"], "deny": []})

    # Simulate a pre-existing settings.json
    store.settings_path.write_text(
        json.dumps({"permissions": {"allow": ["Read"]}}), encoding="utf-8"
    )

    assert store.activate("wide") is True
    live = json.loads(store.settings_path.read_text(encoding="utf-8"))
    assert live["permissions"]["allow"] == ["Bash(*)"]
    assert store.active_profile_name() == "wide"


def test_activate_unknown_profile_fails(tmp_path):
    store = _store(tmp_path)
    assert store.activate("nope") is False


def test_deactivate_restores_backup(tmp_path):
    store = _store(tmp_path)
    store.init_defaults()
    store.save_profile("wide", {"description": "wide open", "allow": ["Bash(*)"], "deny": []})
    store.settings_path.write_text(
        json.dumps({"permissions": {"allow": ["Read"]}}), encoding="utf-8"
    )
    store.activate("wide")
    store.deactivate()

    live = json.loads(store.settings_path.read_text(encoding="utf-8"))
    assert live["permissions"]["allow"] == ["Read"]
    assert store.active_profile_name() == "normal"


def test_profile_switches_preserve_backup_and_new_cycle_recaptures_it(tmp_path):
    store = _store(tmp_path)
    store.init_defaults()
    store.save_profile("wide-1", {"allow": ["Bash(*)"], "deny": []})
    store.save_profile("wide-2", {"allow": ["Bash(*)", "Write(*)"], "deny": []})

    original = {"allow": ["Read"], "deny": ["Bash(rm:*)"], "defaultMode": "ask"}
    store.settings_path.write_text(
        json.dumps({"permissions": original}), encoding="utf-8"
    )

    assert store.activate("wide-1") is True
    assert store.activate("wide-2") is True
    store.deactivate()

    live = json.loads(store.settings_path.read_text(encoding="utf-8"))
    assert live["permissions"] == original
    assert store.status()["has_backup"] is False

    next_original = {"allow": ["Read", "Grep"], "defaultMode": "plan"}
    store.settings_path.write_text(
        json.dumps({"permissions": next_original}), encoding="utf-8"
    )
    assert store.activate("wide-1") is True
    store.deactivate()

    live = json.loads(store.settings_path.read_text(encoding="utf-8"))
    assert live["permissions"] == next_original


def test_sync_from_live_settings(tmp_path):
    store = _store(tmp_path)
    store.init_defaults()
    store.settings_path.write_text(
        json.dumps({"permissions": {"allow": ["Read", "Grep"], "deny": ["Bash(rm:*)"]}}),
        encoding="utf-8",
    )
    profile = store.sync_from_live_settings()
    assert profile["allow"] == ["Read", "Grep"]
    assert profile["deny"] == ["Bash(rm:*)"]


def test_status_reports_sync_state(tmp_path):
    store = _store(tmp_path)
    store.init_defaults()
    status = store.status()
    assert status["active_profile"] == "normal"
    assert status["has_backup"] is False


def test_persists_across_instances(tmp_path):
    store_path = tmp_path / "profiles.json"
    settings_path = tmp_path / "settings.json"
    store1 = PermissionProfileStore(store_path=store_path, settings_path=settings_path)
    store1.init_defaults()
    store1.add_rule("normal", "deny", "Bash(rm:*)")

    store2 = PermissionProfileStore(store_path=store_path, settings_path=settings_path)
    assert "Bash(rm:*)" in store2.get_profile("normal")["deny"]


def test_typed_profile_boundary_preserves_settings_extensions_and_rule_noops(tmp_path):
    store = _store(tmp_path)
    original = {"permissions": {"allow": ["Read"], "defaultMode": "ask"},
                "extra": {"enabled": True, "values": [1, None]}}
    store.settings_path.write_text(json.dumps(original), encoding="utf-8")
    store.save_profile("minimal", {})
    assert store.add_rule("minimal", "unknown", "Read") is False
    assert store.remove_rule("minimal", "unknown", "Read") is False
    assert store.status()["in_sync"] is None
    assert store.activate("minimal") is True
    live = json.loads(store.settings_path.read_text(encoding="utf-8"))
    assert live == {"permissions": {"defaultMode": "ask"}, "extra": original["extra"]}
    store.deactivate()
    assert json.loads(store.settings_path.read_text(encoding="utf-8")) == original
