# Third-Party Licenses & Software Bill of Materials (SBOM)

**Project:** `claude-bridge`  
**Version:** `0.2.0`  
**License:** `MIT License`  
**Ecosystem:** `open201miles`  
**Audit Date:** `2026-09-18`  
**Audit Status:** `VERIFIED / 100% PASS`  

---

## 1. Runtime Dependencies (Production Envelope)

`claude-bridge` is intentionally engineered with **Zero (0) external runtime dependencies**. It executes entirely upon Python Standard Library modules licensed under the Python Software Foundation License (PSF-2.0).

| Module / Component | Type | Source / Spec | License (SPDX) | Copyleft Risk |
| :--- | :--- | :--- | :--- | :--- |
| `subprocess` | Standard Library | Python Core (PEP 324) | `PSF-2.0` | None |
| `sqlite3` | Standard Library | Python Core / SQLite3 Engine | `PSF-2.0` / Public Domain | None |
| `threading` | Standard Library | Python Core | `PSF-2.0` | None |
| `time` | Standard Library | Python Core | `PSF-2.0` | None |
| `json` | Standard Library | Python Core (RFC 8259) | `PSF-2.0` | None |
| `os` | Standard Library | Python Core | `PSF-2.0` | None |
| `sys` | Standard Library | Python Core | `PSF-2.0` | None |
| `re` | Standard Library | Python Core | `PSF-2.0` | None |
| `argparse` | Standard Library | Python Core (PEP 389) | `PSF-2.0` | None |
| `dataclasses` | Standard Library | Python Core (PEP 557) | `PSF-2.0` | None |
| `pathlib` | Standard Library | Python Core (PEP 428) | `PSF-2.0` | None |
| `secrets` | Standard Library | Python Core (PEP 506) | `PSF-2.0` | None |
| `math` | Standard Library | Python Core | `PSF-2.0` | None |
| `shutil` | Standard Library | Python Core | `PSF-2.0` | None |
| `typing` | Standard Library | Python Core (PEP 484) | `PSF-2.0` | None |

- **Total External Runtime Packages:** `0` (Zero)
- **External Network Egress:** `None` (Zero telemetry, 0 cloud dependencies)
- **Execution Level:** `RunAsInvoker` (User space, non-elevated)

---

## 2. Development & Test Dependencies (Build Envelope)

The following development tools are utilized exclusively for linting, contract verification, and test execution. They are not bundled into wheel/sdist distributions or deployed into end-user runtime environments:

| Package | Version Range | Purpose | License (SPDX) | Repository |
| :--- | :--- | :--- | :--- | :--- |
| `pytest` | `>=8.0` | Unit & Contract Testing | `MIT` | `https://github.com/pytest-dev/pytest` |
| `ruff` | `>=0.1.0` | Static Analysis & Formatting | `MIT OR Apache-2.0` | `https://github.com/astral-sh/ruff` |

---

## 3. System Invariants Verification (`INV-LOCAL-01` to `INV-SLA-10`)

The architectural integrity and license governance of `claude-bridge` are verified against the ten foundational system invariants:

- **`INV-LOCAL-01` Local-First & Zero Egress:** Primitives execute exclusively on local host compute. No telemetry or usage packets leave the host environment.
- **`INV-HEADLESS-02` Headless CLI Streaming & Fallback:** Subprocess pipes stream output incrementally with inactivity timeouts and automatic Sonnet fallback upon rate limiting.
- **`INV-TORCH-03` SQLite Cross-Host Mutex:** The `SessionTorch` provides atomic lock leases, regular heartbeats, and deterministic takeover timeouts.
- **`INV-SINGLE-04` Exclusive Process Singleton:** OS-level file locking with live PID tracking prevents duplicate process spawns and halts restart thrashing via `RestartCooldown`.
- **`INV-AUTH-05` Challenge-Response Gating:** Math/codeword fuzzy challenges with lockout barriers guard open messaging channels without requiring credential storage.
- **`INV-PROFILE-06` Safe Permission Profile Sandboxing:** Named permission profiles update `~/.claude/settings.json` safely with automatic `.bak` backups and instant rollback.
- **`INV-FAILCLOSED-07` Fail-Closed Error Boundaries:** Any configuration mismatch or subprocess crash aborts execution safely without leaving zombie child processes or dangling mutex locks.
- **`INV-PLATFORM-08` Cross-Platform OS Parity:** Full functional parity across Linux (`fcntl`), Windows (`msvcrt`), and macOS.
- **`INV-SYNC-09` Cloud-Sync & Lock Resilience:** Sidecar PID files avoid Windows byte-range locking collisions and accommodate cloud-synced profile paths.
- **`INV-SLA-10` 48h Security & 5d Triage SLA:** Formal vulnerability response commitment backed by the `open201miles` security governance structure.

---

## 4. License Declaration & Certification

All source code authored in `claude-bridge` is licensed under the **MIT License**.

- **Zero-Copyleft Guarantee:** No GPL, AGPL, or restrictive copyleft dependencies exist within the runtime dependency closure.
- **Commercial & Enterprise Readiness:** Safe for integration into commercial, academic, enterprise, and closed-source host applications.
- **Unprivileged Execution (`RunAsInvoker`):** Does not require administrative, root, or elevated privileges.
