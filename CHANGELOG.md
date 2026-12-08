# Changelog

All notable changes to this project are documented here.

## [Unreleased]

Pfad A Technical Hygiene, CI Matrix hardening, canonical attribution, and contract test expansion.

### Added
- GitHub Actions CI workflow (`.github/workflows/ci.yml`) with multi-OS (Ubuntu, Windows) and Python matrix (3.10, 3.11, 3.12, 3.13), bytecode compilation, ruff linting, and automated test execution.
- Dependabot configuration (`.github/dependabot.yml`) for weekly `github-actions` and `pip` dependency updates.
- Canonical open-source attribution file (`NOTICE`) with author Lukas Geiger, open201miles ecosystem attribution, 10 system invariants declaration, and German statutory liability disclaimer (§ 521 BGB).
- Cloud sync conflict protections (`*conflicted copy*`, `* (Kopie)*`) and canonical lock-system guards (`LOCK.user.*`, `LOCK.until.*`, `LOCK.condition.*`) in `.gitignore`.
- Dedicated `--basetemp=.pytest_temp` configuration and exclusion lists in `pyproject.toml` to protect against Windows temp permission flakes.
- Expanded contract test suite in `tests/test_metadata.py` from 10 to 15 tests, adding verification for `NOTICE`, CI matrix, Dependabot, `.gitignore` multi-host guards, and `CONTRIBUTING.md`.

## [0.2.0] - 2026-09-18

Pfad B Discoverability, visual architecture, bilingual documentation parity, and governance contracts.

### Added
- Bilingual 18-point quick navigation architecture across `README.md` and `README_de.md` with reciprocal HTML anchors (`<a id="..."></a>`).
- Complete Shields.io badge architecture (CI build, version 0.2.0, pytest pass count, Python 3.10-3.13, multi-OS Linux/Windows/macOS, MIT license, 100% local-first zero-egress, RunAsInvoker unprivileged execution, 48h response SLA, Ruff, open201miles organization, llms.txt ready, last checked).
- Target audience personas `[PERSONA-01]` through `[PERSONA-04]` with high-intent English and German search queries.
- 10-dimension comparative matrix vs. 4 alternatives (direct `subprocess.Popen`, heavy LangChain/CrewAI agent frameworks, generic process daemons, and terminal multiplexers/pexpect) mapped to system invariants `INV-LOCAL-01` through `INV-SLA-10`.
- Dual Mermaid diagrams:
  - System Architecture Topology (`flowchart TD`) covering Host Application, claude-bridge primitives (`cli_session`, `torch`, `singleton`, `security`, `permissions`), Claude Code CLI, and OS/Filesystem layers with strict quoting.
  - Headless Execution & Mutex Lifecycle Sequence (`sequenceDiagram`) with `autonumber` and zero semicolons.
- Formal Software Bill of Materials (SBOM) and license compliance audit in `THIRD_PARTY_LICENSES.md` confirming 100% Python Standard Library runtime, PSF-2.0, Zero-Copyleft, and unprivileged `RunAsInvoker`.
- Sibling ecosystem cross-linking matrix (`open201miles`, `dev-bricks`).
- German statutory notice according to § 521 BGB Gefälligkeitsrecht in `README_de.md`.
- Bilingual Security Policy (`SECURITY.md`) with 48-hour response SLA and 5-day triage commitment.
- PEP 621 compliant metadata in `pyproject.toml` with `[project.urls]` and Python 3.13 classifier.
- Automated contract test suite in `tests/test_metadata.py` validating PEP 621 URLs, README anchor parity, German disclaimer, AST-based zero-external-dependencies, Mermaid syntax guardrails, and version synchrony.

## [0.1.0] - 2026-08-18

Initial extraction from BACH's Claude Bridge service
(`system/hub/_services/claude_bridge/`, `hub/claude_bridge.py`,
`hub/claude_permissions.py`), as part of the BACH extraction program
(Durchgang 1 / Claude-Bridge). See README.md for the full provenance table
and extraction boundary.

### Added

- `ClaudeCliSession` -- headless `claude -p` invocation with optional
  `--continue`, inactivity-timeout streaming, UTF-8-first decoding, and
  automatic sonnet fallback on rate-limit errors.
- `SessionTorch` -- SQLite-backed cross-host session mutex with heartbeat
  and force-takeover semantics.
- `ProcessLock` / `RestartCooldown` -- OS-level exclusive-lock process
  singleton with live PID tracking, plus a restart-loop cooldown guard.
- `SecurityChallenge` -- math/codeword challenge-response gate with fuzzy
  matching and brute-force lockout.
- `PermissionProfileStore` -- named Claude Code permission profiles
  (allow/deny) with activate/deactivate against `~/.claude/settings.json`
  and automatic backup/restore.
- `claude-bridge` CLI (`doctor`, `chat`, `torch`, `permissions` subcommands).
- 38 tests, all passing; `subprocess.Popen` is fully mocked so the suite
  needs no real `claude` CLI installation.

### Fixed during extraction (found by the new test suite, not present as
observed bugs in the BACH original but introduced/exposed by the port)

- `ProcessLock.running_pid()`: on Windows, `msvcrt.locking()` locks a byte
  range that a second read of the same range -- even from a fresh handle in
  the *same* process -- cannot see (`PermissionError`) until the lock is
  released. Fixed by moving the human/diagnostic-readable PID to an
  unlocked sidecar file (`<lock>.pid`) instead of reading it back out of
  the locked file itself.
- `PermissionProfileStore.activate()`: the pre-activation backup aliased
  the *same* dict object that `_apply_profile()` then mutated in place,
  silently corrupting the backup before `deactivate()` could restore it.
  Fixed with an explicit shallow copy.
