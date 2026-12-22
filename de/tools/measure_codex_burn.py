#!/usr/bin/env python3
"""measure_codex_burn.py - Read-only Codex token-burn self-check.

Aggregates the local Codex rollout logs (~/.codex/sessions and
~/.codex/archived_sessions, incl. .zst) plus the diagnostics DB
~/.codex/logs_2.sqlite, and flags typical current causes:

  1. Provider-side context-window growth per model (window knick)
  2. Step change in tokens per call (config or provider knick)
  3. Retry/poll loops (identical tool commands repeated >= 3x)
  4. Missing guardrail keys in ~/.codex/config.toml
  5. Codex CLI upgrade timeline (correlate behavior changes with updates)
  6. Cache-read share collapse (known provider-side bug class)
  7. needs_follow_up sampling loops in logs_2.sqlite (openai/codex#30086)
  8. Quota percent per million tokens and early window restarts
     (rate_limits in the token_count events)
  9. Auto-compact limit against the real window, observed compaction level
 10. Wait polls (calls that only ask whether something is done), speed tier

No network, no writes, no secrets. Python 3.10+, needs `pip install zstandard`
(Debian/Ubuntu: `sudo apt install python3-zstandard`) for the compressed
archive (works without, but then older days are missing).

Runs on Windows, Linux and macOS.
Codex-Ordner: --codex-home, sonst $CODEX_HOME (wie Codex selbst), sonst ~/.codex.

Usage:  python3 tools/measure_codex_burn.py [--days 30] [--codex-home DIR]
        (Windows: python instead of python3)
"""
import argparse, collections, datetime, glob, io, json, os, re, shutil, sqlite3, statistics, sys, urllib.parse

try:
    import zstandard
    HAVE_ZSTD = True
except ImportError:
    HAVE_ZSTD = False


def resolve_codex_home(override=None):
    """Codex data folder and where the choice came from."""
    if override:
        raw, source = override, "--codex-home"
    elif os.environ.get("CODEX_HOME"):
        raw, source = os.environ["CODEX_HOME"], "CODEX_HOME"
    else:
        raw, source = "~/.codex", "Standard"
    return os.path.abspath(os.path.expanduser(raw)), source


def tilde(path):
    """Show paths below the home folder as ~/... (no user name in reports)."""
    home = os.path.expanduser("~")
    if path == home or path.startswith(home + os.sep):
        return "~" + path[len(home):].replace(os.sep, "/")
    return path


def open_any(path):
    if path.endswith(".zst"):
        if not HAVE_ZSTD:
            return None
        fh = open(path, "rb")
        return io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(fh),
                                encoding="utf-8", errors="replace")
    return open(path, encoding="utf-8", errors="replace")


TEST_PAT = re.compile(r"(test|verify|check|lint|build|pytest|vitest|tsc|eslint|smoke|pruef)", re.I)
RESET_TOLERANCE = 900  # seconds; reset times closer than this are the same quota window

# Guardrail keys that exist in the current Codex config schema and cap
# context/cost growth. Absence is a finding, not an error.
GUARDRAIL_KEYS = [
    "model_auto_compact_token_limit",
    "model_auto_compact_token_limit_scope",
    "model_post_turn_compact_threshold_percent",
    "async_compaction",
    "model_async_compact_threshold_percent",
    "tool_output_token_limit",
    "max_goal_token_budget",
    "project_doc_max_bytes",
    "max_concurrent_threads_per_session",
]


def guardrail_set(text, key):
    """Nur aktive TOML-Zuweisungen zaehlen (key = ...), keine Kommentare.

    Zeilenanfang-Verankerung: '# key = ...' und Erwaehnungen in Kommentaren
    gelten nicht; 'key_scope = ...' kollidiert nicht mit 'key'.
    """
    return re.search(r"^\s*" + re.escape(key) + r"\s*=", text, re.M) is not None


