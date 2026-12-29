# STARTPROMPT — Token-Burn-Audit

Read-only. Führe `audit.yaml` in diesem Ordner-Root aus. Der Check ist
generisch (`generic_scope`): nichts aus früheren Läufen oder von anderen
Maschinen annehmen — jeder Befund kommt aus den Live-Dateien und der
installierten Version der geprüften Maschine.

1. Falls nötig, genau einen Task anlegen mit:
   `python3 tools/new_neutral_task.py --task-name token-burn-audit`
   (Linux/macOS `python3`, Windows `python`; gleichwertig mit PowerShell 7:
   `pwsh -NoProfile -File tools/New-NeutralTask.ps1 -TaskName 'token-burn-audit'`)
2. Zuerst messen (read-only), Ausgabe als Messbasis in den Report übernehmen:
   `python3 tools/measure_codex_burn.py --days 30` (Codex) und
   `python3 tools/measure_claude_burn.py --days 30` (Claude Code)
   (Windows: `python`. Fehlt eines der beiden Tools, meldet sein Werkzeug N/A
   und der Report führt es so — für andere Tools gelten Inventar und
   native Signale; Orte in `measurement.other_tools`). Beide Messungen
   gleichzeitig starten und je Lauf bis zu fünf Minuten Zeit lassen; bei
   sehr vielen Protokollen kürzer messen (`--days 7`) und das im Report
   nennen. Zeigt die Claude-Messung `SHELL-ZUERST`,
   `SHELL-STATT-WERKZEUG` oder `NIVEAU`, die Empfehlung aus
   `known_countermeasures.shell_first` in `audit.yaml` nehmen. Ein
   `TAGES-KNICK` (gleiche Version, an einem späteren Tag längere Ausgaben
   und weniger Suchen/Bearbeiten) ist ein Befund ohne Versionsbezug: dann
   hilft keine ältere Version. Ein
   `KONTINGENT-KNICK` der Codex-Messung (gleiche Tokens kosten mehr
   Kontingent) mit den bekannten Vorfällen deuten
   (`shared_pool_and_model_launch_drain`). `WARTE-ABFRAGEN`, `GRENZE
   WIRKUNGSLOS`, `GRENZE SPAET`, `SPAETE KUERZUNG` und `GROSSER VERLAUF`
   mit `wait_polling` bzw. `late_compaction` aus `known_countermeasures`
   beantworten. `HINWEIS`-Zeilen und die `FOLLOW-UP-SCHLEIFE` sind allein
   kein Befund.
3. **Tagesaktuelle Vorabrecherche** (fester Bestandteil, vor der Checkliste;
   `standing_research` in `audit.yaml`): die Liste
   `known_provider_incidents` auf Aktualität prüfen UND je Provider aus
   `tools_to_consider` frisch nach neuen Verbrauchs-Bugs, Quota-Meldungen
   und entfernten Guardrail-Schlüsseln suchen (GitHub-Issues, Changelogs,
   Foren). Recherche-Datum und Suchbegriffe in den Report; Neufunde datiert
   als Ergänzung für die Liste vorschlagen.
4. Die Checkliste in `audit.yaml` abarbeiten.
   Bei Kimi Code zusätzlich `kimi_step_limits` prüfen. Messhinweise allein
   lösen keine Empfehlung aus. Bei Warteaufrufen zuerst die Ursache klären.
   Für jeden Anbieter `subagent_model_inheritance` auswerten. Allgemeine
   Helfer, Workflows und Fachrollen im Bericht getrennt ausweisen.
5. **Selbstcheck** (`evidence_and_self_check` in `audit.yaml`), bevor der
   Report geschrieben wird: kein Befund ohne Beleg, keine Empfehlung ohne
   belegten Befund, kein Fix ohne Abnahmekriterium, nichts aus
   `known_non_causes`. Das Ergebnis kommt als `self_check_ergebnis` in den
   Report.
6. Den Report in `evidence/` dieses Tasks schreiben (kurz auch unter `docs/`,
   wenn sinnvoll). Aufbau und Stil nach `report_style`/`report_required` in
   `audit.yaml`: laienverständliche Zusammenfassung oben, dann ein kurzer
   verständlicher Prüfweg (was wurde geprüft, was kam heraus), klare
   Empfehlungen jeweils mit allen Angaben aus `finding_details` in `audit.yaml`,
   technische Belege dahinter vollständig. Zum Schluss einen kopierfertigen
   Fix-Prompt für die eigene KI der Endnutzerin — jeder Fix mit Beleg und
   Abnahmekriterium — zusätzlich als eigene Datei `evidence/fix-prompt.md`,
   damit er direkt kopiert werden kann.
7. Nur den eigenen Provider-Handoff unter dem Task aktualisieren
   (`.claude/` / `.grok/` / `.codex/` / `.kimi-code/`).

Entscheidet sich die Nutzerin nach dem Report gegen einen Vorschlag, ihn aus
Empfehlungen und `fix-prompt.md` nehmen und als bewusste Wahl vermerken.

Keine Config-Edits. Keine Billing-Änderungen. Keine Secrets in der Ausgabe.
