# Builds the CE-003 harness main_c3.py from the CE-002 harness main_ce.py (ck 183454734) by exact string replacements
# (each old string occurs exactly once). wplib.py, wpra.py and wpce.py are used unchanged; wpc3.py is new and
# reporting only. Hooks: _c3.day after the day's targets (R0/R1 counterfactual, costs, class and side P&L) and
# _c3.report at the end. No trading effect.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(D, "..", "..", ".."))

def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h

MAIN = [
    ("# WuPhase CE-002 harness (2026-11-30):",
     "# WuPhase CE-003 harness (2026-11-30): CE-002 harness (main ck 183454734) plus reporting hooks (wpc3.py).\n# WuPhase CE-002 harness (2026-11-30):"),
    ("import wpce as _ce\n", "import wpce as _ce\nimport wpc3 as _c3\n"),
    ("        _ce.post(self, keys, tgt)\n",
     "        _ce.post(self, keys, tgt)\n        _c3.day(self, keys, tgt, tgt_sym, tpv, FP, a if keys else {}, C if keys else None)\n"),
    ("        _ce.ce_report(self)\n", "        _ce.ce_report(self)\n        _c3.report(self)\n"),
]

def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src

if __name__ == "__main__":
    m0 = open(os.path.join(R, "experiments/CE-002-capital-portfolios/src/main_ce.py"), encoding="utf-8").read()
    m1 = apply(m0, MAIN)
    open(os.path.join(D, "main_c3.py"), "w", encoding="utf-8").write(m1)
    c3 = open(os.path.join(D, "wpc3.py"), encoding="utf-8").read()
    json.dump(dict(main=dict(src_ck=ck(m0), out_ck=ck(m1), out_len=len(m1), reps=MAIN), wpc3=dict(ck=ck(c3), len=len(c3))),
              open(os.path.join(D, "c3_spec.json"), "w"), indent=1)
    print("main", ck(m0), "->", ck(m1), len(m1), "| wpc3", ck(c3), len(c3))
