#!/usr/bin/env python3
"""measure_claude_burn.py - Read-only Claude Code "shell first" self-check.

Aggregates the local Claude Code session logs (<config folder>/projects,
incl. subagent logs) per version and model, and flags one known driver:
the model reads whole files through shell commands instead of using the
read, search and edit tools, so every shell output grows the context.

  1. Mean length of shell outputs, share of outputs above 10,000 characters
  2. Share of shell, read, search and edit calls
  3. The "bashFirst" field of the auto-mode attachment (vendor assignment)
  4. Steps between two versions (same model, surface, session kind, field)

Reads lengths, tool names, versions and model names only; never prints
prompts, commands, outputs, paths or project names. No network, no writes.
Python 3.10+, standard library only. Runs on Windows, Linux and macOS.
Claude-Ordner: --claude-home, sonst $CLAUDE_CONFIG_DIR, sonst ~/.claude.

Usage:  python3 tools/measure_claude_burn.py [--days 30] [--claude-home DIR]
        (Windows: python instead of python3)
"""
import argparse, collections, datetime, glob, json, os, re

SHELL = {"Bash", "PowerShell"}
READ = {"Read"}
SEARCH = {"Grep", "Glob"}
EDIT = {"Edit", "MultiEdit", "NotebookEdit"}
LARGE = 10_000        # characters; "large" shell output
STEP_FACTOR = 2.0     # mean shell output at least doubled between versions
MIX_DROP = 0.5        # search+edit share at most half of the version before
MIX_MIN = 5.0         # percent; below this the share is too small to compare
LEVEL_LARGE = 20.0    # percent of shell outputs above LARGE = high level, even without a step
MARKERS = ('"tool_use"', '"tool_result"', '"auto_mode"')


def resolve_claude_home(override=None):
    """Claude Code data folder and where the choice came from."""
    if override:
        raw, source = override, "--claude-home"
    elif os.environ.get("CLAUDE_CONFIG_DIR"):
        raw, source = os.environ["CLAUDE_CONFIG_DIR"], "CLAUDE_CONFIG_DIR"
    else:
        raw, source = "~/.claude", "Standard"
    return os.path.abspath(os.path.expanduser(raw)), source


def tilde(path):
    """Show paths below the home folder as ~/... (no user name in reports)."""
    home = os.path.expanduser("~")
    if path == home or path.startswith(home + os.sep):
        return "~" + path[len(home):].replace(os.sep, "/")
    return path


def version_key(version):
    return [int(n) for n in re.findall(r"\d+", version)]


def text_length(content):
    """Length of a tool result; images and other blocks do not count."""
    if isinstance(content, str):
        return len(content)
    if isinstance(content, list):
        return sum(len(c.get("text") or "") for c in content
                   if isinstance(c, dict) and c.get("type") == "text")
    return 0


def read_calls(path, cutoff, seen):
    """Tool calls of one log file as dicts; `seen` drops copied calls."""
    calls, flag, first_flag = {}, None, None
    in_subagent_folder = "subagents" in path.replace(os.sep, "/").split("/")
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not any(m in line for m in MARKERS):
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue
            att = entry.get("attachment")
            if isinstance(att, dict) and att.get("type") == "auto_mode":
                value = att.get("bashFirst")
                flag = "ja" if value is True else "nein" if value is False else "ohne Feld"
                first_flag = first_flag or flag
                continue
            msg = entry.get("message")
            if not isinstance(msg, dict):
                continue
            content = msg.get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    cid = block.get("id")
                    if (not cid or cid in seen or not entry.get("version")
                            or (entry.get("timestamp") or "") < cutoff):
                        continue
                    seen.add(cid)
                    kind = "Unteragent" if in_subagent_folder or entry.get("isSidechain") else "Haupt"
                    calls[cid] = {"version": entry["version"], "model": msg.get("model") or "?",
                                  "surface": entry.get("entrypoint") or "?", "kind": kind,
                                  "tool": block.get("name") or "?", "flag": flag, "chars": None}
                elif block.get("type") == "tool_result":
                    call = calls.get(block.get("tool_use_id"))
                    if call is not None and call["chars"] is None:
                        call["chars"] = text_length(block.get("content"))
    for call in calls.values():
        # the attachment can follow the first calls; then its value applies to them too
        call["flag"] = call["flag"] or first_flag or "kein Auto"
    return calls.values()


