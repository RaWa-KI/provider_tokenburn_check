# Providercheck

## Deutsch

Clean-Room-Paket für eine **read-only**-Erstprüfung lokaler AI-Coding-Tools
(Token-Verbrauch / Quota-Verschwendung).

### Sprache wählen

| Ordner | Sprache |
|--------|---------|
| [`de/`](de/) | Deutsch |
| [`en/`](en/) | English |

1. Dieses Paket kopieren (oder nur den benötigten Sprachordner).
2. Den AI-Coding-Agenten aus **`de/` oder `en/` als Arbeitsverzeichnis** öffnen
3. `Run STARTPROMPT.md` senden.

Läuft unter Windows, Linux und macOS; benötigt Python 3.10+, PowerShell ist
optional.

Der Lauf misst zuerst die eigenen Codex-Logs
(`tools/measure_codex_burn.py`, read-only) und zeigt Knicke in
Tokens/Call, Cache-Anteil, Kontextfenster und Retry-Schleifen, bevor die
Checkliste läuft. Für Claude Code misst `tools/measure_claude_burn.py`
(read-only, ohne Inhalte auszugeben), ob das Modell ganze Dateien über die
Shell liest und dadurch den Kontext füllt. Die Checkliste führt eine datierte Liste bekannter
Provider-Verbrauchsbugs (`known_provider_incidents`), die vor jedem Lauf
per Webrecherche erneuert wird.

`LICENSE` (CC0) gilt für das gesamte Paket.

### Fehler melden und mitmachen

Fehler melden, Ideen vorschlagen oder Änderungen einbringen kann jede
Person mit GitHub-Konto. Wie das geht, auch mit einem Kopier-Prompt, der
die eigene KI die Meldung schreiben lässt, steht in
[`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## English

Clean-room package for a **read-only** first-pass audit of local AI coding
tools (token burn / quota waste).

### Choose a language

| Folder | Language |
|--------|----------|
| [`de/`](de/) | Deutsch |
| [`en/`](en/) | English |

1. Copy this package (or only the language folder you need).
2. Open your AI coding agent in **`de/` or `en/` as the working directory**
3. send `Run STARTPROMPT.md`.

Runs on Windows, Linux and macOS; requires Python 3.10+, PowerShell is
optional.

The run first measures your own Codex logs
(`tools/measure_codex_burn.py`, read-only) and flags steps in tokens/call,
cache share, context window and retry loops before the checklist runs.
For Claude Code, `tools/measure_claude_burn.py` (read-only, prints no
contents) measures whether the model reads whole files through the shell and
fills the context that way.
The checklist carries a dated list of known provider consumption bugs
(`known_provider_incidents`), refreshed via web research before each run.

`LICENSE` (CC0) applies to the whole package.

### Report bugs and contribute

Anyone with a GitHub account can report bugs, suggest ideas or propose
changes. [`CONTRIBUTING.md`](CONTRIBUTING.md) explains how, including a
copy-paste prompt that lets your own AI write the report.

---

## Pflege / Maintenance

- **de/en-Synchronisation:** Jede Änderung an `audit.yaml`, `STARTPROMPT.md`,
  `AGENTS.md` oder `tools/` immer in beiden Sprachordnern nachziehen
  (gleiche Struktur und Schlüssel, Sprache je Ordner). Die Werkzeuge unter
  `tools/` sind bewusst lokalisiert (deutsche bzw. englische Ausgaben).
- **de/en sync:** Always apply every change to `audit.yaml`, `STARTPROMPT.md`,
  `AGENTS.md` or `tools/` in both language folders (same structure and keys,
  language per folder). The tools under `tools/` are intentionally localized
  (German vs. English output).
- **CONTRIBUTING.md:** Deutscher und englischer Teil (inkl. Kopier-Prompt)
  inhaltlich gleich halten. / Keep the German and English parts (including
  the copy-paste prompt) identical in content.

---

## Funktionsbestand

| Funktion (Nutzersicht) | Pruefbefehl | zuletzt gemessen | Status |
|---|---|---|---|
| Eigenen Token-Burn aus Codex-Logs messen: Tages-Trend mit Knick, Cache-Anteil-Knick (Cache-Kollaps), Kontextfenster-Historie, Retry-Schleifen, needs_follow_up-Schleifen (logs_2.sqlite), fehlende Guardrail-Keys, CLI-Upgrades | `python -B de/tools/measure_codex_burn.py --days 30` [zeit=120] | 2026-12-22, Lauf gruen (5 Abschnitte, 18 s), 9 Guardrail-Keys gegen Schema rust-v0.179.0 abgeglichen (keiner entfernt oder umbenannt); 2026-12-08, Funktionsnachweis gruen: Knick-Erkennung, Fenster-Historie, Cache- und needs_follow_up-Auswertung korrekt; unter Linux (Ubuntu 24.04, python3) gruen inkl. CODEX_HOME/--codex-home und N/A-Meldungen bei fehlenden Logs, Config oder Releases-Ordner; 2026-12-08 Kommentar-Falle bei Guardrail-Keys behoben: nur aktive Zuweisungen zaehlen (zeilenverankert, kein `#`-Kommentar, keine Praefix-Kollision), Testfaelle de+en gruen, Echtlauf zeigt async_compaction korrekt als fehlend | gilt |
| Treiber "Shell zuerst" an Claude-Code-Protokollen erkennen: je Version und Modell mittlere Laenge der Shell-Ausgaben, Anteil Shell/Lesen/Suchen/Bearbeiten, Feld bashFirst, Knick zwischen Versionen und dauerhaft hohes Niveau | `python -B de/tools/measure_claude_burn.py --days 30` [zeit=300] | 2026-12-14, unter Windows de+en gruen: Knick 2.1.345 -> 2.1.346 bei Opus 5.5 in VS Code erkannt (1.436 -> 5.584 Zeichen), Sonnet 5.5 ohne Meldung, N/A-Meldung bei fehlenden Protokollen; Linux/macOS nicht gemessen | gilt |
| Neutralen Audit-Task ohne PowerShell anlegen (Windows, Linux, macOS), Probelauf ohne Schreiben | `python -B de/tools/new_neutral_task.py --task-name token-burn-audit --dry-run` [zeit=60] | 2026-12-08, unter Linux (Ubuntu 24.04) gruen: Probelauf und Anlage, Struktur wie beim PowerShell-Skript | gilt |
| Neutralen Audit-Task mit Ordnerstruktur und Handoffs anlegen | `pwsh -NoProfile -NonInteractive -File de/tools/New-NeutralTask.ps1 -TaskName 'token-burn-audit'` [zeit=60] | 2026-10-29, Template-BEL-Fix per Format-Hex verifiziert | gilt |
