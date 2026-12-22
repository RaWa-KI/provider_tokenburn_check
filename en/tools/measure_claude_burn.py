#!/usr/bin/env python3
"""measure_claude_burn.py - Read-only Claude Code token-burn self-check.

Aggregates the local Claude Code session logs (<config folder>/projects,
incl. subagent logs) per version and model, and flags two known drivers:
the model reads whole files through shell commands instead of using the
read, search and edit tools, so every shell output grows the context; and
a large history that is sent along with every answer.

  1. Mean length of shell outputs, share of outputs above 10,000 characters
     (Code Mode: the output of the REPL tool, which runs the code)
  2. Share of shell, read, search and edit calls
  3. The "bashFirst" field of the auto-mode attachment (vendor assignment)
  4. Steps between two versions (same model, surface, session kind, field),
     also a slow rise against the first version of the period
  5. Steps between days within the same version (change not tied to a version)
  6. History per answer, cache share, compaction level, startup load per surface

Reads lengths, token counts, tool names, versions and model names only; never prints
prompts, commands, outputs, paths or project names. No network, no writes.
Python 3.10+, standard library only. Runs on Windows, Linux and macOS.
Claude folder: --claude-home, else $CLAUDE_CONFIG_DIR, else ~/.claude.

Usage:  python3 tools/measure_claude_burn.py [--days 30] [--claude-home DIR]
        (Windows: python instead of python3)
"""
import argparse, collections, concurrent.futures, datetime, glob, json, os, re, statistics

SHELL = {"Bash", "PowerShell"}
READ = {"Read"}
SEARCH = {"Grep", "Glob"}
EDIT = {"Edit", "MultiEdit", "NotebookEdit"}
CODE = {"REPL"}       # Code Mode: the model calls only REPL, its output enters the context
OUTPUT = SHELL | CODE
FROM_CODE = ("repl_", "toolu_cc_")  # ids of calls made inside Code Mode code (docs: code-mode)
LARGE = 10_000        # characters; "large" shell output
STEP_FACTOR = 2.0     # mean shell output at least doubled between versions
MIX_DROP = 0.5        # search+edit share at most half of the version before
MIX_MIN = 5.0         # percent; below this the share is too small to compare
LEVEL_LARGE = 20.0    # percent of shell outputs above LARGE = high level, even without a step
MARKERS = ('"tool_use"', '"tool_result"', '"auto_mode"', '"usage"', '"compact_boundary"')
BIG_HISTORY = 200_000  # tokens sent along with one answer
MIN_START = 3         # new sessions per surface needed for a startup value


def resolve_claude_home(override=None):
    """Claude Code data folder and where the choice came from."""
    if override:
        raw, source = override, "--claude-home"
    elif os.environ.get("CLAUDE_CONFIG_DIR"):
        raw, source = os.environ["CLAUDE_CONFIG_DIR"], "CLAUDE_CONFIG_DIR"
    else:
        raw, source = "~/.claude", "default"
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


def history_tokens(usage):
    return sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))


