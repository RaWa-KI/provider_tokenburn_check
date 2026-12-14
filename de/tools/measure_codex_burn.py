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

No network, no writes, no secrets. Python 3.10+, needs `pip install zstandard`
(Debian/Ubuntu: `sudo apt install python3-zstandard`) for the compressed
archive (works without, but then older days are missing).

Runs on Windows, Linux and macOS.
Codex-Ordner: --codex-home, sonst $CODEX_HOME (wie Codex selbst), sonst ~/.codex.

Usage:  python3 tools/measure_codex_burn.py [--days 30] [--codex-home DIR]
        (Windows: python instead of python3)
"""
import argparse, collections, datetime, glob, io, json, os, re, shutil, sqlite3, sys, urllib.parse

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


def scan(days, home):
    cutoff = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    paths = [p for p in (glob.glob(os.path.join(home, "sessions", "20*", "*", "*", "*.jsonl"))
                         + glob.glob(os.path.join(home, "archived_sessions", "*.jsonl*")))
             if os.path.basename(p)[8:18] >= cutoff]
    zst_skipped = 0
    per_day = collections.defaultdict(lambda: {
        "sessions": 0, "calls": 0, "input": 0, "cached": 0, "output": 0,
        "loop_calls": 0, "loop_input": 0, "test_cmds": 0, "tool_calls": 0})
    model_window = {}  # (model) -> {window: first_day}
    for path in paths:
        day = os.path.basename(path)[8:18]
        d = per_day[day]
        d["sessions"] += 1
        prev = None
        seen = {}
        pending_loop = False
        model = None
        fh = open_any(path)
        if fh is None:
            zst_skipped += 1
            continue
        with fh:
            for line in fh:
                if "token_count" not in line and "tool_call" not in line and "function_call" not in line and '"model"' not in line:
                    continue
                try:
                    pl = json.loads(line).get("payload") or {}
                except Exception:
                    continue
                t = pl.get("type")
                if model is None and pl.get("model"):
                    model = pl["model"]
                if t in ("custom_tool_call", "function_call"):
                    d["tool_calls"] += 1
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
                    d["calls"] += 1
                    d["input"] += di; d["cached"] += dc; d["output"] += do
                    if pending_loop:
                        d["loop_calls"] += 1
                        d["loop_input"] += di
                    ctx = info.get("model_context_window")
                    if model and ctx:
                        wins = model_window.setdefault(model, {})
                        wins.setdefault(ctx, day)
    return per_day, model_window, len(paths), zst_skipped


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

    per_day, model_window, n_paths, zst_skipped = scan(args.days, home)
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
            hist = ", ".join(f"{w} seit {d}" for w, d in sorted(wins.items(), key=lambda x: x[1]))
            print(f"!! {model}: {hist}")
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

    print("\nLesehilfe: KNICK in (1) + Fensterwechsel in (2) = Providerseite. "
          "KNICK ohne Fensterwechsel = eigene Config/Arbeitsweise pruefen. "
          "CACHE-KNICK = Cache-Kollaps (Bug-Klasse). "
          "Loop% > 5 = Retry-/Poll-Schleifen pruefen. "
          "FOLLOW-UP-SCHLEIFE = Quota-Drain-Verdacht (#30086).")


if __name__ == "__main__":
    main()
