#!/usr/bin/env python3
"""new_neutral_task.py - Neutralen Audit-Task anlegen (plattformneutral).

Gleichwertig zu New-NeutralTask.ps1, aber ohne PowerShell: laeuft mit dem
Python, das der Lauf ohnehin fuer measure_codex_burn.py braucht (Windows,
Linux, macOS). Nur Standardbibliothek, schreibt ausschliesslich unter
tasks/<Lauf>/ dieses Ordners.

Aufruf:  python3 tools/new_neutral_task.py --task-name token-burn-audit [--dry-run]
         (Windows: python statt python3)
"""
import argparse, datetime, json, os, re, sys

PROVIDER_DIRS = [".claude", ".grok", ".codex", ".kimi-code"]


def handoff_text(provider_dir, created):
    return f"""# Neutral-Task-Handoff ({provider_dir})

- Aktualisiert: {created}
- Scope: neutral-task
- Provider-Surface: {provider_dir}
- Status: active

## Ergebnis

Ausstehend.

## Evidenz

Ausstehend.

## Offene Punkte

Ausstehend.

## Regel

Nur diese Provider-Surface aktualisiert diese Datei.
"""


def task_text(task_name, created):
    return f"""# {task_name}

- session_scope: neutral-task
- created: {created}
- status: active

## Auftrag

Read-only Token-Burn- / Quota-Erstprüfung (`audit.yaml` im Ordner-Root).

## Provider-Handoffs

Jede Surface besitzt `.claude/`, `.grok/`, `.codex/` oder `.kimi-code/`
(`session-handoff.md`, `session-tts.txt`). Keine Writes in fremde Namespaces.
"""


def main():
    ap = argparse.ArgumentParser(description="Neutralen Audit-Task anlegen.")
    ap.add_argument("--task-name", required=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="nur anzeigen, was angelegt wuerde")
    args = ap.parse_args()

    neutral_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sentinel_path = os.path.join(neutral_root, ".neutral-task-anchor.json")
    if not os.path.isfile(sentinel_path):
        sys.exit(f"Neutral-Sentinel fehlt: {sentinel_path}")
    with open(sentinel_path, encoding="utf-8-sig") as fh:
        sentinel = json.load(fh)
    if sentinel.get("sessionScope") != "neutral-task":
        sys.exit("Ungueltiger Neutral-Sentinel (sessionScope muss neutral-task sein).")

    slug = re.sub(r"[^a-z0-9]+", "-", args.task_name.strip().lower()).strip("-")
    if not slug:
        sys.exit("TaskName ergibt keinen sicheren Ordnernamen.")

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tasks_root = os.path.join(neutral_root, "tasks")
    task_root = os.path.abspath(os.path.join(tasks_root, f"{stamp}--{slug}"))
    if os.path.commonpath([neutral_root, task_root]) != neutral_root:
        sys.exit("Task-Pfad verlaesst den neutralen Root.")
    if os.path.exists(task_root):
        sys.exit(f"Task-Ordner existiert bereits: {task_root}")

    result = {"TaskRoot": task_root, "Created": False,
              "SessionScope": "neutral-task", "ProviderHandoffDirs": PROVIDER_DIRS}
    if args.dry_run:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    created = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    files = {
        ("TASK.md",): task_text(args.task_name, created),
        ("docs", "README.md"): "# Task-Doku\n\nNotizen nur fuer diesen neutralen Audit-Lauf.\n",
        ("evidence", "README.md"): "# Evidenz\n\nAudit-Report und Rohnotizen hier ablegen.\n",
    }
    for provider_dir in PROVIDER_DIRS:
        files[(provider_dir, "session-handoff.md")] = handoff_text(provider_dir, created)
        files[(provider_dir, "session-tts.txt")] = (
            f"Neutraler Task {args.task_name} ({provider_dir}): angelegt, Arbeit ausstehend.\n")

    os.makedirs(task_root)
    for sub in ["docs", "evidence"] + PROVIDER_DIRS:
        os.mkdir(os.path.join(task_root, sub))
    for parts, text in files.items():
        # "x" = nie ueberschreiben; newline="\n" = gleiche Dateien auf jedem System
        with open(os.path.join(task_root, *parts), "x", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    result["Created"] = True
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