def scan(days, home):
    start = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    cutoff = start.strftime("%Y-%m-%dT%H:%M:%S")
    paths = []
    for path in glob.glob(os.path.join(glob.escape(home), "projects", "**", "*.jsonl"), recursive=True):
        try:
            if os.path.getmtime(path) >= start.timestamp():
                paths.append((os.path.getmtime(path), path))
        except OSError:
            continue
    groups = collections.defaultdict(lambda: {"calls": 0, "tools": collections.Counter(), "shell": []})
    seen, unreadable = set(), 0
    for _, path in sorted(paths):
        try:
            calls = read_calls(path, cutoff, seen)
        except OSError:
            unreadable += 1
            continue
        for c in calls:
            g = groups[(c["model"], c["surface"], c["kind"], c["flag"], c["version"])]
            g["calls"] += 1
            g["tools"][c["tool"]] += 1
            if c["tool"] in SHELL and c["chars"] is not None:
                g["shell"].append(c["chars"])
    return groups, len(paths), unreadable


def merge(groups, key_of):
    out = collections.defaultdict(lambda: {"calls": 0, "tools": collections.Counter(), "shell": []})
    for key, g in groups.items():
        o = out[key_of(key)]
        o["calls"] += g["calls"]
        o["tools"].update(g["tools"])
        o["shell"].extend(g["shell"])
    return out


def stats(g):
    def share(names):
        return 100 * sum(g["tools"][n] for n in names) / max(g["calls"], 1)
    n = len(g["shell"])
    return {"calls": g["calls"], "n": n, "mean": sum(g["shell"]) / n if n else 0.0,
            "large": 100 * sum(1 for x in g["shell"] if x > LARGE) / n if n else 0.0,
            "shell": share(SHELL), "read": share(READ), "search": share(SEARCH), "edit": share(EDIT)}


def high_level(s):
    """Whole-file reading through the shell, visible without an older version to compare."""
    return s["large"] >= LEVEL_LARGE and s["search"] + s["edit"] < MIX_MIN


def find_steps(groups, min_calls):
    """Compare neighbouring versions within the same model, surface, kind and field."""
    lines = collections.defaultdict(list)
    for key, g in groups.items():
        s = stats(g)
        if s["calls"] >= min_calls and s["n"] >= min_calls / 4:
            lines[key[:4]].append((key[4], s))
    for key in sorted(lines):
        rows = sorted(lines[key], key=lambda r: version_key(r[0]))
        for (old_v, old), (new_v, new) in zip(rows, rows[1:]):
            if old["mean"] <= 0 or new["mean"] < STEP_FACTOR * old["mean"]:
                continue
            before, after = old["search"] + old["edit"], new["search"] + new["edit"]
            mix = before >= MIX_MIN and after <= MIX_DROP * before
            yield key, old_v, old, new_v, new, mix


HEAD = (f"{'Aufrufe':>8}{'Shell-Mittel':>13}{'>10k':>6}{'Shell%':>8}{'Lesen%':>8}{'Suchen%':>9}{'Bearb.%':>9}")


