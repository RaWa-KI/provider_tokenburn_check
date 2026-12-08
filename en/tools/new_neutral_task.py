#!/usr/bin/env python3
"""new_neutral_task.py - Create a neutral audit task (cross-platform).

Equivalent to New-NeutralTask.ps1, but without PowerShell: runs with the
Python the run already needs for measure_codex_burn.py (Windows, Linux,
macOS). Standard library only, writes exclusively under tasks/<run>/ of
this folder.

Usage:  python3 tools/new_neutral_task.py --task-name token-burn-audit [--dry-run]
        (Windows: python instead of python3)
"""
import argparse, datetime, json, os, re, sys

PROVIDER_DIRS = [".claude", ".grok", ".codex", ".kimi-code"]


def handoff_text(provider_dir, created):
    return f"""# Neutral-task handoff ({provider_dir})

- Updated: {created}
- Scope: neutral-task
- Provider-surface: {provider_dir}
- Status: active

## Result

Pending.

## Evidence

Pending.

## Open points

Pending.

## Rule

Only this provider surface updates this file.
"""


def task_text(task_name, created):
    return f"""# {task_name}

- session_scope: neutral-task
- created: {created}
- status: active

## Assignment

Read-only token-burn / quota first-pass audit (`audit.yaml` at repo root).

## Provider handoffs

Each surface owns `.claude/`, `.grok/`, `.codex/`, or `.kimi-code/`
(`session-handoff.md`, `session-tts.txt`). No cross-namespace writes.
"""


def main():
    ap = argparse.ArgumentParser(description="Create a neutral audit task.")
    ap.add_argument("--task-name", required=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="only show what would be created")
    args = ap.parse_args()

    neutral_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sentinel_path = os.path.join(neutral_root, ".neutral-task-anchor.json")
    if not os.path.isfile(sentinel_path):
        sys.exit(f"Neutral sentinel missing: {sentinel_path}")
    with open(sentinel_path, encoding="utf-8-sig") as fh:
        sentinel = json.load(fh)
    if sentinel.get("sessionScope") != "neutral-task":
        sys.exit("Invalid neutral sentinel (sessionScope must be neutral-task).")

    slug = re.sub(r"[^a-z0-9]+", "-", args.task_name.strip().lower()).strip("-")
    if not slug:
        sys.exit("TaskName does not produce a safe folder name.")

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    tasks_root = os.path.join(neutral_root, "tasks")
    task_root = os.path.abspath(os.path.join(tasks_root, f"{stamp}--{slug}"))
    if os.path.commonpath([neutral_root, task_root]) != neutral_root:
        sys.exit("Task path escaped the neutral root.")
    if os.path.exists(task_root):
        sys.exit(f"Task folder already exists: {task_root}")

    result = {"TaskRoot": task_root, "Created": False,
              "SessionScope": "neutral-task", "ProviderHandoffDirs": PROVIDER_DIRS}
    if args.dry_run:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    created = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    files = {
        ("TASK.md",): task_text(args.task_name, created),
        ("docs", "README.md"): "# Task docs\n\nNotes for this neutral audit run only.\n",
        ("evidence", "README.md"): "# Evidence\n\nPut the audit report and raw notes here.\n",
    }
    for provider_dir in PROVIDER_DIRS:
        files[(provider_dir, "session-handoff.md")] = handoff_text(provider_dir, created)
        files[(provider_dir, "session-tts.txt")] = (
            f"Neutral task {args.task_name} ({provider_dir}): created, work pending.\n")

    os.makedirs(task_root)
    for sub in ["docs", "evidence"] + PROVIDER_DIRS:
        os.mkdir(os.path.join(task_root, sub))
    for parts, text in files.items():
        # "x" = never overwrite; newline="\n" = identical files on every system
        with open(os.path.join(task_root, *parts), "x", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    result["Created"] = True
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
