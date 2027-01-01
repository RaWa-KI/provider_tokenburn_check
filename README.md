# Providercheck

## Deutsch

[Was ist neu?](CHANGELOG.md#deutsch) · [English](#english)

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

Geprüft werden alle KI-Coding-Werkzeuge, die auf dem Rechner installiert
sind, zum Beispiel Claude Code, Codex, Cursor (heute Grok Build), GitHub Copilot, Gemini CLI,
Antigravity, Grok, Kimi Code oder OpenCode (vollständige Liste:
`tools_to_consider` in `audit.yaml`). Für jedes Werkzeug prüft die Checkliste Einstellungen,
Startlast, Schleifen und die installierte Version gegen eine datierte Liste
bekannter Verbrauchsfehler (`known_provider_incidents`), die vor jedem Lauf
per Webrecherche erneuert wird. Nicht installierte Werkzeuge erscheinen im
Report als N/A.

Für Codex und Claude Code gibt es zusätzlich je ein Messwerkzeug, das die
eigenen Protokolle auswertet (read-only, ohne Inhalte auszugeben):
`tools/measure_codex_burn.py` zeigt Knicke in Tokens/Call, Cache-Anteil,
Kontextfenster und Retry-Schleifen, wie viel Kontingent eine Million
Tokens kostet, wie spät der Verlauf gekürzt wird und wie viel reines Warten
verbraucht; `tools/measure_claude_burn.py` zeigt je Version und je Tag,
ob das Modell ganze Dateien über die Shell liest und dadurch den Kontext
füllt, und wie viel Verlauf jede Antwort mitschickt. Fehlt eines der beiden Werkzeuge, entfällt nur diese Messung.

`LICENSE` (CC0) gilt für das gesamte Paket.

### Fehler melden und mitmachen

Fehler melden, Ideen vorschlagen oder Änderungen einbringen kann jede
Person mit GitHub-Konto. Wie das geht, auch mit einem Kopier-Prompt, der
die eigene KI die Meldung schreiben lässt, steht in
[`CONTRIBUTING.md`](CONTRIBUTING.md).

---

## English

[What's new?](CHANGELOG.md#english) · [Deutsch](#deutsch)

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

The audit covers every AI coding tool installed on the machine, for example
Claude Code, Codex, Cursor (now Grok Build), GitHub Copilot, Gemini CLI,
Antigravity, Grok, Kimi Code or OpenCode (full list: `tools_to_consider` in `audit.yaml`). For each tool
the checklist reviews settings, startup load, loops and the installed
version against a dated list of known consumption bugs
(`known_provider_incidents`), refreshed via web research before each run.
Tools that are not installed show up as N/A in the report.

For Codex and Claude Code there is also one measurement tool each that
analyses your own logs (read-only, prints no contents):
`tools/measure_codex_burn.py` flags steps in tokens/call, cache share,
context window and retry loops and shows how much quota a million tokens
cost, how late the history is compacted and how much pure waiting uses; `tools/measure_claude_burn.py` shows per version and per day whether
the model reads whole files through the shell and fills the context that
way, and how much history every answer sends along. If one of the two tools is missing, only that measurement is
skipped.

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
| Modellvererbung bei Helfern, Workflows und Fachrollen prüfen | `git grep -n subagent_model_inheritance -- de/audit.yaml en/audit.yaml de/STARTPROMPT.md en/STARTPROMPT.md` | 2026-12-29, Strukturvergleich beider Sprachfassungen mit elf Werkzeugen und vier möglichen Bewertungen bestanden | gilt |
| Bericht je Befund und Kimi-Schrittgrenzen in beiden Sprachen prüfen | `git grep -n -e finding_details -e kimi_step_limits -e max_steps_per_turn -e max_attempts_per_step -- de/audit.yaml en/audit.yaml de/STARTPROMPT.md en/STARTPROMPT.md` | Prüfvorgaben und Startprompts, kein automatischer Lauf gegen Anbieter | gilt |
| Claude Desktop mit eigenem Modellanbieter (API, Cloud, Gateway) vom Abo unterscheiden, für Privatpersonen und Firmen, in beiden Sprachen | `git grep -n -e claude_desktop_own_provider -e inferenceMaxTokensPerWindow -- de/audit.yaml en/audit.yaml` | 2027-01-01, beide Sprachfassungen lesbar und übriger Inhalt unverändert; kein Lauf mit eigenem Modellanbieter | gilt |
| Vorhersage der nächsten Eingabe als Verbraucher (Kimi Code ab 2.12.0, Claude Code, Codex Desktop) und befristete Kontingent-Aktionen der Anbieter in beiden Sprachen prüfen | `git grep -n -e next_prompt_prediction -e temporary_quota_promotion_skews_comparison -- de/audit.yaml en/audit.yaml` | 2027-01-01, Prüfvorgaben gegen Herstellerquellen abgeglichen, Mehrverbrauch nicht gemessen | gilt |
| Eigenen Token-Burn aus Codex-Logs messen: Tages-Trend mit Knick, Cache-Anteil-Knick (Cache-Kollaps), Kontextfenster-Historie, Retry-Schleifen, needs_follow_up-Schleifen (logs_2.sqlite), fehlende Guardrail-Keys, CLI-Upgrades | `python -B de/tools/measure_codex_burn.py --days 30` [zeit=120] | 2027-01-01, Lauf de+en gruen, 9 Guardrail-Keys gegen Schema rust-v0.180.0 abgeglichen (keiner entfernt oder umbenannt); 2026-12-08, Funktionsnachweis gruen: Knick-Erkennung, Fenster-Historie, Cache- und needs_follow_up-Auswertung korrekt; unter Linux (Ubuntu 24.04, python3) gruen inkl. CODEX_HOME/--codex-home und N/A-Meldungen bei fehlenden Logs, Config oder Releases-Ordner; 2026-12-08 Kommentar-Falle bei Guardrail-Keys behoben: nur aktive Zuweisungen zaehlen (zeilenverankert, kein `#`-Kommentar, keine Praefix-Kollision), Testfaelle de+en gruen, Echtlauf zeigt async_compaction korrekt als fehlend | gilt |
| Treiber "Shell zuerst" an Claude-Code-Protokollen erkennen: je Version und Modell mittlere Laenge der Shell-Ausgaben, Anteil Shell/Lesen/Suchen/Bearbeiten, Feld bashFirst, Knick zwischen Versionen und dauerhaft hohes Niveau | `python -B de/tools/measure_claude_burn.py --days 30` [zeit=300] | 2026-12-22, unter Windows de+en gruen, Versionsknicke weiter erkannt; 2026-12-14, unter Windows de+en gruen: Knick 2.1.345 -> 2.1.346 bei Opus 5.5 in VS Code erkannt (1.436 -> 5.584 Zeichen), Sonnet 5.5 ohne Meldung, N/A-Meldung bei fehlenden Protokollen; Linux/macOS nicht gemessen | gilt |
| Claude Code: Aenderung ohne einzelnen Versionssprung erkennen: schleichender Anstieg gegen die erste Version des Zeitraums, TAGES-KNICK je Tag in derselben Version (nur laengere Ausgaben ohne Mix-Verschiebung = Hinweis TAGES-ANSTIEG), Code Mode: Rueckgabe von REPL als Ausgabe, Aufrufe aus dem Code nur im Werkzeug-Mix | `python -B de/tools/measure_claude_burn.py --days 30` [zeit=300] | 2026-12-22, synthetische Testdaten de+en gruen (schleichend 2.1.10 -> 2.1.12 bei Einzelschritten von 1,36- bis 1,5-fach, TAGES-KNICK, TAGES-ANSTIEG, +Code-Mittel 5000 statt der 20000 Zeichen der inneren Aufrufe); Echtlauf de+en gruen | gilt |
| Codex: Kontingent je Million Tokens messen: Kontingent-Prozent je Tag und Fenster gegen lokale Tokens (gesamt und ungecacht), KONTINGENT-KNICK (letzte 3 Tage ueber 1,5x Median davor), Reset-Zeiten mit Sekunden-Schwankung als ein Fenster, Hinweis bei ueberlappenden Fenstern | `python -B de/tools/measure_codex_burn.py --days 30` [zeit=120] | 2026-12-22, synthetische Testdaten de+en gruen (3,0-fach erkannt, Reset-Schwankung bis 40 s als ein Fenster, eine Ueberlappung gemeldet); Echtlauf de+en gruen (Abschnitt 6 mit Werten) | gilt |
| Codex: wirkungslose oder spaete Kuerzungsgrenze, beobachteten Kuerzungsstand, reine Warteabfragen (Befehle und Unteragenten getrennt) und gesetzten Schnellmodus erkennen; Kontextfenster je Modell auch bei Modellwechsel in der Sitzung richtig zuordnen | `python -B de/tools/measure_codex_burn.py --days 30` [zeit=120] | 2026-12-22, synthetische Testdaten de+en unter Windows und Linux gruen (Modellwechsel ohne Fehlalarm, echtes Wachstum gemeldet, zwei Fenster nebeneinander nur Hinweis, Warteaufrufe richtig getrennt); Echtlauf gruen (7 Abschnitte), uebrige Abschnitte unveraendert | gilt |
| Claude Code: mitgeschickten Verlauf und Cache-Anteil je Antwort, Kuerzungsstand je Modell und Startlast je Oberflaeche messen; mehrere Leseprozesse, ohne sie nacheinander | `python -B de/tools/measure_claude_burn.py --days 30` [zeit=300] | 2026-12-22, synthetische Testdaten de+en unter Windows und Linux gruen (kopierte Protokolle nicht doppelt gezaehlt, GROSSER VERLAUF, CACHE-EINBRUCH, STARTLAST); Echtlauf gruen (5 Abschnitte), Abschnitte 1 bis 4 wie vorher | gilt |
| Neutralen Audit-Task ohne PowerShell anlegen (Windows, Linux, macOS), Probelauf ohne Schreiben | `python -B de/tools/new_neutral_task.py --task-name token-burn-audit --dry-run` [zeit=60] | 2026-12-08, unter Linux (Ubuntu 24.04) gruen: Probelauf und Anlage, Struktur wie beim PowerShell-Skript | gilt |
| Neutralen Audit-Task mit Ordnerstruktur und Handoffs anlegen | `pwsh -NoProfile -NonInteractive -File de/tools/New-NeutralTask.ps1 -TaskName 'token-burn-audit'` [zeit=60] | 2026-10-29, Template-BEL-Fix per Format-Hex verifiziert | gilt |
