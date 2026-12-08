# SPDX-License-Identifier: MIT
"""claude-bridge CLI -- inspect/drive the primitives from the command line.

This is a thin diagnostic/utility CLI, not a daemon. A host application
(BACH or otherwise) is expected to import the classes in this package and
wire them into its own message loop; see README.md.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import cast

from . import ClaudeCliSession, PermissionProfileStore, SessionTorch
from .cli_session import find_claude_cli

DEFAULT_STATE_DIR = Path.home() / ".claude-bridge"


def _cmd_doctor(_args: argparse.Namespace) -> int:
    cli_path = find_claude_cli()
    print(f"claude CLI: {cli_path or 'NOT FOUND'}")
    print(f"state dir:  {DEFAULT_STATE_DIR}")
    return 0 if cli_path else 1


def _cmd_chat(args: argparse.Namespace) -> int:
    session = ClaudeCliSession(
        cli_path=args.cli_path or (find_claude_cli() or "claude"),
        cwd=args.cwd,
        model=args.model,
        permission_mode="full" if args.full else "restricted",
        on_log=lambda msg, level: print(f"[{level}] {msg}", file=sys.stderr),
    )
    result = session.run(args.prompt, use_continue=args.continue_session)
    print(result.text)
    return 0 if result.ok else 1


def _cmd_torch(args: argparse.Namespace) -> int:
    torch = SessionTorch(db_path=Path(args.db), session_type=args.session_type)
    if args.action == "status":
        holder = torch.current_holder()
        print(holder or "(free)")
    elif args.action == "acquire":
        ok, msg = torch.acquire()
        print(msg)
        return 0 if ok else 1
    elif args.action == "release":
        released = torch.release()
        print("released" if released else "was not held by this host")
    return 0


def _cmd_permissions(args: argparse.Namespace) -> int:
    store = PermissionProfileStore(store_path=Path(args.store))
    if args.action == "list":
        for name, profile in store.list_profiles().items():
            marker = " [active]" if name == store.active_profile_name() else ""
            print(f"{name}{marker}: {profile.get('description', '')}")
    elif args.action == "init":
        created = store.init_defaults()
        print(f"created: {', '.join(created) if created else '(nothing new)'}")
    elif args.action == "activate":
        ok = store.activate(args.name)
        print("activated" if ok else f"profile not found: {args.name}")
        return 0 if ok else 1
    elif args.action == "deactivate":
        store.deactivate()
        print("deactivated")
    elif args.action == "status":
        import json

        print(json.dumps(store.status(), indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="claude-bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check that a claude CLI can be found").set_defaults(func=_cmd_doctor)

    p_chat = sub.add_parser("chat", help="Send one prompt to Claude Code and print the reply")
    p_chat.add_argument("prompt")
    p_chat.add_argument("--cli-path", default="")
    p_chat.add_argument("--cwd", default=".")
    p_chat.add_argument("--model", default="sonnet")
    p_chat.add_argument("--continue-session", action="store_true")
    p_chat.add_argument("--full", action="store_true", help="--dangerously-skip-permissions")
    p_chat.set_defaults(func=_cmd_chat)

    p_torch = sub.add_parser("torch", help="Cross-host session mutex")
    p_torch.add_argument("action", choices=["status", "acquire", "release"])
    p_torch.add_argument("--db", default=str(DEFAULT_STATE_DIR / "torch.db"))
    p_torch.add_argument("--session-type", default="bridge")
    p_torch.set_defaults(func=_cmd_torch)

    p_perm = sub.add_parser("permissions", help="Named Claude Code permission profiles")
    p_perm.add_argument("action", choices=["list", "init", "activate", "deactivate", "status"])
    p_perm.add_argument("name", nargs="?", default="")
    p_perm.add_argument("--store", default=str(DEFAULT_STATE_DIR / "permission_profiles.json"))
    p_perm.set_defaults(func=_cmd_permissions)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    # argparse stores set_defaults() values dynamically; every subparser above
    # registers a handler with this common signature.
    handler = cast(Callable[[argparse.Namespace], int], args.func)
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