def toml_value(text, key):
    """First active assignment of a key as text (quotes and '_' in numbers removed), else None."""
    m = re.search(r"^\s*" + re.escape(key) + r"\s*=\s*[\"']?([\w.+-]+)", text, re.M)
    return m.group(1).replace("_", "") if m and m.group(1)[:1].isdigit() else (m.group(1) if m else None)


def wait_kind(payload):
    """("cmd" | "agent" | None, wait time in ms or None) of one tool call.

    None = the call does real work. write_stdin without input is a poll too.
    """
    name = payload.get("name")
    if name not in ("wait", "wait_agent", "list_agents", "write_stdin"):
        return None, None
    try:
        args = json.loads(payload.get("arguments") or payload.get("input") or "{}")
    except ValueError:
        args = {}
    args = args if isinstance(args, dict) else {}
    if name == "write_stdin" and args.get("chars"):
        return None, None
    ms = args.get("yield_time_ms")
    return ("agent" if name in ("wait_agent", "list_agents") else "cmd",
            ms if isinstance(ms, (int, float)) else None)


def scan(days, home):
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    paths = [p for p in (glob.glob(os.path.join(home, "sessions", "20*", "*", "*", "*.jsonl"))
                         + glob.glob(os.path.join(home, "archived_sessions", "*.jsonl*")))
             if os.path.basename(p)[8:18] >= cutoff]
    zst_skipped = 0
    per_day = collections.defaultdict(lambda: {
        "sessions": 0, "calls": 0, "input": 0, "cached": 0, "output": 0,
        "loop_calls": 0, "loop_input": 0, "test_cmds": 0, "tool_calls": 0})
    model_window = {}  # (model) -> {window: [first timestamp, last timestamp]}
    waits = {"cmd": [0, 0], "agent": [0, 0], "all": [0, 0], "short": 0}  # [calls, input tokens]
    compactions = collections.defaultdict(list)  # (model, window) -> input tokens before compaction
    quota = []  # (timestamp, slot, window_minutes, resets_at, used_percent, tokens, uncached, model)
    for path in paths:
        day = os.path.basename(path)[8:18]
        d = per_day[day]
        d["sessions"] += 1
        prev = None
        seen = {}
        pending_loop = False
        model = None
        window, last_input, kinds = None, 0, []
        fh = open_any(path)
        if fh is None:
            zst_skipped += 1
            continue
        with fh:
            for line in fh:
                if "token_count" not in line and "tool_call" not in line and "function_call" not in line and '"model"' not in line and '"compacted"' not in line:
                    continue
                try:
                    obj = json.loads(line)
                    pl = obj.get("payload") or {}
                except Exception:
                    continue
                t = pl.get("type")
                # the model can change within a session: every turn_context counts
                if pl.get("model") and (model is None or obj.get("type") == "turn_context"):
                    model = pl["model"]
                if obj.get("type") == "compacted" and window and last_input:
                    compactions[(model or "?", window)].append(last_input)
                    continue
                if t in ("custom_tool_call", "function_call"):
                    d["tool_calls"] += 1
                    kinds.append(wait_kind(pl))
                    key = (pl.get("name") or "", (pl.get("input") or pl.get("arguments") or "")[:160])
                    seen[key] = seen.get(key, 0) + 1
                    pending_loop = seen[key] >= 3
                    if TEST_PAT.search(key[0]) or TEST_PAT.search(key[1][:400]):
                        d["test_cmds"] += 1
                elif t == "token_count":
                    info = pl.get("info") or {}
                    tu = info.get("total_token_usage") or {}
                    cur = (tu.get("input_tokens", 0), tu.get("cached_input_tokens", 0), tu.get("output_tokens", 0))
                    if prev is not None and cur[0] >= prev[0]:
                        di, dc, do = cur[0] - prev[0], cur[1] - prev[1], cur[2] - prev[2]
                    else:
                        di, dc, do = cur
                    prev = cur
                    if di + do > 0:
                        names = {k for k, _ in kinds}
                        waits["all"][0] += 1; waits["all"][1] += di
                        if names and None not in names:
                            k = "cmd" if "cmd" in names else "agent"
                            waits[k][0] += 1; waits[k][1] += di
                            waits["short"] += any(ms is not None and ms < 10_000 for _, ms in kinds)
                        kinds = []
                    last_input = (info.get("last_token_usage") or {}).get("input_tokens") or last_input
                    d["calls"] += 1
                    d["input"] += di; d["cached"] += dc; d["output"] += do
                    if pending_loop:
                        d["loop_calls"] += 1
                        d["loop_input"] += di
                    ctx = info.get("model_context_window")
                    ts = obj.get("timestamp") or ""
                    window = ctx or window
                    if model and ctx:
                        span = model_window.setdefault(model, {}).setdefault(ctx, [ts or day, ts or day])
                        span[0], span[1] = min(span[0], ts or day), max(span[1], ts or day)
                    rl = pl.get("rate_limits")
                    if isinstance(rl, dict) and ts >= cutoff:
                        for slot in ("primary", "secondary"):
                            w = rl.get(slot)
                            if isinstance(w, dict) and isinstance(w.get("used_percent"), (int, float)):
                                quota.append((ts, slot, w.get("window_minutes"), w.get("resets_at"),
                                              float(w["used_percent"]), di + do, di - dc + do, model))
    return per_day, model_window, len(paths), zst_skipped, quota, waits, compactions


