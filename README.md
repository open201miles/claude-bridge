<p align="center">
  <img src="docs/assets/banner.svg" alt="claude-bridge banner" width="100%">
</p>

# claude-bridge

[CI workflow and run history](https://github.com/open201miles/claude-bridge/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/Version-0.2.0-blue?style=flat-square)](https://github.com/open201miles/claude-bridge/releases)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-informational?style=flat-square&logo=python)](https://www.python.org/)
[![Multi-OS](https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-informational?style=flat-square)](https://github.com/open201miles/claude-bridge)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/LICENSE)
[![Privacy](https://img.shields.io/badge/Privacy-100%25%20Local--First%20%7C%20Zero--Egress-success?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/THIRD_PARTY_LICENSES.md)
[![Execution](https://img.shields.io/badge/Execution-RunAsInvoker%20(Unprivileged)-brightgreen?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/THIRD_PARTY_LICENSES.md)
[![Security SLA](https://img.shields.io/badge/Security-48h%20Response%20%7C%205d%20Triage-blue?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/SECURITY.md)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json&style=flat-square)](https://github.com/astral-sh/ruff)
[![Organization](https://img.shields.io/badge/Org-open201miles-purple?style=flat-square)](https://github.com/open201miles)
[![LLM Context](https://img.shields.io/badge/LLM-llms.txt%20Ready-orange?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/llms.txt)
[![Last Checked](https://img.shields.io/badge/Last%20Checked-2026--12--08-informational?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/CHANGELOG.md)

> Reusable, BACH-independent Python primitives for driving the [Claude Code](https://claude.com/product/claude-code) CLI headlessly from a host application: a persistent-session subprocess wrapper with adaptive streaming and rate-limit model fallback, a cross-host SQLite mutex (`SessionTorch`), an OS-level process singleton with restart-loop protection (`ProcessLock`, `RestartCooldown`), a challenge/response gate for low-friction auth on open channels (`SecurityChallenge`), and named permission profiles with safe rollback (`PermissionProfileStore`).

[Deutsche Version: README_de.md](README_de.md) · [Notice](NOTICE) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-Party Licenses](THIRD_PARTY_LICENSES.md) · [Agent Skill](SKILL.md) · [LLM Context](llms.txt)

---

<a id="quick-navigation"></a>
## Quick Navigation

1. [Quick Navigation](#quick-navigation)
2. [Target Audience & Personas](#target-audience)
3. [Key Capabilities & Architecture Highlights](#key-capabilities)
4. [System Architecture Topology](#system-topology)
5. [Headless Execution & Mutex Lifecycle](#sequence-flow)
6. [Comparative Matrix vs. Alternatives](#comparative-matrix)
7. [Installation & Prerequisites](#installation)
8. [Quickstart & Headless CLI Usage](#quickstart)
9. [Cross-Host Mutex (`SessionTorch`)](#session-torch)
10. [Process Singleton & Cooldown (`ProcessLock`)](#process-singleton)
11. [Challenge-Response Security Gate (`SecurityChallenge`)](#security-gate)
12. [Permission Profile Management (`PermissionProfileStore`)](#permission-profiles)
13. [Provenance & Extraction Boundary](#provenance)
14. [Verification & Contract Test Suite](#verification)
15. [Ecosystem & Sibling Projects](#ecosystem)
16. [Security Policy, Trust Boundaries & Zero-Egress SLAs](#security-policy)
17. [License & Governance Notice](#license)
18. [German Statutory Disclaimer](#statutory-disclaimer)

---

<a id="target-audience"></a>
## Target Audience & Personas

`claude-bridge` is purpose-built for four primary engineering and operations profiles:

- **`[PERSONA-01]` Desktop Assistant & Agent Architects:** Developers wiring messaging channels (Telegram, Matrix, Slack, SMS, webhooks) to a persistent Claude Code session who require reliable subprocess management, inactivity streaming, and automatic model fallback.
- **`[PERSONA-02]` Privacy & Security Engineers / Enterprise SecOps:** Practitioners requiring strict local-first execution, unprivileged user-space runtime (`RunAsInvoker`), zero external network telemetry egress, and lightweight challenge-response authentication.
- **`[PERSONA-03] Multi-Host Swarm Orchestrators:`** Engineers running distributed agent workflows across multiple workstations or servers accessing shared repositories, requiring cross-host mutex leases (`SessionTorch`) to prevent lock collisions.
- **`[PERSONA-04] Agent Governance Administrators:`** Platform administrators who need to define, enforce, switch, and back up Claude Code tool permission profiles without hand-editing `~/.claude/settings.json`.

---

<a id="key-capabilities"></a>
## Key Capabilities & Architecture Highlights

- **Headless Subprocess Execution:** Invokes `claude -p` with optional `--continue` for session continuity, real-time stdout/stderr streaming, and inactivity timeout detection.
- **Automatic Model Fallback:** Gracefully recovers from API rate-limit errors by falling back from Sonnet/Opus to fallback models automatically.
- **Cross-Host SQLite Mutex (`SessionTorch`):** Coordinates multi-machine agent access across cloud-synchronized folders (e.g. Syncthing, shared sync directories) using atomic SQLite leases with heartbeat tracking and forced takeover timeouts.
- **OS-Level Process Singleton (`ProcessLock`):** Enforces single-instance daemon guarantees with cross-platform OS locking (`msvcrt` on Windows, `fcntl` on POSIX) and live PID verification.
- **Crash Thrashing Prevention (`RestartCooldown`):** Implements exponential restart backoff to prevent continuous respawn loops during external service outages.
- **Low-Friction Security Gate (`SecurityChallenge`):** Protects open chat channels with math and codeword verification, fuzzy response matching, and automatic 3-attempt brute-force lockouts.
- **Reversible Permission Sandboxing (`PermissionProfileStore`):** Manages named allow/deny profiles for Claude Code tools with automatic `.bak` backups of `~/.claude/settings.json`.
- **Zero External Runtime Dependencies:** Runs on 100% Python Standard Library (PSF-2.0).

---

<a id="system-topology"></a>
## System Architecture Topology

The following diagram illustrates the topological relationship between the host application, the `claude-bridge` primitives, the official `claude` CLI binary, and local storage:

```mermaid
flowchart TD
    subgraph Host["Host Application Layer"]
        App["Host Application / Bot Daemon"]
        Cfg["Application Settings & Prompt Builder"]
    end

    subgraph Bridge["claude-bridge Primitives Layer"]
        CLI["ClaudeCliSession (Subprocess Driver)"]
        Torch["SessionTorch (SQLite Cross-Host Mutex)"]
        Single["ProcessLock & RestartCooldown"]
        Sec["SecurityChallenge (Fuzzy Match Gate)"]
        Perm["PermissionProfileStore (JSON Storage)"]
    end

    subgraph ClaudeCLI["Claude Code Execution Layer"]
        Binary["claude CLI Binary (-p, --continue)"]
        Stream["stdout / stderr Non-Blocking Pipes"]
    end

    subgraph OS["Operating System & Storage Layer"]
        DB[("torch.db (SQLite Mutex Database)")]
        LockFile["lockfile.pid (OS File Lock)"]
        ClaudeSettings["~/.claude/settings.json"]
    end

    App -->|"initiates prompt run"| CLI
    App -->|"requests exclusive lease"| Torch
    App -->|"ensures single process"| Single
    App -->|"gates sensitive commands"| Sec
    App -->|"configures tool envelopes"| Perm

    CLI -->|"spawns subprocess"| Binary
    Binary -->|"streams output chunks"| Stream
    Stream -->|"inactivity timer & fallback"| CLI

    Torch -->|"atomic lease & heartbeat"| DB
    Single -->|"OS-level lock & live PID"| LockFile
    Perm -->|"updates settings with .bak backup"| ClaudeSettings
```

---

<a id="sequence-flow"></a>
## Headless Execution & Mutex Lifecycle

The following sequence diagram outlines a complete headless run, demonstrating cross-host lease acquisition, stdout streaming, follow-up prompt execution, and safe lock release:

```mermaid
sequenceDiagram
    autonumber
    participant Host as Host Application
    participant Torch as SessionTorch
    participant Bridge as ClaudeCliSession
    participant Sub as claude CLI Subprocess
    participant Disk as Local Storage

    Host->>Torch: acquire() - request lease
    Torch->>Disk: Atomic write to torch.db
    Disk-->>Torch: Lease confirmed
    Torch-->>Host: ok = true - lease held

    loop Active Session
        Host->>Torch: heartbeat()
        Torch->>Disk: Update heartbeat timestamp
    end

    Host->>Bridge: run(prompt, use_continue=False)
    Bridge->>Sub: spawn claude -p prompt
    activate Sub
    Sub-->>Bridge: stream output chunk 1
    Sub-->>Bridge: stream output chunk 2
    deactivate Sub
    Bridge-->>Host: ChatResult(ok=True, text="...", exit_code=0)

    Host->>Bridge: run(follow_up, use_continue=True)
    Bridge->>Sub: spawn claude -p follow_up --continue
    activate Sub
    Sub-->>Bridge: stream follow_up output
    deactivate Sub
    Bridge-->>Host: ChatResult(ok=True, text="...", exit_code=0)

    Host->>Torch: release()
    Torch->>Disk: Clear lease in torch.db
    Torch-->>Host: ok = true - released
```

---

<a id="comparative-matrix"></a>
## Comparative Matrix vs. Alternatives

The architectural differences between `claude-bridge` and common implementation patterns:

| Dimension / Invariant | `claude-bridge` | Ad-hoc `subprocess.Popen` | LangChain / CrewAI | Supervisord / PM2 | Pexpect / Tmux |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Zero External Deps (`INV-LOCAL-01`)** | **YES (0 deps)** | YES (0 deps) | NO (150+ deps) | NO (External binary) | NO (Native TTY dependency) |
| **Inactivity Streaming (`INV-HEADLESS-02`)** | **YES (Adaptive)** | NO (Buffer deadlocks) | NO (Batch responses) | NO (Log capture only) | PARTIAL (Fragile regexes) |
| **Automatic Fallback (`INV-HEADLESS-02`)** | **YES (Sonnet/Opus)** | NO (Crashes) | PARTIAL (Retry loop) | NO (Process restart loop) | NO (Terminal exit) |
| **Cross-Host Mutex (`INV-TORCH-03`)** | **YES (`SessionTorch`)** | NO (None) | NO (None) | NO (Single host only) | NO (Single host only) |
| **Process Singleton (`INV-SINGLE-04`)** | **YES (`ProcessLock`)** | NO (Race conditions) | NO (None) | YES (Process level only) | PARTIAL (Socket-based) |
| **Restart Cooldown (`INV-SINGLE-04`)** | **YES (Exponential)** | NO (Loop crash) | NO (Restart storm) | PARTIAL (Static delay) | NO (None) |
| **Challenge Gate (`INV-AUTH-05`)** | **YES (`SecurityChallenge`)**| NO (None) | NO (External auth) | NO (None) | NO (None) |
| **Permission Profiles (`INV-PROFILE-06`)**| **YES (Reversible `.bak`)**| NO (Manual edits) | NO (Generic RBAC) | NO (None) | NO (None) |
| **Cross-Platform OS Parity (`INV-PLATFORM-08`)**| **YES (Win/Lin/Mac)** | PARTIAL (Pipe differences)| YES (Cross-platform) | NO (POSIX only) | NO (POSIX only) |
| **Formal Security SLA (`INV-SLA-10`)** | **YES (48h / 5d SLA)**| NO (Unmaintained) | PARTIAL (Vendor SLA) | NO (Community Best-Effort)| NO (Community) |

---

<a id="installation"></a>
## Installation & Prerequisites

`claude-bridge` requires Python 3.10 or newer.

```bash
# Production installation (zero external dependencies):
pip install -e .

# Development installation (includes pytest, Ruff and mypy):
pip install -e ".[dev]"
```

Verify that the `claude` CLI binary is installed on your system PATH:

```bash
claude-bridge doctor
```

---

<a id="quickstart"></a>
## Quickstart & Headless CLI Usage

Execute headless prompts from Python code:

```python
from claude_bridge import ClaudeCliSession

session = ClaudeCliSession(cwd=".", model="sonnet", permission_mode="restricted")

# Send initial prompt:
result = session.run("List three key features of Python 3.12.")
if result.ok:
    print(result.text)
    print(f"Duration: {result.duration_seconds:.2f}s")

# Follow-up in the same CLI-managed session context:
follow_up = session.run("Which of these improves performance the most?", use_continue=True)
if follow_up.ok:
    print(follow_up.text)
```

Diagnostic CLI commands:

```bash
claude-bridge doctor                 # Check CLI availability
claude-bridge chat "hello"           # Single headless prompt
claude-bridge torch status           # Check active mutex lease
claude-bridge permissions list       # List available permission profiles
```

---

<a id="session-torch"></a>
## Cross-Host Mutex (`SessionTorch`)

`SessionTorch` ensures that only one host runs an active Claude Code session in a shared or cloud-synchronized directory:

```python
from pathlib import Path
from claude_bridge import SessionTorch

torch = SessionTorch(
    db_path=Path.home() / ".claude-bridge" / "torch.db",
    session_name="workstation_primary",
    ttl_seconds=300
)

ok, msg = torch.acquire()
if ok:
    try:
        torch.heartbeat()  # Call periodically during active workload
        # ... perform work ...
    finally:
        torch.release()
else:
    print(f"Session locked by another host: {msg}")
```

---

<a id="process-singleton"></a>
## Process Singleton & Cooldown (`ProcessLock`)

Prevent multiple background daemon instances and guard against restart storms:

```python
from pathlib import Path
from claude_bridge import ProcessLock, RestartCooldown

lock = ProcessLock(lock_dir=Path.home() / ".claude-bridge" / "run")
cooldown = RestartCooldown(state_file=Path.home() / ".claude-bridge" / "cooldown.json")

if not lock.acquire():
    print("Another instance of the daemon is already running.")
    exit(1)

if not cooldown.check_allowed():
    print(f"Restart loop detected. Sleeping for {cooldown.get_backoff()}s.")
    exit(1)
```

---

<a id="security-gate"></a>
## Challenge-Response Security Gate (`SecurityChallenge`)

Secure chat channels without native identity verification (e.g. Telegram bots) using fuzzy-matched math or codeword challenges:

```python
from pathlib import Path
from claude_bridge import SecurityChallenge

sec = SecurityChallenge(db_path=Path.home() / ".claude-bridge" / "sec.db")

# Issue a verification challenge:
challenge = sec.create_challenge(user_id="telegram_12345", challenge_type="math")
print(f"Solve: {challenge.question}")

# Verify user response:
is_valid, attempts_left = sec.verify_response(user_id="telegram_12345", answer="42")
if not is_valid:
    print(f"Access denied. Remaining attempts: {attempts_left}")
```

---

<a id="permission-profiles"></a>
## Permission Profile Management (`PermissionProfileStore`)

Manage Claude Code tool authorization envelopes safely with automatic `.bak` backups of `~/.claude/settings.json`:

```python
from pathlib import Path
from claude_bridge import PermissionProfileStore

store = PermissionProfileStore(config_path=Path.home() / ".claude-bridge" / "profiles.json")

# Define and activate a restricted profile:
store.set_profile(
    name="read_only_audit",
    allowed_tools=["View", "Grep", "GlobTool"],
    denied_tools=["Bash", "Edit", "Replace"]
)
store.activate_profile("read_only_audit")

# Rollback to original settings:
store.deactivate_profile()
```

---

<a id="provenance"></a>
## Provenance & Extraction Boundary

`claude-bridge` was extracted from the production BACH personal assistant architecture (`system/hub/_services/claude_bridge/`) to isolate reusable CLI orchestration primitives:

| Module | What it does | Original BACH Source |
| :--- | :--- | :--- |
| `cli_session.py` | Invokes `claude -p` with optional `--continue`, adaptive inactivity streaming, and model fallback | `bridge_daemon.py::run_claude_chat` |
| `torch.py` | SQLite mutex ensuring single-host session execution ("Fackel") with heartbeats and takeover | `fackel.py` |
| `singleton.py` | OS-level exclusive file lock with live PID tracking and restart-loop backoff | `bridge_daemon.py` (lock section) |
| `security.py` | Math/codeword challenge-response gate with fuzzy matching and brute-force lockout | `security.py` (self-contained) |
| `permissions.py` | Named Claude Code permission profiles with activate/deactivate against `~/.claude/settings.json` | `hub/claude_permissions.py` (generalized from SQLite to JSON) |

### Explicitly Out of Scope (Retained in BACH)

- **Telegram & Messaging Polling:** Message transport and webhook handling belong in channel connectors.
- **BACH Prompt-Building:** Persona injection, task context assembly, and memory lookup remain host responsibilities.
- **BACH Database Coupling:** Tables in `bach.db` (`tasks`, `memory_working`, `secrets`) are not coupled to this library.
- **Worker Sandboxing:** Host-specific task sandboxing semantics remain in BACH.
- **Tray GUI & Setup Wizard:** Specialized Windows systray and onboarding wizards remain in application shells.

---

<a id="verification"></a>
## Verification & Contract Test Suite

All tests mock `subprocess.Popen` and execute entirely offline without requiring an installed `claude` binary:

```bash
python -m compileall -q claude_bridge tests
python -m ruff check .
python -m mypy
python -m pytest
```

CI is configured for Windows, macOS and Linux with Python 3.10–3.13 and an
actual-OS identity check. A new successful workflow run remains to be verified;
the workflow link above exposes its current run history. The strict public
CLI/permission-profile typing baseline and its JSON trust boundary are
documented in [Contributing](CONTRIBUTING.md#ci-and-typing-baseline).

Contract tests in `tests/test_metadata.py` enforce:
- PEP 621 metadata completeness and URLs.
- Bilingual anchor and navigation parity.
- Software Bill of Materials (SBOM) and zero external runtime dependencies.
- Strict Mermaid syntax protection (quoted nodes/edges, zero semicolons).

---

<a id="ecosystem"></a>
## Ecosystem & Sibling Projects

`claude-bridge` operates within the `open201miles` open-source ecosystem:

- [201miles-voice-io](https://github.com/open201miles/201miles-voice-io): Sibling BACH extraction for local speech input/output.
- [201miles-chat](https://github.com/open201miles/201miles-chat): Standalone chat orchestration library with model-backend abstraction.
- [assistant-core](https://github.com/open201miles/assistant-core): Domain core for background order workers and local SQLite queues.
- [companion-for-agy](https://github.com/dev-bricks/companion-for-agy): Sibling CLI bridge for Gemini/Antigravity via ConPTY.
- [open201miles](https://github.com/open201miles): Architectural standards and ecosystem for local-first developer tooling.

---

<a id="security-policy"></a>
## Security Policy, Trust Boundaries & Zero-Egress SLAs

`claude-bridge` adheres to strict security commitments under `open201miles`:
- **Zero Egress Telemetry:** 100% of coordination primitives operate locally without network communication.
- **Unprivileged Execution:** Runs in user space (`RunAsInvoker`) without elevation.
- **48h / 5d Security SLA:** Initial acknowledgment within 48 hours; triage assessment within 5 business days.

Consult [SECURITY.md](SECURITY.md) for full reporting procedures and trust boundary definitions.

---

<a id="license"></a>
## License & Governance Notice

This project is licensed under the [MIT License](LICENSE).

---

<a id="statutory-disclaimer"></a>
## German Statutory Disclaimer

For the German statutory notice under § 521 BGB Gefälligkeitsrecht, please consult [README_de.md](README_de.md#haftungsausschluss-gemaess-521-bgb).
