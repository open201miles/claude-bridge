# Security Policy / Sicherheitsrichtlinie

> **Response times:** This is a small open-source project. All response times named in this repository are goals, not commitments.
>
> **Antwortzeiten:** Dies ist ein kleines Open-Source-Projekt. Alle in diesem Repository genannten Antwortzeiten sind Ziele, keine Zusagen.

[English](#english) · [Deutsch](#deutsch)

---

<a id="english"></a>
## English

### Supported Versions

| Version | Supported          | Security SLA        |
| :---    | :---:              | :---                |
| 0.2.x   | :white_check_mark: | 48h Response / 5-Day Triage |
| 0.1.x   | :white_check_mark: | 48h Response / 5-Day Triage |
| < 0.1.0 | :x:                | Unsupported         |

### Reporting a Vulnerability

Please do **not** disclose vulnerabilities via public GitHub issues, discussions, or pull requests.

1. **GitHub Private Vulnerability Reporting (Preferred):**
   Navigate to [GitHub Security Advisories](https://github.com/open201miles/claude-bridge/security/advisories/new) (or open the **Security** tab -> **Report a vulnerability**).
2. **Direct Security Contact (Fallback):**
   Send an advisory email to:
   - `kontakt@lukas-geiger-ai.de`

### Response & Remediation SLA

- **Acknowledgment:** Within **48 hours** of receiving a report.
- **Triage & Severity Assessment:** Within **5 business days**.
- **Fix & Advisory Disclosure:** Coordinated release within 14 calendar days depending on severity.

### Scope & Trust Boundaries

`claude-bridge` provides local primitives for host applications driving the Claude Code CLI:
- **Zero Network Egress:** Core bridge coordination primitives (`SessionTorch`, `ProcessLock`, `SecurityChallenge`, `PermissionProfileStore`) perform 0 external network requests or telemetry transmissions. Subprocess network egress is exclusively governed by the spawned `claude` CLI binary.
- **Subprocess Permission Boundaries:** `ClaudeCliSession` executes the `claude` CLI with caller-specified permissions (`"restricted"` with an explicit `allowedTools` list, or `"full"` = `--dangerously-skip-permissions`). Host applications are responsible for selecting appropriate privilege envelopes.
- **Challenge-Response Scope:** `SecurityChallenge` is a low-friction usability gate for channels without native authentication (e.g., Telegram bots), not a replacement for OS-level crypto auth. Its math/codeword challenges and 3-attempt lockout deter opportunistic access.
- **Permission Profile Management:** `PermissionProfileStore` modifies `~/.claude/settings.json` with automated pre-modification backups (`.bak`). Profiles granting broad privileges (e.g., `Bash(*)`) execute with full caller authority.
- **Cross-Host Coordination:** `SessionTorch` (SQLite) and `ProcessLock` (OS file lock) are cooperative synchronization primitives rather than security boundaries.
- **Local Data Protection:** Coordination stores (`torch.db`, challenge SQLite databases, permission profiles) contain session identifiers, hostnames, and tool permissions, but never store passwords, API keys, or access tokens.
- **Unprivileged Execution:** All primitives operate in user space (`RunAsInvoker`) without requiring administrator or root privileges.

---

<a id="deutsch"></a>
## Deutsch

### Unterstützte Versionen

| Version | Unterstützt        | Sicherheits-SLA     |
| :---    | :---:              | :---                |
| 0.2.x   | :white_check_mark: | 48h Rückmeldung / 5 Werktage Triage |
| 0.1.x   | :white_check_mark: | 48h Rückmeldung / 5 Werktage Triage |
| < 0.1.0 | :x:                | Nicht unterstützt   |

### Melden einer Schwachstelle

Bitte veröffentlichen Sie Sicherheitslücken **nicht** über öffentliche GitHub-Issues, Diskussionen oder Pull-Requests.

1. **GitHub Private Vulnerability Reporting (Bevorzugt):**
   Öffnen Sie [GitHub Security Advisories](https://github.com/open201miles/claude-bridge/security/advisories/new) (oder den Reiter **Security** -> **Report a vulnerability**).
2. **Direkter Sicherheitskontakt (Fallback):**
   Senden Sie einen Sicherheitsbericht an:
   - `kontakt@lukas-geiger-ai.de`

### Reaktions- und Behebungs-SLA

- **Eingangsbestätigung:** Innerhalb von **48 Stunden** nach Eingang der Meldung.
- **Triage & Schweregrad-Einstufung:** Innerhalb von **5 Werktagen**.
- **Patch & koordinierte Veröffentlichung:** Innerhalb von 14 Kalendertagen je nach Kritikalität.

### Geltungsbereich & Vertrauensgrenzen

`claude-bridge` stellt lokale Primitive für Host-Anwendungen bereit:
- **Zero-Egress Invariante:** Alle internen Koordinationsbausteine (`SessionTorch`, `ProcessLock`, `SecurityChallenge`, `PermissionProfileStore`) arbeiten 100% lokal ohne Egress oder Telemetrie.
- **Subprozess-Rechte:** `ClaudeCliSession` führt die CLI mit den von der Host-Anwendung übergebenen Parametern aus (`"restricted"` mit expliziten Tools oder `"full"`).
- **Challenge-Response Grenzen:** `SecurityChallenge` bietet Schutz gegen unbedarfte Nutzung auf offenen Kanälen, ersetzt jedoch keine systemweite Kryptographie.
- **Profile-Verwaltung:** `PermissionProfileStore` sichert Konfigurationen vor Änderungen automatisch ab (`.bak`).
- **Unprivilegierte Ausführung:** Alle Komponenten laufen im Benutzerkontext (`RunAsInvoker`) ohne Admin- oder Root-Rechte.
