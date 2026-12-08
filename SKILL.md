# SKILL — claude-bridge

**Type:** Library & CLI Module (Python, MIT)
**Ecosystem:** open201miles
**Version:** 0.2.0
**Status:** Active

## What This Module Does

`claude-bridge` provides zero-dependency, local-first Python primitives for driving the official `claude` CLI headlessly from a host application:

- `ClaudeCliSession`: persistent-session subprocess wrapper (`claude -p`, optional `--continue`) with inactivity-timeout streaming and automatic rate-limit model fallback.
- `SessionTorch`: cross-host SQLite mutex with TTL leases, heartbeats, and takeover protection.
- `ProcessLock` & `RestartCooldown`: OS-level file-lock singleton (`msvcrt` on Windows, `fcntl` on POSIX) with sidecar PID tracking and exponential restart backoff.
- `SecurityChallenge`: math/codeword challenge-response gate with fuzzy matching and 3-attempt lockout.
- `PermissionProfileStore`: named Claude Code tool permission profiles with `.bak` backup and rollback on `~/.claude/settings.json`.

## Prerequisites & Installation

- Python 3.10+ (runtime uses Python Standard Library only; 0 external dependencies).
- Official `claude` CLI on `PATH` (for live execution; tests run offline with mocks).

```bash
pip install -e .
claude-bridge doctor
```

## CLI Entry Points

```bash
claude-bridge doctor
claude-bridge chat "hello" --model sonnet
claude-bridge chat "follow-up" --continue-session
claude-bridge torch status
claude-bridge torch acquire
claude-bridge torch release
claude-bridge permissions list
claude-bridge permissions init
claude-bridge permissions activate <name>
claude-bridge permissions deactivate
claude-bridge permissions status
```

All CLI commands exit `0` on success and `1` when the CLI binary is missing, a prompt fails, a mutex lock is held elsewhere, or a profile is not found.

## Python API Entry Points

```python
from pathlib import Path
from claude_bridge import (
    ClaudeCliSession,
    PermissionProfileStore,
    ProcessLock,
    RestartCooldown,
    SecurityChallenge,
    SessionTorch,
)

session = ClaudeCliSession(cwd=".", model="sonnet", permission_mode="restricted")
result = session.run("Summarize the status")

torch = SessionTorch(db_path=Path.home() / ".claude-bridge" / "torch.db")
ok, msg = torch.acquire()
```

Key verified methods:
- `ClaudeCliSession`: `run(...)`, `run_with_model(...)` -> `ChatResult`
- `SessionTorch`: `holder_name()`, `acquire()`, `heartbeat()`, `release()`, `current_holder()`, `is_mine()`
- `ProcessLock`: `acquire()`, `release()`, `running_pid()`
- `RestartCooldown`: `allowed()`, `remaining_seconds()`, `record_start()`
- `SecurityChallenge`: `generate_challenge(...)`, `verify_challenge(...)`, `require_verification(...)`
- `PermissionProfileStore`: `init_defaults()`, `list_profiles()`, `get_profile(...)`, `save_profile(...)`, `add_rule(...)`, `remove_rule(...)`, `active_profile_name()`, `activate(...)`, `deactivate()`, `sync_from_live_settings()`, `status()`

## Safety & Trust Boundaries

- Zero telemetry / zero network egress from bridge coordination primitives; external network access happens only inside the spawned `claude` CLI binary.
- Runs unprivileged in user space (`RunAsInvoker`).
- `"full"` permission mode passes `--dangerously-skip-permissions`; default is `"restricted"` with explicit tool allowlists.
- `PermissionProfileStore` modifies `~/.claude/settings.json` only after writing a `.bak` backup.
- For confidential vulnerability reports, see [SECURITY.md](SECURITY.md).

## Verification

```bash
python -m compileall -q claude_bridge tests
ruff check .
python -m mypy
pytest -q
```

## Documentation Links

- [README.md](README.md) (English) · [README_de.md](README_de.md) (Deutsch)
- [llms.txt](llms.txt) (canonical LLM summary) · [llm.txt](llm.txt) (compatibility pointer)
- [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)
