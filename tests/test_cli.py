from __future__ import annotations

import json
from pathlib import Path

import pytest

from claude_bridge import cli


@pytest.mark.parametrize(
    "argv",
    (
        ["doctor"],
        ["chat", "hello"],
        ["torch", "status"],
        ["torch", "acquire"],
        ["torch", "release"],
        ["permissions", "list"],
        ["permissions", "init"],
        ["permissions", "activate", "normal"],
        ["permissions", "deactivate"],
        ["permissions", "status"],
    ),
)
def test_documented_cli_surface_remains_parseable(argv):
    args = cli.build_parser().parse_args(argv)

    assert callable(args.func)


def test_help_lists_required_subcommands(capsys):
    with pytest.raises(SystemExit) as exc_info:
        cli.build_parser().parse_args(["--help"])

    assert exc_info.value.code == 0
    help_text = capsys.readouterr().out
    for command in ("doctor", "chat", "torch", "permissions"):
        assert command in help_text


def test_command_is_required(capsys):
    with pytest.raises(SystemExit) as exc_info:
        cli.build_parser().parse_args([])

    assert exc_info.value.code == 2
    assert "the following arguments are required: command" in capsys.readouterr().err


@pytest.mark.parametrize("argv", (["doctor"], ("doctor",), None))
def test_main_accepts_explicit_sequences_and_process_argv(monkeypatch, argv):
    monkeypatch.setattr(cli.sys, "argv", ["claude-bridge", "doctor"])
    monkeypatch.setattr(cli, "find_claude_cli", lambda: None)
    assert cli.main(argv) == 1


@pytest.mark.parametrize(
    ("discovered_path", "expected_exit"),
    (
        (Path("C:/tools/claude.exe"), 0),
        (None, 1),
    ),
)
def test_doctor_reports_discovery_without_launching_claude(
    monkeypatch, capsys, discovered_path, expected_exit
):
    monkeypatch.setattr(cli, "find_claude_cli", lambda: discovered_path)

    assert cli.main(["doctor"]) == expected_exit
    expected_text = str(discovered_path) if discovered_path else "NOT FOUND"
    assert expected_text in capsys.readouterr().out


def test_torch_actions_dispatch_with_expected_exit_codes(monkeypatch, tmp_path, capsys):
    calls = []

    class FakeTorch:
        acquire_result = (True, "torch acquired")
        holder = "host-a"
        release_result = True

        def __init__(self, db_path, session_type):
            calls.append((Path(db_path), session_type))

        def current_holder(self):
            return self.holder

        def acquire(self):
            return self.acquire_result

        def release(self):
            return self.release_result

    monkeypatch.setattr(cli, "SessionTorch", FakeTorch)
    db_path = tmp_path / "state" / "torch.db"
    base = ["--db", str(db_path), "--session-type", "test"]

    assert cli.main(["torch", "status", *base]) == 0
    assert "host-a" in capsys.readouterr().out

    assert cli.main(["torch", "acquire", *base]) == 0
    assert "torch acquired" in capsys.readouterr().out

    FakeTorch.acquire_result = (False, "acquire failed")
    assert cli.main(["torch", "acquire", *base]) == 1
    assert "acquire failed" in capsys.readouterr().out

    assert cli.main(["torch", "release", *base]) == 0
    assert "released" in capsys.readouterr().out

    FakeTorch.release_result = False
    assert cli.main(["torch", "release", *base]) == 0
    assert "was not held by this host" in capsys.readouterr().out
    assert calls == [(db_path, "test")] * 5


def test_permission_actions_use_only_the_injected_store(monkeypatch, tmp_path, capsys):
    calls = []

    class FakeStore:
        activate_result = True

        def __init__(self, store_path):
            calls.append(Path(store_path))

        def list_profiles(self):
            return {"normal": {"description": "safe defaults"}}

        def active_profile_name(self):
            return "normal"

        def init_defaults(self):
            return ["normal"]

        def activate(self, name):
            assert name == "normal"
            return self.activate_result

        def deactivate(self):
            return None

        def status(self):
            return {"active_profile": "normal", "in_sync": True}

    monkeypatch.setattr(cli, "PermissionProfileStore", FakeStore)
    store_path = tmp_path / "state" / "profiles.json"
    base = ["--store", str(store_path)]

    assert cli.main(["permissions", "list", *base]) == 0
    assert "normal [active]: safe defaults" in capsys.readouterr().out

    assert cli.main(["permissions", "init", *base]) == 0
    assert "created: normal" in capsys.readouterr().out

    assert cli.main(["permissions", "activate", "normal", *base]) == 0
    assert "activated" in capsys.readouterr().out

    FakeStore.activate_result = False
    assert cli.main(["permissions", "activate", "normal", *base]) == 1
    assert "profile not found: normal" in capsys.readouterr().out

    assert cli.main(["permissions", "deactivate", *base]) == 0
    assert "deactivated" in capsys.readouterr().out

    assert cli.main(["permissions", "status", *base]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "active_profile": "normal",
        "in_sync": True,
    }
    assert calls == [store_path] * 6
