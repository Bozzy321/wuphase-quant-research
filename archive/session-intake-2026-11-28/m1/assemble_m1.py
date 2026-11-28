import ast
W = "/home/claude/work"
M = f"{W}/m1"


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
            out[nm] = "\n".join(lines[node.lineno - 1:node.end_lineno])
    miss = [n for n in names if n not in out]
    assert not miss, (path, miss)
    return "\n\n\n".join(out[n] for n in names)


def build():
    r = lambda f: open(f"{M}/{f}").read()
    p1 = take(f"{W}/b0c/p1_head.py", ["banner", "result", "gv", "dnum", "ddays", "norm_daily_index", "timed",
                                       "PRE_DATA_HOLIDAYS", "calendar", "warmup_offset", "_UNIV", "univ", "_SNAP", "snapshot",
                                       "_a", "cyp_extract", "cyp_select", "parse_bars", "load_bars", "indicators",
                                       "load_delistings"])
    q2 = take(f"{W}/b1/q2_universe.py", ["KEYREC", "SYMOF", "u_obs_flag", "key_record", "chain", "all_bars"])
    q7 = take(f"{W}/b1/q7_main.py", ["_dlm_pass", "dlm_run"])
    parts = [r("m0_head.py"),
             "\n\n# %% [3] HELPERS, CALENDAR, SNAPSHOTS, BARS, DELISTINGS (from b0-C, unchanged)\n" + p1,
             "\n\n# %% [4] SNAPSHOT RECORDS AND CYP'S REFRESH CHAIN (from Build 1 / OBS-001, unchanged)\n" + q2,
             r("m1_universe.py"), r("m2_states.py"),
             "\n\n# %% [7b] MARKET STATE FILTER (OBS-001 _dlm_pass, unchanged)\n" + q7,
             r("m3_record.py"), r("m4_analysis.py"), r("m5_main.py")]
    out = "\n\n".join(parts)
    ast.parse(out)
    path = f"{W}/wuphase_m001.py"
    open(path, "w").write(out)
    print(path, len(out), "chars;", out.count("\n"), "lines; longest line", max(len(l) for l in out.split("\n")))


build()
