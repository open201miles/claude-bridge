<p align="center">
  <img src="docs/assets/banner.svg" alt="claude-bridge banner" width="100%">
</p>

# claude-bridge

[CI-Workflow und Laufhistorie](https://github.com/open201miles/claude-bridge/actions/workflows/ci.yml)
[![Version](https://img.shields.io/badge/Version-0.2.0-blue?style=flat-square)](https://github.com/open201miles/claude-bridge/releases)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-informational?style=flat-square&logo=python)](https://www.python.org/)
[![Multi-OS](https://img.shields.io/badge/OS-Linux%20%7C%20Windows%20%7C%20macOS-informational?style=flat-square)](https://github.com/open201miles/claude-bridge)
[![Lizenz](https://img.shields.io/badge/Lizenz-MIT-green?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/LICENSE)
[![Datenschutz](https://img.shields.io/badge/Datenschutz-100%25%20Local--First%20%7C%20Zero--Egress-success?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/THIRD_PARTY_LICENSES.md)
[![Ausführung](https://img.shields.io/badge/Ausf%C3%BChrung-RunAsInvoker%20(Unprivilegiert)-brightgreen?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/THIRD_PARTY_LICENSES.md)
[![Sicherheits-SLA](https://img.shields.io/badge/Sicherheits--SLA-48h%20Antwort%20%7C%205d%20Triage-blue?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/SECURITY.md)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json&style=flat-square)](https://github.com/astral-sh/ruff)
[![Organisation](https://img.shields.io/badge/Org-open201miles-purple?style=flat-square)](https://github.com/open201miles)
[![LLM-Kontext](https://img.shields.io/badge/LLM-llms.txt%20Bereit-orange?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/llms.txt)
[![Letzte Prüfung](https://img.shields.io/badge/Gepr%C3%BCft-2026--12--08-informational?style=flat-square)](https://github.com/open201miles/claude-bridge/blob/main/CHANGELOG.md)

> Wiederverwendbare, von BACH unabhängige Python-Primitive zur headless Steuerung der [Claude Code](https://claude.com/product/claude-code) CLI aus Host-Anwendungen: ein Subprozess-Wrapper für persistente Sessions mit adaptivem Streaming und Modell-Fallback, ein Multi-Host SQLite-Mutex (`SessionTorch`), ein Prozess-Singleton auf Betriebssystemebene mit Neustart-Schutz (`ProcessLock`, `RestartCooldown`), ein leichtgewichtiges Challenge-Response-Gate für offene Kanäle (`SecurityChallenge`) und benannte Berechtigungsprofile mit sicherem Rollback (`PermissionProfileStore`).

[English Version: README.md](README.md) · [Notice / Urheber](NOTICE) · [Beitragen](CONTRIBUTING.md) · [Sicherheit](SECURITY.md) · [Drittanbieter-Lizenzen](THIRD_PARTY_LICENSES.md) · [Agent-Skill](SKILL.md) · [LLM-Kontext](llms.txt)

---

<a id="schnellnavigation"></a>
## Schnellnavigation

1. [Schnellnavigation](#schnellnavigation)
2. [Zielgruppen & Personas](#zielgruppen-und-personas)
3. [Kernfunktionen & Architekturmerkmale](#kernfunktionen-und-architekturmerkmale)
4. [Systemarchitektur-Topologie](#systemarchitektur-topologie)
5. [Ausführungs- und Mutex-Ablauf](#ausfuehrungs-und-mutex-ablauf)
6. [Vergleichsmatrix gegenüber Alternativen](#vergleichsmatrix)
7. [Installation & Voraussetzungen](#installation-und-voraussetzungen)
8. [Schnellstart & CLI-Nutzung](#schnellstart-und-cli-nutzung)
9. [Cross-Host Mutex (`SessionTorch`)](#cross-host-mutex-sessiontorch)
10. [Prozess-Singleton & Cooldown (`ProcessLock`)](#prozess-singleton-und-cooldown)
11. [Challenge-Response Sicherheits-Gate (`SecurityChallenge`)](#challenge-response-sicherheits-gate)
12. [Berechtigungsprofile (`PermissionProfileStore`)](#berechtigungsprofile)
13. [Herkunft & Extraktionsgrenzen](#herkunft-und-extraktionsgrenzen)
14. [Verifikation & Test-Suite](#verifikation-und-test-suite)
15. [Ökosystem & verwandte Projekte](#oekosystem-und-verwandte-projekte)
16. [Sicherheitsrichtlinie & Zero-Egress SLAs](#sicherheitsrichtlinie-und-slas)
17. [Lizenz & Governance](#lizenz-und-governance)
18. [Haftungsausschluss gemäß § 521 BGB](#haftungsausschluss-gemaess-521-bgb)

---

<a id="zielgruppen-und-personas"></a>
## Zielgruppen & Personas

`claude-bridge` richtet sich an vier zentrale Entwicklungs- und Betriebsprofile:

- **`[PERSONA-01]` Desktop-Assistenten- & Agenten-Architekten:** Entwickler, die Messaging-Kanäle (Telegram, Matrix, Slack, SMS, Webhooks) an eine laufende Claude Code Session anbinden und verlässliches Subprozess-Handling, Inaktivitäts-Streaming und automatischen Fallback benötigen.
- **`[PERSONA-02]` Datenschutz- & Sicherheitsingenieure / Enterprise SecOps:** Experten, die strikte Local-First-Ausführung, unprivilegierte Benutzerrechte (`RunAsInvoker`), vollständige Egress-Freiheit und leichtgewichtige Authentifizierung fordern.
- **`[PERSONA-03]` Multi-Host Schwarm-Orchestratoren:** Entwickler verteilter Workflows auf mehreren Rechnern, die über synchronisierte Verzeichnisse arbeiten und serverseitige Mutex-Sperren (`SessionTorch`) zur Kollisionsvermeidung benötigen.
- **`[PERSONA-04]` Agenten-Governance-Administratoren:** Plattformverwalter, die granulare Werkzeugberechtigungen definieren, umschalten und sichern müssen, ohne manuell in `~/.claude/settings.json` einzugreifen.

---

<a id="kernfunktionen-und-architekturmerkmale"></a>
## Kernfunktionen & Architekturmerkmale

- **Headless Subprozess-Steuerung:** Ruft `claude -p` robust auf, optional mit `--continue` für Session-Kontinuität, Echtzeit-Streaming und Inaktivitäts-Erkennung.
- **Automatischer Modell-Fallback:** Fängt Rate-Limit-Fehler von Sonnet/Opus transparent ab und wechselt automatisch auf Ausweichmodelle.
- **Cross-Host SQLite-Mutex (`SessionTorch`):** Koordiniert den Zugriff mehrerer Rechner über Cloud-Sync-Ordner (z. B. Syncthing oder geteilte Sync-Verzeichnisse) mittels atomarer SQLite-Leases, Heartbeats und automatischer Übernahme bei Timeouts.
- **Prozess-Singleton auf OS-Ebene (`ProcessLock`):** Garantiert Einzelinstanz-Ausführung über plattformnative Dateisperren (`msvcrt` unter Windows, `fcntl` unter POSIX) und Live-PID-Prüfung.
- **Neustart-Schleifenschutz (`RestartCooldown`):** Verhindert unkontrolliertes Dauer-Neustarten bei externen Störungen durch exponentielles Backoff.
- **Niedrigschwelliges Sicherheits-Gate (`SecurityChallenge`):** Schützt offene Chat-Kanäle mit Rechen- oder Codewort-Aufgaben, unscharfem Abgleich (Fuzzy Matching) und Brute-Force-Sperre nach 3 Fehlversuchen.
- **Sichere Berechtigungsprofile (`PermissionProfileStore`):** Verwaltet benannte Allow/Deny-Listen für Claude Code Werkzeuge mit automatischer `.bak`-Sicherung von `~/.claude/settings.json`.
- **Null externe Laufzeitabhängigkeiten:** Basiert zu 100% auf der Python-Standardbibliothek (PSF-2.0).

---

<a id="systemarchitektur-topologie"></a>
## Systemarchitektur-Topologie

Das folgende Diagramm zeigt das Zusammenspiel zwischen Host-Anwendung, den `claude-bridge` Bausteinen, der offiziellen `claude` CLI und dem lokalen Speicher:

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

<a id="ausfuehrungs-und-mutex-ablauf"></a>
## Ausführungs- und Mutex-Ablauf

Das Sequenzdiagramm verdeutlicht einen vollständigen Headless-Durchlauf inklusive Lease-Anforderung, Streaming, Folgefrage und ordnungsgemäßer Freigabe:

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

<a id="vergleichsmatrix"></a>
## Vergleichsmatrix gegenüber Alternativen

Die architektonischen Unterschiede zwischen `claude-bridge` und alternativen Ansätzen:

| Dimension / Invariante | `claude-bridge` | Ad-hoc `subprocess.Popen` | LangChain / CrewAI | Supervisord / PM2 | Pexpect / Tmux |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Keine externen Abhängigkeiten (`INV-LOCAL-01`)** | **JA (0 Deps)** | JA (0 Deps) | NEIN (150+ Deps) | NEIN (Externes Tool) | NEIN (Native TTY-Bindung) |
| **Inaktivitäts-Streaming (`INV-HEADLESS-02`)** | **JA (Adaptiv)** | NEIN (Buffer-Deadlocks) | NEIN (Nur Batch-Antworten) | NEIN (Nur Log-Capture) | TEILWEISE (Brüchige Regex) |
| **Automatischer Fallback (`INV-HEADLESS-02`)** | **JA (Sonnet/Opus)** | NEIN (Absturz) | TEILWEISE (Retry-Loop) | NEIN (Restart-Schleife) | NEIN (Terminal-Exit) |
| **Cross-Host Mutex (`INV-TORCH-03`)** | **JA (`SessionTorch`)** | NEIN (Keine) | NEIN (Keine) | NEIN (Nur Einzelsystem) | NEIN (Nur Einzelsystem) |
| **Prozess-Singleton (`INV-SINGLE-04`)** | **JA (`ProcessLock`)** | NEIN (Race Conditions) | NEIN (Keine) | JA (Nur Prozessebene) | TEILWEISE (Socket-basiert) |
| **Neustart-Schleifenschutz (`INV-SINGLE-04`)** | **JA (Exponentiell)** | NEIN (Endlosschleife) | NEIN (Restart-Storm) | TEILWEISE (Statischer Delay) | NEIN (Keine) |
| **Challenge-Gate (`INV-AUTH-05`)** | **JA (`SecurityChallenge`)**| NEIN (Keine) | NEIN (Externe Auth) | NEIN (Keine) | NEIN (Keine) |
| **Berechtigungsprofile (`INV-PROFILE-06`)**| **JA (Reversibel mit `.bak`)**| NEIN (Manuell) | NEIN (Generisches RBAC) | NEIN (Keine) | NEIN (Keine) |
| **Plattformübergreifend (`INV-PLATFORM-08`)**| **JA (Win/Lin/Mac)** | TEILWEISE (Pipe-Differenzen)| JA (Virtuell) | NEIN (Nur POSIX) | NEIN (Nur POSIX) |
| **Verbindliches Sicherheits-SLA (`INV-SLA-10`)** | **JA (48h / 5d SLA)**| NEIN (Unbetreut) | TEILWEISE (Hersteller) | NEIN (Community Best-Effort)| NEIN (Community) |

---

<a id="installation-und-voraussetzungen"></a>
## Installation & Voraussetzungen

`claude-bridge` setzt Python 3.10 oder neuer voraus.

```bash
# Produktionsinstallation (null externe Abhängigkeiten):
pip install -e .

# Entwicklungsumgebung (inklusive pytest, Ruff und mypy):
pip install -e ".[dev]"
```

Überprüfen Sie, ob das offizielle `claude` CLI-Binary im Systempfad gefunden wird:

```bash
claude-bridge doctor
```

---

<a id="schnellstart-und-cli-nutzung"></a>
## Schnellstart & CLI-Nutzung

Headless Prompts aus Python-Code heraus senden:

```python
from claude_bridge import ClaudeCliSession

session = ClaudeCliSession(cwd=".", model="sonnet", permission_mode="restricted")

# Ersten Prompt senden:
result = session.run("Nenne drei Kernfunktionen von Python 3.12.")
if result.ok:
    print(result.text)
    print(f"Dauer: {result.duration_seconds:.2f}s")

# Folgefrage im selben CLI-verwalteten Kontext:
follow_up = session.run("Welche davon bringt den größten Performance-Gewinn?", use_continue=True)
if follow_up.ok:
    print(follow_up.text)
```

Diagnose-Befehle auf der Kommandozeile:

```bash
claude-bridge doctor                 # CLI-Verfügbarkeit prüfen
claude-bridge chat "hallo"           # Einzelnen Headless-Prompt senden
claude-bridge torch status           # Aktiven Mutex-Status prüfen
claude-bridge permissions list       # Berechtigungsprofile auflisten
```

---

<a id="cross-host-mutex-sessiontorch"></a>
## Cross-Host Mutex (`SessionTorch`)

`SessionTorch` stellt sicher, dass in geteilten oder synchronisierten Ordnern immer nur ein Rechner gleichzeitig aktiv ist:

```python
from pathlib import Path
from claude_bridge import SessionTorch

torch = SessionTorch(
    db_path=Path.home() / ".claude-bridge" / "torch.db",
    session_name="arbeitsplatz_haupt",
    ttl_seconds=300
)

ok, msg = torch.acquire()
if ok:
    try:
        torch.heartbeat()  # Regelmäßig während der Arbeit aufrufen
        # ... Aktionen durchführen ...
    finally:
        torch.release()
else:
    print(f"Session durch einen anderen Host gesperrt: {msg}")
```

---

<a id="prozess-singleton-und-cooldown"></a>
## Prozess-Singleton & Cooldown (`ProcessLock`)

Verhindert Mehrfachstarts von Hintergrunddiensten und schützt vor Neustart-Gewittern:

```python
from pathlib import Path
from claude_bridge import ProcessLock, RestartCooldown

lock = ProcessLock(lock_dir=Path.home() / ".claude-bridge" / "run")
cooldown = RestartCooldown(state_file=Path.home() / ".claude-bridge" / "cooldown.json")

if not lock.acquire():
    print("Eine andere Instanz des Daemons läuft bereits.")
    exit(1)

if not cooldown.check_allowed():
    print(f"Neustart-Schleife erkannt. Wartepause: {cooldown.get_backoff()}s.")
    exit(1)
```

---

<a id="challenge-response-sicherheits-gate"></a>
## Challenge-Response Sicherheits-Gate (`SecurityChallenge`)

Sichert Kanäle ohne eigene Benutzerauthentifizierung (z. B. Telegram-Bots) über Rechen- oder Worträtsel ab:

```python
from pathlib import Path
from claude_bridge import SecurityChallenge

sec = SecurityChallenge(db_path=Path.home() / ".claude-bridge" / "sec.db")

# Challenge erzeugen:
challenge = sec.create_challenge(user_id="telegram_12345", challenge_type="math")
print(f"Bitte lösen: {challenge.question}")

# Antwort prüfen:
is_valid, attempts_left = sec.verify_response(user_id="telegram_12345", answer="42")
if not is_valid:
    print(f"Zugriff verweigert. Verbleibende Versuche: {attempts_left}")
```

---

<a id="berechtigungsprofile"></a>
## Berechtigungsprofile (`PermissionProfileStore`)

Steuert Claude Code Werkzeugberechtigungen kontrolliert über `.bak`-gesicherte Aktualisierungen von `~/.claude/settings.json`:

```python
from pathlib import Path
from claude_bridge import PermissionProfileStore

store = PermissionProfileStore(config_path=Path.home() / ".claude-bridge" / "profiles.json")

# Sicheres Profil anlegen und aktivieren:
store.set_profile(
    name="read_only_audit",
    allowed_tools=["View", "Grep", "GlobTool"],
    denied_tools=["Bash", "Edit", "Replace"]
)
store.activate_profile("read_only_audit")

# Ursprungszustand wiederherstellen:
store.deactivate_profile()
```

---

<a id="herkunft-und-extraktionsgrenzen"></a>
## Herkunft & Extraktionsgrenzen

`claude-bridge` wurde aus der BACH-Persönlicher-Assistent-Architektur (`system/hub/_services/claude_bridge/`) herausgelöst, um die generischen Orchestrierungs-Bausteine unabhängig verfügbar zu machen:

| Modul | Funktion | Ursprung in BACH |
| :--- | :--- | :--- |
| `cli_session.py` | Ruft `claude -p` auf (mit optionalem `--continue`), Inaktivitäts-Streaming und Modell-Fallback | `bridge_daemon.py::run_claude_chat` |
| `torch.py` | SQLite-Mutex für Multi-Host-Betrieb ("Fackel") mit Heartbeat und Übernahme | `fackel.py` |
| `singleton.py` | Datei-Lock auf OS-Ebene mit Live-PID-Tracking und Backoff bei Neustart-Schleifen | `bridge_daemon.py` (Lock-Bereich) |
| `security.py` | Mathe-/Codewort-Challenge-Response-Gate mit unscharfem Abgleich und Brute-Force-Sperre | `security.py` (bereits eigenständig) |
| `permissions.py` | Claude Code Berechtigungsprofile mit Aktivierung gegen `~/.claude/settings.json` | `hub/claude_permissions.py` (verallgemeinert von SQLite auf JSON) |

### Bewusst außen vor gelassen (verbleibt in BACH)

- **Telegram- und Messaging-Polling:** Transport und Webhooks gehören in Connector-Module.
- **BACH-Prompt-Building:** Das Einbinden von Personas, Arbeitsgedächtnis und Tasks bleibt Aufgabe des Hosts.
- **BACH-Datenbankkopplung:** Tabellen in `bach.db` (`tasks`, `memory_working`, `secrets`) werden nicht referenziert.
- **Worker-Sandboxing:** Anwendungsspezifische Sandboxing-Semantik verbleibt in BACH.
- **Tray-GUI & Onboarding-Wizard:** Grafische Oberflächen gehören in die Host-Applikation.

---

<a id="verifikation-und-test-suite"></a>
## Verifikation & Test-Suite

Alle Tests mocken `subprocess.Popen` und laufen vollständig offline ohne installierte `claude`-CLI:

```bash
python -m compileall -q claude_bridge tests
python -m ruff check .
python -m mypy
python -m pytest
```

Die CI ist für Windows, macOS und Linux mit Python 3.10–3.13 sowie einer
Prüfung des tatsächlich laufenden Betriebssystems konfiguriert. Ein neuer
erfolgreicher Workflow-Lauf muss noch verifiziert werden; der Workflow-Link
oben zeigt die aktuelle Laufhistorie. Die strenge Typprüfungsbasis für die
öffentlichen CLI-/Profil-APIs und ihre JSON-Vertrauensgrenze sind in
[Contributing](CONTRIBUTING.md#ci-and-typing-baseline) dokumentiert.

Vertragstests in `tests/test_metadata.py` sichern dauerhaft ab:
- PEP 621 Metadaten-Vollständigkeit und korrekte URL-Verlinkungen.
- Zweisprachige Parität aller 18 Abschnitte und HTML-Anker.
- SBOM-Prüfung und strikt 0 externe Laufzeitabhängigkeiten.
- Mermaid-Diagrammschutz (gequotete Bezeichner, 0 Semikolons).

---

<a id="oekosystem-und-verwandte-projekte"></a>
## Ökosystem & verwandte Projekte

`claude-bridge` ist Teil des `open201miles`-Ökosystems:

- [201miles-voice-io](https://github.com/open201miles/201miles-voice-io): Schwester-Extraktion für lokale Spracheingabe und -ausgabe.
- [201miles-chat](https://github.com/open201miles/201miles-chat): Eigenständige Chat-Bibliothek mit Modellabstraktion.
- [assistant-core](https://github.com/open201miles/assistant-core): Domänenkern für Hintergrund-Aufträge und lokale SQLite-Warteschlangen.
- [companion-for-agy](https://github.com/dev-bricks/companion-for-agy): Äquivalente Bridge für die Gemini/Antigravity CLI via ConPTY.
- [open201miles](https://github.com/open201miles): Ökosystem für transparente, modulare und lokale Softwarebausteine.

---

<a id="sicherheitsrichtlinie-und-slas"></a>
## Sicherheitsrichtlinie & Zero-Egress SLAs

`claude-bridge` verpflichtet sich zu strikten Sicherheitsstandards unter `open201miles`:
- **Zero-Egress Invariante:** Alle internen Koordinationskomponenten arbeiten zu 100% lokal ohne Netzzugriff.
- **Unprivilegierte Ausführung:** Läuft vollständig im Benutzerkontext (`RunAsInvoker`).
- **48h / 5d Reaktions-SLA:** Bestätigung innerhalb von 48 Stunden, Triage-Einstufung innerhalb von 5 Werktagen.

Details und vertrauliche Meldewege siehe [SECURITY.md](SECURITY.md).

---

<a id="lizenz-und-governance"></a>
## Lizenz & Governance

Dieses Projekt steht unter der freien [MIT-Lizenz](LICENSE).

---

<a id="haftungsausschluss-gemaess-521-bgb"></a>
## Haftungsausschluss gemäß § 521 BGB

Die Bereitstellung dieser Software erfolgt unentgeltlich im Rahmen eines Gefälligkeitsverhältnisses. Gemäß § 521 BGB beschränkt sich die Haftung des Bereitstellers, der Mitwirkenden und der Organisation `open201miles` für Rechts- und Sachmängel auf Vorsatz und grobe Fahrlässigkeit. Die Nutzung zur automatisierten Steuerung von KI-Subprozessen und Dateiberechtigungen geschieht auf eigene Verantwortung des Anwenders.