def quota_per_day(events):
    """Quota percent used per day and window type, against the local tokens.

    Within one window (slot, length, reset time) the rise of used_percent
    between two events belongs to the tokens of the later event; the first
    event of a window only sets the start value. Reset times that differ by
    less than RESET_TOLERANCE belong to the same window (the logs jitter by
    seconds). Also returns the start days of windows that began before the
    previous one of the same kind ran out.
    """
    canon = {}
    raw = collections.defaultdict(set)
    for _ts, slot, minutes, reset, *_ in events:
        if isinstance(reset, (int, float)):
            raw[(slot, minutes)].add(reset)
    starts = collections.defaultdict(list)  # (slot, minutes) -> canonical resets, ascending
    for sm, values in raw.items():
        for reset in sorted(values):
            if starts[sm] and reset - starts[sm][-1] < RESET_TOLERANCE:
                canon[(sm, reset)] = starts[sm][-1]
            else:
                starts[sm].append(reset)
                canon[(sm, reset)] = reset
    windows = collections.defaultdict(list)
    for ev in events:
        sm = (ev[1], ev[2])
        windows[(sm, canon.get((sm, ev[3]), ev[3]))].append(ev)
    per = collections.defaultdict(lambda: {"pct": 0.0, "tok": 0, "unc": 0, "models": collections.Counter()})
    for evs in windows.values():
        evs.sort(key=lambda e: e[0])
        prev = None
        for ts, _slot, minutes, _resets, used, tok, unc, model in evs:
            if prev is not None:
                d = per[(ts[:10], minutes)]
                d["tok"] += tok
                d["unc"] += unc
                d["models"][model or "?"] += tok
                d["pct"] += max(0.0, used - prev)
            prev = used if prev is None else max(prev, used)
    overlap = collections.defaultdict(list)  # minutes -> start days of overlapping windows
    for (_slot, minutes), ordered in starts.items():
        if not isinstance(minutes, int):
            continue
        for old, new in zip(ordered, ordered[1:]):
            start_new = new - minutes * 60
            if start_new < old - RESET_TOLERANCE:
                overlap[minutes].append(utc(start_new)[:10])
    return per, overlap


def window_name(minutes):
    return {300: "5 Std", 10080: "Woche"}.get(minutes, f"{minutes} min")