def row(s):
    return (f"{s['calls']:>8}{s['mean']:>13.0f}{s['large']:>5.0f}%{s['shell']:>7.1f}%"
            f"{s['read']:>7.1f}%{s['search']:>8.1f}%{s['edit']:>8.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--min-calls", type=int, default=80, help="kleinere Gruppen nicht zeigen und nicht vergleichen (Standard 80)")
    ap.add_argument("--claude-home", default=None, help="Claude-Datenordner (Standard: $CLAUDE_CONFIG_DIR, sonst ~/.claude)")
    args = ap.parse_args()

    home, source = resolve_claude_home(args.claude_home)
    print(f"Claude-Ordner: {tilde(home)} ({source})")
    if not os.path.isdir(os.path.join(home, "projects")):
        print("Keine Sitzungsprotokolle gefunden - Claude-Code-Messung N/A (nicht installiert, oder anderer Ordner per --claude-home)")
        return
    groups, n_files, unreadable = scan(args.days, home)
    print(f"Protokolldateien im Zeitraum ({args.days} Tage): {n_files}")
    if unreadable:
        print(f"HINT: {unreadable} Datei(en) nicht lesbar, uebersprungen")
    if not groups:
        print("   keine Werkzeugaufrufe im Zeitraum - N/A")
        return

    print("\n== 1) Je Version und Modell (Shell-Mittel = mittlere Laenge einer Shell-Ausgabe in Zeichen) ==")
    print(f"{'Version':10}{'Modell':28}{HEAD}")
    total = merge(groups, lambda k: (k[4], k[0]))
    hidden = 0
    for key in sorted(total, key=lambda k: (version_key(k[0]), k[1])):
        s = stats(total[key])
        if s["calls"] < args.min_calls:
            hidden += 1
            continue
        print(f"{key[0]:10}{key[1]:28}{row(s)}")
    if hidden:
        print(f"   {hidden} Gruppe(n) unter {args.min_calls} Aufrufen ausgeblendet (--min-calls)")

    print("\n== 2) Feld bashFirst (Zuteilung 'Shell zuerst', nur im Auto-Modus protokolliert) ==")
    print(f"{'Version':10}{'Modell':28}{'bashFirst':11}{HEAD}")
    by_flag = merge(groups, lambda k: (k[4], k[0], k[3]))
    for key in sorted(by_flag, key=lambda k: (version_key(k[0]), k[1], k[2])):
        s = stats(by_flag[key])
        if s["calls"] >= args.min_calls:
            mark = "  !! NIVEAU" if key[2] == "ja" and high_level(s) else ""
            print(f"{key[0]:10}{key[1]:28}{key[2]:11}{row(s)}{mark}")

    print("\n== 3) Knicke zwischen zwei Versionen (gleiches Modell, gleiche Oberflaeche, gleiche Sitzungsart, gleiches Feld) ==")
    found = False
    for key, old_v, old, new_v, new, mix in find_steps(groups, args.min_calls):
        found = True
        model, surface, kind, flag = key
        if mix and flag == "ja":
            label = "SHELL-ZUERST"
        elif mix:
            label = "SHELL-STATT-WERKZEUG"
        else:
            label = "SHELL-AUSGABE-KNICK"
        print(f"!! {label}: {model}, {surface}, {kind}, bashFirst={flag}: {old_v} -> {new_v}: "
              f"Shell-Mittel {old['mean']:.0f} -> {new['mean']:.0f} Zeichen ({new['mean'] / old['mean']:.1f}-fach), "
              f"Suchen {old['search']:.0f} -> {new['search']:.0f} %, Bearbeiten {old['edit']:.0f} -> {new['edit']:.0f} % "
              f"({old['n']} / {new['n']} Shell-Ausgaben)")
    if not found:
        print("   kein Knick; ohne zwei vergleichbare Versionen im Zeitraum ist das kein Freispruch (--days erhoehen)")

    print("\nLesehilfe: SHELL-ZUERST = Ausgaben mindestens verdoppelt, Suchen und Bearbeiten mindestens halbiert, "
          "Feld bashFirst gesetzt; siehe audit.yaml known_provider_incidents und known_countermeasures. "
          "SHELL-STATT-WERKZEUG = dasselbe ohne das Feld. "
          "SHELL-AUSGABE-KNICK = nur laengere Ausgaben, eigene Arbeitsweise pruefen. "
          "NIVEAU in (2) = jede fuenfte Shell-Ausgabe ueber 10.000 Zeichen und kaum Suchen/Bearbeiten, auch ohne Vergleichsversion ein Treiber. Das Feld allein ist kein Befund, erst Knick oder Niveau. "
          "Haupt = Hauptsitzung; bei Unteragenten und kleinen Gruppen kann auch ein anderer Auftrag den Knick erklaeren.")


if __name__ == "__main__":
    main()
