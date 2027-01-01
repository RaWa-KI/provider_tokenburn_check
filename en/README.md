# Providercheck (English)

[Changelog on GitHub](https://github.com/RaWa-KI/provider_tokenburn_check/blob/main/CHANGELOG.md#english)

Clean-room folder for a **read-only** first-pass audit of local AI coding
tools (token burn / quota waste).

The audit covers every installed AI coding tool, for example Claude Code,
Codex, Cursor (now Grok Build), GitHub Copilot, Gemini CLI, Antigravity, Grok, Kimi Code or
OpenCode (full list: `tools_to_consider` in `audit.yaml`). For Codex and
Claude Code the run also analyses your own logs with one measurement tool
each.

The audit also checks when helpers inherit the main session model.
It separates runs from replies and checks intended role overrides
using existing logs. See `audit.yaml` under
`subagent_model_inheritance`.

## Start

1. Open your AI coding agent **with this folder (`en/`) as the working
   directory** (not the package root above it).
2. Send exactly:

```text
Run STARTPROMPT.md
```

Prefer for Grok:

```powershell
pwsh -NoProfile -File tools/Start-CleanRoomGrok.ps1
```

Without PowerShell (e.g. Linux/macOS) the equivalent, from this folder:

```sh
grok --cwd "$PWD" --no-memory
```

Findings are written under `tasks/<run>/evidence/`.

## Platforms

Runs on Windows, Linux and macOS. Requires Python 3.10+
(Linux/macOS `python3`, Windows `python`); PowerShell is optional.

- Optional for older, compressed Codex archives: module `zstandard`
  (`pip install zstandard`; Debian/Ubuntu: `sudo apt install python3-zstandard`,
  because `pip` is locked for the system Python there).
- Under WSL the run audits the Linux side (`~` is the Linux home). Tools on
  the Windows side are separate installations and need their own run there.

## About local start anchors

This folder ships local `AGENTS.md` / `CLAUDE.md` / `.grok/rules` for **all
providers** so the session can treat the directory as a **neutral clean room**.

**Local start anchors do not fully override or disable user-global start
anchors** — skills and hooks may still load. What they enable is a
**first-pass check**: they displace project-level instructions and should
**abort a default session start** (resume, foreign handoffs/briefings) for
this run.

Treat results as a triage pass, not a guarantee that every global preference
was ignored.

## Rules of the run

- Read-only against your real tool configs (no silent edits).
- No secrets in the report.
- One task folder per run; each provider writes only its own handoff namespace.
- Your own run folders (`tasks/<run>/`) are git-ignored and stay local —
  the repo stays blank.

## Report bugs and contribute

Something not working, or got an idea? The
[contributing guide](https://github.com/RaWa-KI/provider_tokenburn_check/blob/main/CONTRIBUTING.md)
explains how to report a bug or propose a change, including a copy-paste
prompt for your AI.
