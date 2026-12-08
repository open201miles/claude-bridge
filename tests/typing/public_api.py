"""Static-only consumer contracts, checked by ``python -m mypy`` (never run)."""

import argparse
from collections.abc import Callable
from pathlib import Path

from claude_bridge.cli import build_parser, main
from claude_bridge.permissions import PermissionProfile, PermissionProfileStore, PermissionStatus


def public_contract(store: PermissionProfileStore, path: Path) -> None:
    entry: Callable[[list[str] | tuple[str, ...] | None], int] = main
    parser: argparse.ArgumentParser = build_parser()
    profile: PermissionProfile = {"description": "read only", "allow": ["Read"]}
    created: list[str] = store.init_defaults()
    profiles: dict[str, PermissionProfile] = store.list_profiles()
    maybe_profile: PermissionProfile | None = store.get_profile("normal")
    if maybe_profile is not None:
        rules: list[str] = maybe_profile.get("allow", [])
        rules.append("Grep")
    store.save_profile("readonly", profile)
    added: bool = store.add_rule("readonly", "allow", "Grep")
    removed: bool = store.remove_rule("readonly", "allow", "Grep")
    active: str = store.active_profile_name()
    activated: bool = store.activate(active)
    store.deactivate()
    synced: PermissionProfile = store.sync_from_live_settings()
    status: PermissionStatus = store.status()
    in_sync: bool | None = status["in_sync"]
    constructed: PermissionProfileStore = PermissionProfileStore(path, path)
    # These assignments are checked in both directions at the consumer boundary;
    # the function is deliberately not invoked by the runtime test suite.
    _ = (entry, parser, created, profiles, added, removed, activated, synced, in_sync, constructed)