def read_file(job):
    """One log file: tool calls, usage per answer, compactions, startup load.

    Runs in a worker process. Copies of the same call or answer in other
    files are dropped later in scan(), oldest file first.
    """
    path, cutoff = job
    calls, flag, first_flag = {}, None, None
    answers, compactions, start, first_ts, pending = {}, [], None, None, None
    in_subagent_folder = "subagents" in path.replace(os.sep, "/").split("/")
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    with fh:
        for line in fh:
            if first_ts is not None and not any(m in line for m in MARKERS):
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict):
                continue
            ts = entry.get("timestamp") or ""
            first_ts = first_ts or ts or None
            if entry.get("subtype") == "compact_boundary" and ts >= cutoff:
                pending = (entry.get("compactMetadata") or {}).get("preTokens")
                continue
            att = entry.get("attachment")
            if isinstance(att, dict) and att.get("type") == "auto_mode":
                value = att.get("bashFirst")
                flag = "yes" if value is True else "no" if value is False else "no field"
                first_flag = first_flag or flag
                continue
            msg = entry.get("message")
            if not isinstance(msg, dict):
                continue
            usage = msg.get("usage")
            if isinstance(usage, dict) and msg.get("id") and ts >= cutoff and history_tokens(usage):
                kind = "subagent" if in_subagent_folder or entry.get("isSidechain") else "main"
                size, model = history_tokens(usage), msg.get("model") or "?"
                old = answers.get(msg["id"])
                if old is None or (usage.get("output_tokens") or 0) > old[4]:
                    answers[msg["id"]] = (model, kind, size, usage.get("cache_read_input_tokens") or 0,
                                          usage.get("output_tokens") or 0)
                if pending:
                    compactions.append((model, pending, size))
                    pending = None
                if start is None and kind == "main" and first_ts and first_ts >= cutoff:
                    start = (entry.get("entrypoint") or "?", size)
            content = msg.get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    cid = block.get("id")
                    if (not cid or cid in calls or not entry.get("version")
                            or (entry.get("timestamp") or "") < cutoff):
                        continue
                    kind = "subagent" if in_subagent_folder or entry.get("isSidechain") else "main"
                    tool = block.get("name") or "?"
                    inner = cid.startswith(FROM_CODE)
                    calls[cid] = {"version": entry["version"], "model": msg.get("model") or "?",
                                  "surface": entry.get("entrypoint") or "?", "kind": kind,
                                  "tool": tool, "flag": flag, "chars": None,
                                  "mode": "Code" if inner or tool in CODE else "", "inner": inner,
                                  "day": entry["timestamp"][:10]}
                elif block.get("type") == "tool_result":
                    call = calls.get(block.get("tool_use_id"))
                    if call is not None and call["chars"] is None:
                        call["chars"] = text_length(block.get("content"))
    for call in calls.values():
        # the attachment can follow the first calls; then its value applies to them too
        call["flag"] = call["flag"] or first_flag or "no auto"
    return calls, answers, compactions, start


def read_all(jobs, workers):
    """Results in job order; without worker processes (sandbox, few files) one after the other."""
    if workers > 1 and len(jobs) >= 50:
        done = 0
        try:
            with concurrent.futures.ProcessPoolExecutor(workers) as pool:
                for result in pool.map(read_file, jobs, chunksize=8):
                    done += 1
                    yield result
            return
        except (OSError, RuntimeError, ImportError):  # includes BrokenProcessPool
            jobs = jobs[done:]
    yield from map(read_file, jobs)


def scan(days, home, workers):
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
    use = {"answers": {}, "compactions": [], "starts": collections.defaultdict(list)}
    for result in read_all([(path, cutoff) for _, path in sorted(paths)], workers):
        if result is None:
            unreadable += 1
            continue
        calls, answers, compactions, start = result
        for mid, a in answers.items():
            old = use["answers"].get(mid)
            if old is None or a[4] > old[4]:
                use["answers"][mid] = a
        use["compactions"].extend(compactions)
        if start:
            use["starts"][start[0]].append(start[1])
        for cid, c in calls.items():
            if cid in seen:
                continue
            seen.add(cid)
            # key: model, surface, kind, flag, version, mode, day
            g = groups[(c["model"], c["surface"], c["kind"], c["flag"], c["version"], c["mode"], c["day"])]
            g["calls"] += 1
            g["tools"][c["tool"]] += 1
            # calls made inside code only count in the tool mix; the REPL output carries their result
            if c["tool"] in OUTPUT and not c["inner"] and c["chars"] is not None:
                g["shell"].append(c["chars"])
    return groups, len(paths), unreadable, use


def label(model, mode):
    return f"{model} +Code" if mode else model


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


