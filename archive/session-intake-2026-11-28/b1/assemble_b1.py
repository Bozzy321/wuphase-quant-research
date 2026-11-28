import ast, sys
sys.path.insert(0, "/home/claude/work/b0e")
W = "/home/claude/work"
B1 = f"{W}/b1"


def take(path, names):
    src = open(path).read().replace("@@SIM_TRADES@@", '""')
    lines = src.split("\n")
    tree = ast.parse(src)
    out = {}
    for node in tree.body:
        nm = None
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            nm = node.name
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            nm = node.targets[0].id
        if nm in names:
            start = node.lineno - 1
            if hasattr(node, "decorator_list") and node.decorator_list:
                start = node.decorator_list[0].lineno - 1
            out[nm] = "\n".join(lines[start:node.end_lineno])
    miss = [n for n in names if n not in out]
    assert not miss, (path, miss)
    return "\n\n\n".join(out[n] for n in names)


def build():
    r = lambda f: open(f"{B1}/{f}").read()
    p1 = take(f"{W}/b0c/p1_head.py", ["banner", "result", "gv", "dnum", "ddays", "norm_daily_index", "timed", "fmt_d",
                                       "PRE_DATA_HOLIDAYS", "calendar", "warmup_offset", "_UNIV", "univ", "_SNAP",
                                       "snapshot", "_a", "cyp_extract", "cyp_select", "parse_bars", "load_bars",
                                       "indicators", "load_delistings"])
    p6 = take(f"{W}/b0c/p6_control.py", ["CONTROL_POLL_SECONDS", "S0_RAW", "S0_NORM", "_qc_api", "_norm_hash", "_params",
                                         "compile_clone", "_ny", "_netdict"])
    p5 = take(f"{W}/b0c/p5_main.py", ["_cyp_code_match", "AS_RUN_ID", "_is_original"])
    p4 = take(f"{W}/b0c/p4_replay.py", ["seq_inputs", "replay_one"])
    rr = take(f"{W}/wuphase_b0e_reread.py", ["_g", "_num", "read_trades", "read_orders", "positions_from_fills",
                                            "read_equity", "read_run", "period_stats", "fmt"])
    wp = r("wuphase_pilot.py")
    assert "'''" not in wp and "\\" not in wp, "pilot module must not contain triple quotes or backslashes"
    q6 = r("q6_lean.py").replace('WP_PILOT_PY = "@@WP_PILOT@@"', "WP_PILOT_PY = '''" + wp + "'''")
    parts = [r("q0_imports.py"), r("q1_head.py"),
             "\n\n# %% [3] HELPERS, CALENDAR, SNAPSHOTS, BARS (from b0-C, unchanged)\n" + p1,
             "\n\n# %% [4] QC API HELPERS (from b0-C and the b0-E re-read, unchanged)\n" + p6 + "\n\n\n" + p5,
             "\n\n# %% [4b] b0-C PART R POSITION REPLAY (validated exit logic; used only to check the vectorised engine)\n" + p4,
             r("q2_universe.py"), r("q3_states.py"), r("q4_models.py"), r("q5_paths.py"), q6,
             "\n\n# %% [15b] BACKTEST READING (from the b0-E re-read cell, unchanged)\n" + rr, r("q7_main.py")]
    out = "\n\n".join(parts)
    ast.parse(out)
    path = f"{W}/wuphase_build1_pilot.py"
    open(path, "w").write(out)
    print(path, len(out), "chars;", out.count("\n"), "lines; longest line", max(len(l) for l in out.split("\n")))


build()
