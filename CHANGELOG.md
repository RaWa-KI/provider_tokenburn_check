# Changelog

[Deutsch](#deutsch) · [English](#english)

## Deutsch

### 2026-12-29

**Welches Modell nutzen deine Helfer?** Die Checkliste prüft für elf
KI-Coding-Werkzeuge, wann Helfer das Modell der Hauptsitzung übernehmen.
Der Bericht unterscheidet allgemeine Helfer, Workflow-Schritte und
Fachrollen. Er zählt Helferläufe und Modellantworten getrennt.

Wenn du für die Hauptsitzung ein bestimmtes Modell wählst, prüft das Audit
gesondert, ob die Helfer es ebenfalls verwenden sollen. Fehlen Belege,
bleibt die Zuordnung offen. Die Prüfung nutzt vorhandene Protokolle und
startet keine zusätzlichen Modellläufe.

### 2026-12-22

- **Codex** zeigt, wie viel Kontingent eine Million Tokens verbraucht und
  wie viel Verlauf bei reinen Warteabfragen erneut mitgeschickt wird.
  Der Check weist auf den Schnellmodus und auf unwirksame oder spät
  greifende Grenzen für die Zusammenfassung hin.
- **Claude Code** vergleicht Shell-Ausgaben auch zwischen Tagen derselben
  Version. Die Messung erfasst schleichende Veränderungen, Code Mode,
  den Verlauf pro Antwort und die Startlast je Oberfläche.
- **Antigravity** hat einen eigenen Eintrag in der Checkliste. Die Liste
  bekannter Verbrauchsprobleme und die Prüfung von Einstellungen wurden
  erweitert.

### 2026-12-14

- **Claude Code** erkennt, wenn Shell-Ausgaben länger werden und das Modell
  seltener gezielte Such- und Bearbeitungswerkzeuge nutzt.
- **Codex** berücksichtigt jetzt auch `function_call`-Einträge beim Zählen
  von Schleifen und Testbefehlen.

### 2026-12-09

Die [Mitmach-Anleitung](CONTRIBUTING.md) enthält eine Vorlage, mit der du
deine KI eine Fehlermeldung für GitHub vorbereiten lassen kannst.

### 2026-12-08

Erste [deutsche Ausgabe](de/) des zweisprachigen Pakets für Windows,
Linux und macOS. Das Audit liest lokale Einstellungen und Protokolle,
erstellt einen Bericht und schlägt überprüfbare Änderungen vor.

## English

### 2026-12-29

**Which model do your subagents use?** The checklist now covers model
inheritance across eleven AI coding tools. The report distinguishes
general-purpose subagents, workflow steps and named roles. It counts
subagent runs and model replies separately.

When you pick a model for the main session, the audit checks whether you
also intended subagents to use it. If the evidence is missing, the report
leaves the assignment unresolved. The check uses existing logs without
starting additional model runs.

### 2026-12-22

- **Codex** shows how much quota a million tokens consume and how much
  history is sent again just to poll running commands. The audit flags
  fast mode and compaction thresholds that take effect late or never.
- **Claude Code** compares shell output across days on the same version.
  Measurements cover gradual changes, Code Mode, history per reply and
  startup context by interface.
- **Antigravity** has its own checklist entry. The audit covers more
  known usage issues and configuration checks.

### 2026-12-14

- **Claude Code** detects longer shell output accompanied by less use of
  dedicated search and editing tools.
- **Codex** now counts `function_call` entries when measuring loops and
  test commands.

### 2026-12-09

The [contributing guide](CONTRIBUTING.md) includes a prompt you can use
to have your AI draft a GitHub bug report.

### 2026-12-08

First [English edition](en/) of the bilingual package for Windows, Linux
and macOS. The audit reads local settings and logs, produces a report
and suggests changes you can verify.