def utc(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def scan_followup_loops(days, home):
    """Aggregate model_needs_follow_up samples from ~/.codex/logs_2.sqlite.

    The signal lives only in this SQLite diagnostics DB (rows with target
    codex_core::session::turn), not in the rollout JSONL files. Read-only,
    aggregates only, no prompt content. Returns None if the DB is missing
    or unreadable.
    """
    db = os.path.join(home, "logs_2.sqlite")
    if not os.path.exists(db):
        return None
    try:
        # quote: blanks, '?' or '#' in the path must not break the URI
        con = sqlite3.connect("file:" + urllib.parse.quote(db.replace(os.sep, "/"), safe="/:")
                              + "?mode=ro", uri=True)
    except Exception:
        return None
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    per_day = collections.defaultdict(lambda: {"rows": 0, "true": 0, "turns": collections.Counter()})
    try:
        for ts, body in con.execute("SELECT ts, feedback_log_body FROM logs "
                                    "WHERE feedback_log_body LIKE '%model_needs_follow_up%'"):
            day = datetime.date.fromtimestamp(ts).isoformat()
            if day < cutoff:
                continue
            m = re.search(r"model_needs_follow_up\s*=\s*(true|false)", body or "")
            if not m:
                continue
            t = re.search(r"turn_id\s*=\s*\"?([0-9a-fA-F-]{8,})", body or "")
            d = per_day[day]
            d["rows"] += 1
            if m.group(1) == "true":
                d["true"] += 1
                if t:
                    d["turns"][t.group(1)] += 1
    except Exception:
        con.close()
        return None
    con.close()
    return per_day


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--codex-home", default=None, help="Codex-Datenordner (Standard: $CODEX_HOME, sonst ~/.codex)")
    args = ap.parse_args()

    home, source = resolve_codex_home(args.codex_home)
    print(f"Codex-Ordner: {tilde(home)} ({source})")
    default_home = os.path.abspath(os.path.expanduser("~/.codex"))
    if home != default_home and os.path.isdir(default_home):
        print("Hinweis: daneben existiert ~/.codex; dort messen mit --codex-home ~/.codex")
    if not os.path.isdir(home):
        print("Codex-Ordner nicht gefunden - Codex-Messung N/A (Codex nicht installiert, oder anderer Ordner per --codex-home)")
        return

    per_day, model_window, n_paths, zst_skipped, quota, waits, compactions = scan(args.days, home)
    if zst_skipped:
        print(f"HINT: {zst_skipped} komprimierte Archivdatei(en) uebersprungen, Modul 'zstandard' fehlt. Installation: 'pip install zstandard' (Windows, macOS, venv) oder 'sudo apt install python3-zstandard' (Debian/Ubuntu).")

    print("\n== 1) Tages-Trend (Knick in kTok/Call suchen) ==")
    print(f"{'Tag':12}{'Sess':>5}{'Calls':>7}{'Input Mio':>10}{'kTok/Call':>10}{'Cache%':>7}{'Loop%':>7}{'TestCmds':>9}")
    ktok_series = []
    cache_series = []
    for day in sorted(per_day):
        d = per_day[day]
        if d["calls"] < 5:
            continue
        ktok = d["input"] / d["calls"] / 1e3
        ktok_series.append((day, ktok))
        cache_series.append((day, 100 * d["cached"] / max(d["input"], 1)))
        loop_pct = 100 * d["loop_input"] / max(d["input"], 1)
        print(f"{day:12}{d['sessions']:>5}{d['calls']:>7}{d['input']/1e6:>10.1f}{ktok:>10.1f}"
              f"{100*d['cached']/max(d['input'],1):>6.1f}%{loop_pct:>6.1f}%{d['test_cmds']:>9}")
    if not n_paths:
        print("   keine Sitzungslogs im Zeitraum gefunden - N/A")
    elif not ktok_series:
        print("   kein Tag mit mindestens 5 Aufrufen - kein Trend ableitbar")
    # step detection: last 3 days vs median of the days before
    if len(ktok_series) >= 6:
        before = sorted(v for _, v in ktok_series[:-3])
        median_before = before[len(before) // 2]
        recent = sum(v for _, v in ktok_series[-3:]) / 3
        if median_before > 0 and recent > 1.2 * median_before:
            print(f"!! KNICK: letzte 3 Tage {recent:.0f}k/Call vs. Median davor {median_before:.0f}k/Call "
                  f"(+{100*(recent/median_before-1):.0f} %)")
    # cache step: collapse of the cached share is a known provider-side bug class
    if len(cache_series) >= 6:
        before_c = sorted(v for _, v in cache_series[:-3])
        median_cache_before = before_c[len(before_c) // 2]
        recent_cache = sum(v for _, v in cache_series[-3:]) / 3
        if median_cache_before > 0 and recent_cache < 0.8 * median_cache_before:
            print(f"!! CACHE-KNICK: letzte 3 Tage {recent_cache:.0f} % Cache-Anteil vs. Median davor "
                  f"{median_cache_before:.0f} % — Cache-Kollaps pruefen (Bug-Klasse, siehe audit.yaml known_provider_incidents)")

    print("\n== 2) Kontextfenster je Modell (Provider-Knick: Fenster waechst ohne Config-Aenderung) ==")
    if not model_window:
        print("   keine Fensterangaben in den Logs")
    for model, wins in sorted(model_window.items()):
        if len(wins) > 1:
            order = sorted(wins.items(), key=lambda x: x[1][0])
            hist = ", ".join(f"{w} seit {span[0][:10]}" for w, span in order)
            grown = [(a, b) for a, b in zip(order, order[1:]) if b[0] > a[0]]
            if any(a[1][1] < b[1][0] for a, b in grown):
                print(f"!! {model}: {hist}")
            elif grown:
                print(f"HINWEIS {model}: {hist} - beide Fenster nebeneinander in Gebrauch, kein Provider-Knick")
            else:
                print(f"   {model}: {hist}")
        else:
            w = next(iter(wins))
            print(f"   {model}: {w}")

    cfg = os.path.join(home, "config.toml")
    print(f"\n== 3) Fehlende Guardrail-Schluessel in {tilde(cfg)} ==")
    if not os.path.exists(cfg):
        print("   config.toml nicht vorhanden - kein Schluessel gesetzt, es gelten die Standardwerte der installierten Version")
    text = open(cfg, encoding="utf-8", errors="replace").read() if os.path.exists(cfg) else ""
    for key in GUARDRAIL_KEYS:
        print(f"   {'OK  ' if guardrail_set(text, key) else 'FEHLT'} {key}")
    limit = toml_value(text, "model_auto_compact_token_limit")
    if limit and limit.isdigit():
        limit = int(limit)
        for w in sorted({w for wins in model_window.values() for w in wins}):
            m = ", ".join(sorted(name for name, wins in model_window.items() if w in wins))
            if limit >= w:
                print(f"!! GRENZE WIRKUNGSLOS: model_auto_compact_token_limit = {limit} liegt nicht unter dem Fenster {w} von {m}; dort kuerzt Codex erst nach eigenem Standard")
            elif limit > 0.8 * w:
                p = 100 * limit / w
                print(f"!! GRENZE SPAET: model_auto_compact_token_limit = {limit} sind {p:.0f} % des Fensters {w} von {m} (Richtwert unter 80 %)")
    tier = toml_value(text, "service_tier")
    if tier in ("priority", "fast", "ultrafast"):
        print(f"HINWEIS SCHNELLMODUS: service_tier = {tier} - verbraucht laut Preisseite des Anbieters je nach Modell und Tarif mehr Kontingent; bewusste Wahl?")

    print("\n== 4) Codex-CLI-Upgrades (Verhaltensknick mit Update korrelieren) ==")
    rel = os.path.join(home, "packages", "standalone", "releases")
    if os.path.isdir(rel) and os.listdir(rel):
        for name in sorted(os.listdir(rel), key=lambda n: os.path.getmtime(os.path.join(rel, n)))[-6:]:
            mt = datetime.date.fromtimestamp(os.path.getmtime(os.path.join(rel, name)))
            print(f"   {mt}  {name.split('-')[0]}")
    else:
        exe = shutil.which("codex")
        if exe:
            real = os.path.realpath(exe)
            try:
                mt = datetime.date.fromtimestamp(os.path.getmtime(real))
            except OSError:
                mt = "?"
            print(f"   kein Standalone-Releases-Ordner (Installation ueber Paketmanager): codex = {tilde(real)}, Datei-Datum {mt}")
            print("   Upgrade-Zeitleiste N/A - Version mit 'codex --version' und der Historie des Paketmanagers abgleichen")
        else:
            print("   kein Standalone-Releases-Ordner und kein 'codex' im PATH - Upgrade-Zeitleiste N/A")

    print("\n== 5) needs_follow_up-Schleifen (logs_2.sqlite; >=5 true Samples in einem Turn = Drain-Verdacht, openai/codex#30086) ==")
    loops = scan_followup_loops(args.days, home)
    if loops is None:
        print("   logs_2.sqlite nicht gefunden oder nicht lesbar - Check uebersprungen")
    elif not loops:
        print("   keine needs_follow_up-Zeilen im Zeitraum")
    else:
        recent_cut = (datetime.date.today() - datetime.timedelta(days=2)).isoformat()
        flagged = 0
        for day in sorted(loops):
            d = loops[day]
            sus = sum(1 for v in d["turns"].values() if v >= 5)
            if day >= recent_cut:
                flagged += sus
            print(f"   {day}: {d['rows']} Samples, {d['true']} true, Turns>=5 true: {sus}, "
                  f"max/Turn {max(d['turns'].values(), default=0)}")
        if flagged:
            print(f"!! FOLLOW-UP-SCHLEIFE: {flagged} Turns mit >=5 true Samples in den letzten 3 Tagen "
                  f"- Quota-Drain-Verdacht (openai/codex#30086)")

    print("\n== 6) Kontingent je Mio Tokens (rate_limits in den Logs; Tag in UTC; %/Mio = Kontingent-Prozent je Million lokaler Tokens) ==")
    if not quota:
        print("   keine Kontingentangaben (rate_limits) in den Logs - N/A")
    else:
        per_q, overlap = quota_per_day(quota)
        print(f"{'Tag':12}{'Fenster':>8}{'Kont.+%':>9}{'Mio Tok':>9}{'Mio ungec.':>11}{'%/Mio':>7}{'%/Mio ungec.':>13}  Modell")
        series = collections.defaultdict(list)
        for (day, minutes) in sorted(per_q, key=lambda k: (k[1] or 0, k[0])):
            d = per_q[(day, minutes)]
            if d["tok"] < 1e5 and d["pct"] <= 0:
                continue
            valid = d["tok"] >= 1e6 and d["pct"] >= 2
            per_mio = d["pct"] / (d["tok"] / 1e6) if valid else None
            per_unc = d["pct"] / (d["unc"] / 1e6) if valid and d["unc"] > 0 else None
            if per_mio is not None:
                series[minutes].append((day, per_mio))
            model = d["models"].most_common(1)[0][0] if d["models"] else "?"
            print(f"{day:12}{window_name(minutes):>8}{d['pct']:>8.1f}%{d['tok'] / 1e6:>9.1f}{d['unc'] / 1e6:>11.2f}"
                  f"{per_mio if per_mio is not None else float('nan'):>7.2f}"
                  f"{per_unc if per_unc is not None else float('nan'):>13.2f}  {model}")
        for minutes, values in sorted(series.items(), key=lambda x: x[0] or 0):
            if len(values) >= 6:
                before = sorted(v for _, v in values[:-3])
                median_before = before[len(before) // 2]
                recent = sum(v for _, v in values[-3:]) / 3
                if median_before > 0 and recent > 1.5 * median_before:
                    print(f"!! KONTINGENT-KNICK ({window_name(minutes)}): letzte 3 Tage {recent:.2f} %/Mio vs. Median davor "
                          f"{median_before:.2f} %/Mio ({recent / median_before:.1f}-fach) - gleiche Tokens kosten mehr Kontingent")
        for minutes, days in sorted(overlap.items()):
            print(f"HINWEIS FENSTER-UEBERLAPPUNG ({window_name(minutes)}): {len(days)} Mal begann ein Fenster, bevor das vorige "
                  f"ablief (zuletzt {', '.join(sorted(set(days))[-3:])}) - mehrere Konten oder Ruecksetzung durch den Anbieter; "
                  f"Kont.+% zaehlt dann beide Fenster")
        print("   nan = Tag mit unter 1 Mio Tokens oder unter 2 Prozentpunkten, zu wenig fuer einen Wert")

    print("\n== 7) Warteabfragen und Kuerzungen (Aufrufe, die nur nachfragen, ob etwas fertig ist, senden den ganzen Verlauf mit) ==")
    n_all, tok_all = waits["all"]
    if not n_all or not tok_all:
        print("   keine Aufrufe im Zeitraum - N/A")
    else:
        for kind, name in (("cmd", "auf eigene Befehle"), ("agent", "auf Unteragenten")):
            n, tok = waits[kind]
            mio, p = tok / 1e6, 100 * tok / tok_all
            print(f"   nur warten {name}: {n} Aufrufe, {mio:.1f} Mio Tokens = {p:.1f} %")
        n = waits["short"]
        print(f"   davon mit Wartezeit unter 10 Sekunden (yield_time_ms): {n}")
        p = 100 * (waits["cmd"][1] + waits["agent"][1]) / tok_all
        if p >= 10:
            print(f"!! WARTE-ABFRAGEN: {p:.0f} % der Tokens entfallen auf reines Warten - siehe audit.yaml known_countermeasures.wait_polling")
        for (m, w), levels in sorted(compactions.items()):
            n, level = len(levels), statistics.median(levels)
            lvl, p = level / 1e3, 100 * level / w
            print(f"   Kuerzung {m}, Fenster {w}: {n} Mal, im Median bei {lvl:.0f} kTok = {p:.0f} % des Fensters" + ("  !! SPAETE KUERZUNG" if p > 80 else ""))
        if not compactions:
            print("   keine Kuerzung im Zeitraum")

    print("\nLesehilfe: KNICK in (1) + Fensterwechsel in (2) = Providerseite. "
          "KNICK ohne Fensterwechsel = eigene Config/Arbeitsweise pruefen. "
          "CACHE-KNICK = Cache-Kollaps (Bug-Klasse). "
          "Loop% > 5 = Retry-/Poll-Schleifen pruefen. "
          "FOLLOW-UP-SCHLEIFE = nur ein Verdacht (#30086): auch normale Arbeit mit vielen Werkzeugaufrufen in einem Turn erzeugt das Signal. "
          "GRENZE WIRKUNGSLOS/SPAET, SPAETE KUERZUNG = der Verlauf wird erst kurz vor dem vollen Fenster gekuerzt. "
          "WARTE-ABFRAGEN = mindestens 10 % der Tokens nur fuers Nachfragen. "
          "SCHNELLMODUS ist nur ein Hinweis auf die Einstellung. "
          "KONTINGENT-KNICK = gleiche Tokenmenge kostet mehr Kontingent: Modellgewichtung, Kontingent mit der Chat-App geteilt "
          "oder Abrechnungsaenderung, lokal nicht zu unterscheiden (audit.yaml: accounting_change_suspected_unconfirmed, "
          "shared_quota_pool_across_products). FENSTER-UEBERLAPPUNG = zwei Kontingentfenster gleichzeitig aktiv (mehrere Konten oder vorzeitiger "
          "Neustart, vgl. shared_pool_and_model_launch_drain), fuer sich kein Befund.")


if __name__ == "__main__":
    main()
