# SPDX-License-Identifier: MIT
"""
PermissionProfileStore -- named Claude Code permission profiles.

Generalized from BACH's ``hub/claude_permissions.py``: manage named
allow/deny profiles (e.g. "normal" vs. a wide-open "remote_control" profile
for a trusted automation) and activate one against ``~/.claude/settings.json``,
with automatic backup/restore of whatever was live before switching. The
BACH original stored profiles in its own ``system_config`` SQLite table;
this version stores them in a small local JSON file instead, so the module
has no database dependency at all.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal, TypedDict, cast

DEFAULT_SETTINGS_PATH = Path(os.path.expanduser("~/.claude/settings.json"))

class PermissionProfile(TypedDict, total=False):
    """Known profile fields; omitted rule lists behave as empty lists."""

    description: str
    allow: list[str]
    deny: list[str]


class PermissionStatus(TypedDict):
    """Snapshot returned by :meth:`PermissionProfileStore.status`."""

    active_profile: str
    settings_path: str
    live_allow: list[str]
    live_deny: list[str]
    profile_allow: list[str]
    profile_deny: list[str]
    in_sync: bool | None
    has_backup: bool


class _LivePermissions(TypedDict, total=False):
    allow: list[str]
    deny: list[str]


class _Settings(TypedDict, total=False):
    permissions: _LivePermissions


class _StoreData(TypedDict):
    profiles: dict[str, PermissionProfile]
    active_profile: str
    backup: _LivePermissions | None


DEFAULT_PROFILES: dict[str, PermissionProfile] = {
    "normal": {
        "description": "Standard permissions (asks before sensitive tools)",
        "allow": [],
        "deny": [],
    },
}


class PermissionProfileStore:
    """Local, file-backed store of named allow/deny profiles."""

    def __init__(self, store_path: Path, settings_path: Path = DEFAULT_SETTINGS_PATH) -> None:
        self.store_path = Path(store_path)
        self.settings_path = Path(settings_path)
        self._data = self._load_store()

    # ---------- store I/O ----------

    def _load_store(self) -> _StoreData:
        if self.store_path.exists():
            try:
                # The file boundary assumes schema-shaped JSON, as before.
                # A cast describes known fields without filtering extensions
                # or adding new validation/error behavior for existing files.
                return cast(_StoreData, json.loads(self.store_path.read_text(encoding="utf-8")))
            except Exception:
                pass
        return {"profiles": {}, "active_profile": "normal", "backup": None}

    def _save_store(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.store_path.write_text(
            json.dumps(self._data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def _read_settings(self) -> _Settings:
        if self.settings_path.exists():
            # This is the known permissions fragment of an extensible settings
            # document. Unknown fields are preserved, including backup fields.
            return cast(_Settings, json.loads(self.settings_path.read_text(encoding="utf-8")))
        return {}

    def _write_settings(self, settings: _Settings) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings_path.write_text(
            json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    @staticmethod
    def _apply_profile(profile: PermissionProfile, settings: _Settings) -> _Settings:
        settings.setdefault("permissions", {})
        perms = settings["permissions"]
        allow = profile.get("allow", [])
        if allow:
            perms["allow"] = allow
        else:
            perms.pop("allow", None)
        deny = profile.get("deny", [])
        if deny:
            perms["deny"] = deny
        else:
            perms.pop("deny", None)
        return settings

    # ---------- profile CRUD ----------

    def init_defaults(self) -> list[str]:
        """Creates any of ``DEFAULT_PROFILES`` that don't exist yet. Returns
        the list of profile names actually created."""
        created = []
        for name, profile in DEFAULT_PROFILES.items():
            if name not in self._data["profiles"]:
                self._data["profiles"][name] = cast(PermissionProfile, dict(profile))
                created.append(name)
        self._save_store()
        return created

    def list_profiles(self) -> dict[str, PermissionProfile]:
        return dict(self._data["profiles"])

    def get_profile(self, name: str) -> PermissionProfile | None:
        return self._data["profiles"].get(name)

    def save_profile(self, name: str, profile: PermissionProfile) -> None:
        self._data["profiles"][name] = profile
        self._save_store()
        if name == self.active_profile_name():
            self._write_settings(self._apply_profile(profile, self._read_settings()))

    def add_rule(self, name: str, rule_type: str, tool: str) -> bool:
        """Returns False if the profile doesn't exist or the rule already
        exists; True if the rule was added."""
        profile = self.get_profile(name)
        if profile is None or rule_type not in ("allow", "deny"):
            return False
        bucket = profile.setdefault(cast(Literal["allow", "deny"], rule_type), [])
        if tool in bucket:
            return False
        bucket.append(tool)
        self.save_profile(name, profile)
        return True

    def remove_rule(self, name: str, rule_type: str, tool: str) -> bool:
        profile = self.get_profile(name)
        # Rule operations address the two documented rule-list fields. Keep
        # accepting str at the public boundary (including missing-rule no-ops).
        rule_key = cast(Literal["allow", "deny"], rule_type)
        if profile is None or tool not in profile.get(rule_key, []):
            return False
        profile[rule_key].remove(tool)
        self.save_profile(name, profile)
        return True

    # ---------- activation ----------

    def active_profile_name(self) -> str:
        return self._data.get("active_profile") or "normal"

    def activate(self, name: str) -> bool:
        """Backs up the pre-activation settings, then applies ``name``.

        Switching profiles within one activation cycle preserves that original
        backup. Returns False if the profile doesn't exist.
        """
        profile = self.get_profile(name)
        if profile is None:
            return False
        settings = self._read_settings()
        if self._data.get("backup") is None:
            # Copy, not alias: _apply_profile mutates settings["permissions"]
            # in place, which would otherwise silently corrupt the backup too.
            self._data["backup"] = cast(_LivePermissions, dict(settings.get("permissions", {})))
        settings = self._apply_profile(profile, settings)
        self._write_settings(settings)
        self._data["active_profile"] = name
        self._save_store()
        return True

    def deactivate(self) -> None:
        """Restores the pre-activation backup (or the 'normal' profile if
        there is no backup) and switches the active profile back to 'normal'."""
        settings = self._read_settings()
        backup = self._data.get("backup")
        if backup is not None:
            settings["permissions"] = backup
        else:
            normal = self.get_profile("normal")
            if normal:
                settings = self._apply_profile(normal, settings)
            else:
                settings.get("permissions", {}).pop("allow", None)
        self._write_settings(settings)
        self._data["active_profile"] = "normal"
        self._data["backup"] = None
        self._save_store()

    def sync_from_live_settings(self) -> PermissionProfile:
        """Imports the currently-live ``allow``/``deny`` lists into the
        active profile (use after manually editing settings.json)."""
        settings = self._read_settings()
        perms = settings.get("permissions", {})
        active = self.active_profile_name()
        profile: PermissionProfile = self.get_profile(active) or {
            "description": "Synced from settings.json"
        }
        profile["allow"] = perms.get("allow", [])
        profile["deny"] = perms.get("deny", [])
        self.save_profile(active, profile)
        return profile

    def status(self) -> PermissionStatus:
        active = self.active_profile_name()
        profile = self.get_profile(active)
        settings = self._read_settings()
        live_allow = settings.get("permissions", {}).get("allow", [])
        live_deny = settings.get("permissions", {}).get("deny", [])
        in_sync = None
        if profile:
            in_sync = set(live_allow) == set(profile.get("allow", [])) and \
                set(live_deny) == set(profile.get("deny", []))
        return {
            "active_profile": active,
            "settings_path": str(self.settings_path),
            "live_allow": live_allow,
            "live_deny": live_deny,
            "profile_allow": profile.get("allow", []) if profile else [],
            "profile_deny": profile.get("deny", []) if profile else [],
            "in_sync": in_sync,
            "has_backup": self._data.get("backup") is not None,
        }
