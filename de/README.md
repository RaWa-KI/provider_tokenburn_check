# Providercheck (Deutsch)

[Änderungsverlauf auf GitHub](https://github.com/RaWa-KI/provider_tokenburn_check/blob/main/CHANGELOG.md#deutsch)

Clean-Room-Ordner für eine **read-only**-Erstprüfung lokaler AI-Coding-Tools
(Token-Verbrauch / Quota-Verschwendung).

Geprüft werden alle installierten KI-Coding-Werkzeuge, zum Beispiel Claude
Code, Codex, Cursor (heute Grok Build), GitHub Copilot, Gemini CLI, Antigravity, Grok, Kimi
Code oder OpenCode (vollständige Liste: `tools_to_consider` in
`audit.yaml`). Für
Codex und Claude Code wertet der Lauf zusätzlich die eigenen Protokolle mit
je einem Messwerkzeug aus.

Der Check prüft auch, wann Helfer das Modell der Hauptsitzung übernehmen.
Er zählt Helferläufe und Antworten getrennt und prüft gewollte Ausnahmen
anhand vorhandener Protokolle. Prüfweg in `audit.yaml` unter
`subagent_model_inheritance`.

## Start

1. Öffne deinen AI-Coding-Agenten **mit diesem Ordner (`de/`) als
   Arbeitsverzeichnis** (nicht den Paket-Root darüber).
2. Sende genau:

```text
Run STARTPROMPT.md
```

Grok bevorzugt:

```powershell
pwsh -NoProfile -File tools/Start-CleanRoomGrok.ps1
```

Ohne PowerShell (z. B. Linux/macOS) gleichwertig, aus diesem Ordner:

```sh
grok --cwd "$PWD" --no-memory
```

Befunde landen unter `tasks/<Lauf>/evidence/`.

## Plattformen

Läuft unter Windows, Linux und macOS. Benötigt wird Python 3.10+
(Linux/macOS `python3`, Windows `python`); PowerShell ist optional.

- Optional für ältere, komprimierte Codex-Archive: Modul `zstandard`
  (`pip install zstandard`; Debian/Ubuntu: `sudo apt install python3-zstandard`,
  weil `pip` dort für das System-Python gesperrt ist).
- Unter WSL prüft der Lauf die Linux-Seite (`~` ist das Linux-Home). Tools
  der Windows-Seite sind getrennte Installationen und brauchen einen eigenen
  Lauf dort.

## Zu den lokalen Startankern

Dieser Ordner liefert lokale `AGENTS.md` / `CLAUDE.md` / `.grok/rules` für
**alle Provider**, damit die Sitzung den Ordner als **neutralen Clean Room**
behandeln kann.

**Lokale Startanker hebeln userglobale Startanker nicht vollständig aus** —
Skills und Hooks können technisch weiter laden. Was sie ermöglichen, ist eine
**Erstprüfung**: sie drängen projektbezogene Anweisungen zurück und sollen
einen **Standard-Session-Start** (Resume, fremde Handoffs/Briefings) fachlich
abbrechen.

Ergebnisse sind ein Triage-Lauf, keine Garantie, dass jede globale Vorgabe
ignoriert wurde.

## Regeln des Laufs

- Read-only gegen deine echten Tool-Configs (keine stillen Edits).
- Keine Secrets im Report.
- Ein Task-Ordner pro Lauf; jede Provider-Surface schreibt nur in ihren
  eigenen Handoff-Namespace.
- Eigene Lauf-Ordner (`tasks/<Lauf>/`) sind git-ignoriert und bleiben
  lokal — das Repo bleibt blanko.

## Fehler melden und mitmachen

Etwas klappt nicht oder du hast eine Idee? Wie du einen Fehler meldest
oder eine Änderung vorschlägst, auch mit einem Kopier-Prompt für deine
KI, steht in der
[Mitmach-Anleitung](https://github.com/RaWa-KI/provider_tokenburn_check/blob/main/CONTRIBUTING.md).