def is_step(old, new):
    """Outputs at least doubled; mix = search+edit at most halved (if comparable)."""
    if old["mean"] <= 0 or new["mean"] < STEP_FACTOR * old["mean"]:
        return None
    before, after = old["search"] + old["edit"], new["search"] + new["edit"]
    return before >= MIX_MIN and after <= MIX_DROP * before


def find_steps(groups, min_calls):
    """Compare versions within the same model, surface, kind, field and mode.

    Neighbouring versions first. Without such a step, also the first version
    of the period as a base: a slow rise over several versions (each step
    below the factor) shows up there. Yields (line, old_v, old, new_v, new,
    mix, slow).
    """
    by_version = merge(groups, lambda k: k[:6])
    lines = collections.defaultdict(list)
    for key, g in by_version.items():
        s = stats(g)
        if s["calls"] >= min_calls and s["n"] >= min_calls / 4:
            lines[(key[0], key[1], key[2], key[3], key[5])].append((key[4], s))
    for key in sorted(lines):
        rows = sorted(lines[key], key=lambda r: version_key(r[0]))
        neighbour = False
        for (old_v, old), (new_v, new) in zip(rows, rows[1:]):
            mix = is_step(old, new)
            if mix is not None:
                neighbour = True
                yield key, old_v, old, new_v, new, mix, False
        if neighbour or len(rows) < 3:
            continue
        base_v, base = rows[0]
        for new_v, new in rows[2:]:
            mix = is_step(base, new)
            if mix is not None:
                yield key, base_v, base, new_v, new, mix, True
                break


def find_day_steps(groups, min_calls):
    """Same version, later day: outputs at least doubled against its first day."""
    lines = collections.defaultdict(list)
    for key, g in groups.items():
        s = stats(g)
        if s["calls"] >= min_calls and s["n"] >= min_calls / 4:
            lines[key[:6]].append((key[6], s))
    for key in sorted(lines):
        rows = sorted(lines[key])
        first_day, first = rows[0]
        for day, s in rows[1:]:
            mix = is_step(first, s)
            if mix is not None:
                yield key, first_day, first, day, s, mix
                break


def print_history(use, min_calls):
    """Section 5: how much history every answer carries, and where it is cut."""
    print("\n== 5) History per answer (tokens sent along incl. cache), compactions, startup load ==")
    if not use["answers"]:
        print("   no usage data in the logs - N/A")
        return
    rows = collections.defaultdict(lambda: [0, 0, 0, 0])  # answers, tokens, cached, tokens of big answers
    for model, kind, size, cached, _out in use["answers"].values():
        g = rows[(model, kind)]
        g[0] += 1; g[1] += size; g[2] += cached
        g[3] += size if size > BIG_HISTORY else 0
    print(f"{'Model':28}{'Kind':12}{'Answers':>10}{'M tok':>10}{'Cache%':>8}{'kTok/answ.':>11}{'>200k%':>8}")
    for (m, k), (n, tok, cached, big) in sorted(rows.items()):
        if n >= min_calls:
            print(f"{m:28}{k:12}{n:>10}{tok / 1e6:>10.1f}{100 * cached / tok:>7.1f}%{tok / n / 1e3:>11.0f}{100 * big / tok:>7.0f}%")
    cuts = collections.defaultdict(list)
    for model, before, after in use["compactions"]:
        cuts[model].append((before, after))
    for m, pairs in sorted(cuts.items()):
        n = len(pairs)
        a, b = (statistics.median(x[i] for x in pairs) / 1e3 for i in (0, 1))
        print(f"   compaction {m}: {n} time(s), median at {a:.0f} kTok, afterwards {b:.0f} kTok")
    starts = {s: (statistics.median(v) / 1e3, len(v)) for s, v in use["starts"].items() if len(v) >= MIN_START}
    for s, (v, n) in sorted(starts.items()):
        print(f"   startup load {s}: median {v:.0f} kTok ({n} new sessions)")
    main_rows = [g for (_, k), g in rows.items() if k == "main"]
    total = sum(g[1] for g in main_rows)
    if total and sum(g[0] for g in main_rows) >= min_calls:
        p = 100 * sum(g[3] for g in main_rows) / total
        if p >= 50:
            print(f"!! LARGE HISTORY: {p:.0f} % of the tokens in main sessions come from answers with more than 200,000 tokens of history - see audit.yaml known_countermeasures.late_compaction")
    for (m, k), (n, tok, cached, _big) in sorted(rows.items()):
        p = 100 * cached / tok
        if n >= min_calls and p < 50:
            print(f"!! CACHE DROP: {m}, {k}: only {p:.0f} % from the cache (guide value above 50 %)")
    if len(starts) > 1:
        a, b = max(starts, key=lambda x: starts[x][0]), min(starts, key=lambda x: starts[x][0])
        f = starts[a][0] / starts[b][0]
        if f >= 1.3:
            print(f"HINT STARTUP LOAD: {a} starts with {f:.1f} times as much as {b} - check the tools, skills and connectors of this surface")


