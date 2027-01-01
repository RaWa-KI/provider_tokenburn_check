# Changelog

[Deutsch](#deutsch) · [English](#english)

## Deutsch

### 01.01.2027

- **[Kimi Code](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/configuration/config-files.md#prompt_prediction)** – Seit Version 2.12.0 ist die Vorhersage der nächsten Eingabe in Terminal, Desktop-App und Weboberfläche voreingestellt. Nach abgeschlossenen Zügen kann dafür eine weitere Anfrage mit dem gesamten Verlauf an das Modell gehen. Mit `enabled = false` unter `[prompt_prediction]` lässt sie sich abschalten.

### 29.12.2026

- [Claude Code](https://code.claude.com/docs/en/sub-agents), [Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents) und [OpenCode](https://opencode.ai/docs/agents/) können das Modell der Hauptsitzung für Unteragenten übernehmen. Eigene Modellvorgaben für Helfer begrenzen diese Übernahme. Seit Claude Code [2.1.251](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md#21251) haben ausdrückliche Zuweisungen Vorrang vor dem Helferstandard. Seit [2.1.257](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md#21257) lässt sich der Standard auch erzwingen.
- **[Claude Code](https://code.claude.com/docs/en/model-config)** – Die Umgebungsvariable `CLAUDE_CODE_AUTO_COMPACT_WINDOW` kann die in der Oberfläche gewählte Fenstergröße für die automatische Zusammenfassung übersteuern.

### 22.12.2026

- **[Codex](https://developers.openai.com/codex/config-reference/)** – Mit derselben festen Grenze begann die Zusammenfassung in zwei unterschiedlich großen Kontextfenstern bei 69 % bzw. 94 % Auslastung. Prüfe die Grenze nach einem Modellwechsel.
- **[Codex](https://developers.openai.com/codex/speed/)** – Bei gleicher Tokenmenge kann der Schnellmodus mehr Kontingent verbrauchen als der Standardmodus.
- **[Kimi Code](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/configuration/config-files.md)** – Die Reserve für die Modellausgabe und die prozentuale Grenze für die automatische Zusammenfassung lassen sich getrennt einstellen.

### 15.12.2026

- **[Kimi Code](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/configuration/config-files.md)** – Eine Grenze für Versuche pro Schritt begrenzt die Gesamtzahl der Schritte pro Anfrage nicht. Dafür gibt es `max_steps_per_turn`.

### 14.12.2026

- **[Claude Code](https://code.claude.com/docs/en/env-vars)** – In einzelnen Messreihen hat sich die mittlere Länge der Shell-Ausgaben mehr als verdreifacht. Mit `bashOutputMaxChars` lässt sich der Standardwert von 30.000 Zeichen pro Bash-Ausgabe senken.

## English

### 2027-01-01

- **[Kimi Code](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/configuration/config-files.md#prompt_prediction)** – Since version 2.12.0, predicting your next prompt is on by default in the terminal, desktop app and web UI. After completed turns, this can send another request with the full history to the model. Set `enabled = false` under `[prompt_prediction]` to turn it off.

### 2026-12-29

- [Claude Code](https://code.claude.com/docs/en/sub-agents), [Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents) and [OpenCode](https://opencode.ai/docs/agents/) can pass the main session’s model on to subagents. Set separate models for helpers to limit inheritance. Since Claude Code [2.1.251](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md#21251), explicit assignments take precedence over the subagent default. Version [2.1.257](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md#21257) added an option to enforce that default.
- **[Claude Code](https://code.claude.com/docs/en/model-config)** – The `CLAUDE_CODE_AUTO_COMPACT_WINDOW` environment variable can override the auto-compaction window selected in the interface.

### 2026-12-22

- **[Codex](https://developers.openai.com/codex/config-reference/)** – With the same fixed threshold, compaction started at 69% and 94% of capacity in two different context windows. Check the threshold after switching models.
- **[Codex](https://developers.openai.com/codex/speed/)** – Fast mode can consume more quota than standard mode for the same number of tokens.
- **[Kimi Code](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/configuration/config-files.md)** – You can set the reserve for model output separately from the percentage threshold for automatic compaction.

### 2026-12-15

- **[Kimi Code](https://github.com/MoonshotAI/kimi-code/blob/main/docs/en/configuration/config-files.md)** – Limiting attempts per step leaves the total number of steps per turn unchanged. Use `max_steps_per_turn` to set that limit.

### 2026-12-14

- **[Claude Code](https://code.claude.com/docs/en/env-vars)** – Average shell output length more than tripled in some samples. Use `bashOutputMaxChars` to lower the default limit of 30,000 characters per Bash result.