HEAD = (f"{'Calls':>8}{'Shell mean':>13}{'>10k':>6}{'Shell%':>8}{'Read%':>8}{'Search%':>9}{'Edit%':>9}")


def row(s):
    return (f"{s['calls']:>8}{s['mean']:>13.0f}{s['large']:>5.0f}%{s['shell']:>7.1f}%"
            f"{s['read']:>7.1f}%{s['search']:>8.1f}%{s['edit']:>8.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--min-calls", type=int, default=80, help="do not show or compare smaller groups (default 80)")
    ap.add_argument("--claude-home", default=None, help="Claude data folder (default: $CLAUDE_CONFIG_DIR, else ~/.claude)")
    ap.add_argument("--workers", type=int, default=min(4, max(1, (os.cpu_count() or 1) // 4)),
                    help="parallel reader processes (default: a quarter of the processor cores, at most 4)")
    args = ap.parse_args()

    home, source = resolve_claude_home(args.claude_home)
    print(f"Claude folder: {tilde(home)} ({source})")
    if not os.path.isdir(os.path.join(home, "projects")):
        print("No session logs found - Claude Code measurement N/A (not installed, or other folder via --claude-home)")
        return
    groups, n_files, unreadable, use = scan(args.days, home, args.workers)
    print(f"Log files in the period ({args.days} days): {n_files}")
    if unreadable:
        print(f"HINT: {unreadable} file(s) not readable, skipped")
    if not groups:
        print("   no tool calls in the period - N/A")
        return

    print("\n== 1) Per version and model (Shell mean = mean length of a shell output in characters; +Code = Code Mode, output of REPL) ==")
    print(f"{'Version':10}{'Model':28}{HEAD}")
    total = merge(groups, lambda k: (k[4], label(k[0], k[5])))
    hidden = 0
    for key in sorted(total, key=lambda k: (version_key(k[0]), k[1])):
        s = stats(total[key])
        if s["calls"] < args.min_calls:
            hidden += 1
            continue
        print(f"{key[0]:10}{key[1]:28}{row(s)}")
    if hidden:
        print(f"   {hidden} group(s) below {args.min_calls} calls hidden (--min-calls)")

    print("\n== 2) Field bashFirst ('shell first' assignment, only logged in auto mode) ==")
    print(f"{'Version':10}{'Model':28}{'bashFirst':11}{HEAD}")
    by_flag = merge(groups, lambda k: (k[4], label(k[0], k[5]), k[3]))
    for key in sorted(by_flag, key=lambda k: (version_key(k[0]), k[1], k[2])):
        s = stats(by_flag[key])
        if s["calls"] >= args.min_calls:
            mark = "  !! LEVEL" if key[2] == "yes" and high_level(s) else ""
            print(f"{key[0]:10}{key[1]:28}{key[2]:11}{row(s)}{mark}")

    print("\n== 3) Steps between two versions (same model, same surface, same session kind, same field; without a jump also against the first version) ==")
    found = False
    for key, old_v, old, new_v, new, mix, slow in find_steps(groups, args.min_calls):
        found = True
        model, surface, kind, flag, mode = key
        if mix and flag == "yes":
            name = "SHELL-FIRST"
        elif mix:
            name = "SHELL-INSTEAD-OF-TOOL"
        else:
            name = "SHELL-OUTPUT-STEP"
        how = f" (slow, against {old_v})" if slow else ""
        print(f"!! {name}{how}: {label(model, mode)}, {surface}, {kind}, bashFirst={flag}: {old_v} -> {new_v}: "
              f"shell mean {old['mean']:.0f} -> {new['mean']:.0f} characters ({new['mean'] / old['mean']:.1f}x), "
              f"search {old['search']:.0f} -> {new['search']:.0f} %, edit {old['edit']:.0f} -> {new['edit']:.0f} % "
              f"({old['n']} / {new['n']} shell outputs)")
    if not found:
        print("   no step; without two comparable versions in the period this is not an all-clear (raise --days)")

    print("\n== 4) Per day (UTC; versions: most frequent, then number of others) ==")
    print(f"{'Day':12}{'Model':28}{'Versions':16}{HEAD}")
    by_day = merge(groups, lambda k: (k[6], label(k[0], k[5])))
    versions = collections.defaultdict(collections.Counter)
    for k, g in groups.items():
        versions[(k[6], label(k[0], k[5]))][k[4]] += g["calls"]
    for key in sorted(by_day):
        s = stats(by_day[key])
        if s["calls"] >= args.min_calls:
            top = versions[key].most_common()
            vtext = top[0][0] + (f" +{len(top) - 1}" if len(top) > 1 else "")
            print(f"{key[0]:12}{key[1]:28}{vtext:16}{row(s)}")
    day_found = False
    for key, first_day, first, day, s, mix in find_day_steps(groups, args.min_calls):
        day_found = True
        model, surface, kind, flag, version, mode = key
        name = "!! DAY-STEP" if mix else "HINT DAY-RISE"
        print(f"{name}: {label(model, mode)}, {surface}, {kind}, bashFirst={flag}, version {version}: "
              f"{first_day} -> {day}: shell mean {first['mean']:.0f} -> {s['mean']:.0f} characters "
              f"({s['mean'] / first['mean']:.1f}x), search {first['search']:.0f} -> {s['search']:.0f} %, "
              f"edit {first['edit']:.0f} -> {s['edit']:.0f} %")
    if not day_found:
        print("   no day step within a version")

    print_history(use, args.min_calls)

    print("\nReading aid: SHELL-FIRST = outputs at least doubled, search and edit at least halved, "
          "field bashFirst set; see audit.yaml known_provider_incidents and known_countermeasures. "
          "SHELL-INSTEAD-OF-TOOL = the same without the field. "
          "SHELL-OUTPUT-STEP = longer outputs only, check your own way of working. "
          "(slow, against X) = no single version jump, but doubled against the first version of the period. "
          "LEVEL in (2) = every fifth shell output above 10,000 characters and hardly any search/edit, a driver even without a version to compare. The field alone is not a finding, only a step or the level is. "
          "DAY-STEP = same version, outputs at least twice as long on a later day and search+edit at least halved: "
          "the change came without a version change (vendor assignment); an older version does not help then. "
          "DAY-RISE = longer outputs only with the same tool mix, usually different work that day. "
          "+Code = Code Mode: the output of REPL is measured; calls made from the code only count in the tool mix. "
          "LARGE HISTORY in (5) = the history itself is the driver, even if compaction is early enough in percent. "
          "main = main session; for subagents and small groups a different task can also explain the step.")


if __name__ == "__main__":
    main()
