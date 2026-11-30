# Builds the RA-001 / CE research harness (main_ra.py, wplib_ra.py) from SF1 (main_sf.py ck 179420756) and the
# evaluation wplib (wplib_ev.py ck 173536243) by exact string replacements (each old string occurs exactly once).
# Additions: CAPITAL switch (RA_CAPITAL in wpcfg, default 10,000,000), RA_ARM sizing hook (wpra.py), post-decision
# holdings hook, R3 forced resize, invalid order count, RA report. RA_ARM "R0" leaves trading unchanged.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(D, "..", "..", ".."))

def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h

CAPSW = "CAPITAL = 10_000_000\n", ("CAPITAL = 10_000_000\ntry:\n    from wpcfg import RA_CAPITAL as CAPITAL   # RA/CE capital switch\n"
                                   "except Exception:\n    pass\n")
MAIN = [
    ("# WuPhase H-SLOWFREQ-001 research harness SF1 (2026-11-30).",
     "# WuPhase RA research harness (2026-11-30): SF1 (main ck 179420756) plus CAPITAL switch and RA-001 sizing arms (wpra.py).\n"
     "# WuPhase H-SLOWFREQ-001 research harness SF1 (2026-11-30)."),
    CAPSW,
    ("import wplib as _lib\n", "import wplib as _lib\nimport wpra as _ra\n"),
    ("        _lib.rz_guard(self, tgt)\n",
     "        _ra.ra_size(self, keys, tgt, tgt_sym, tpv, FP, a if keys else {}, C if keys else None)\n        _lib.rz_guard(self, tgt)\n"),
    ("            if go:\n", "            if go or (tk in self.rcap and tk not in self.force):\n"),
    ("    def _episode(self, tk, q):\n", "    def _episode(self, tk, q):\n        self.hq[tk] = q\n"),
    ("        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:\n",
     "        if oe.status == OrderStatus.INVALID:\n            self.cnt[\"RA_invalid\"] += 1\n"
     "        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:\n"),
    ("    def on_end_of_algorithm(self):\n", "    def on_end_of_algorithm(self):\n        _ra.ra_report(self)\n"),
]
LIB = [("# WuPhase CTA-LIFE L2 report library", "# RA copy (CAPITAL switch) of wplib ck 173536243. WuPhase CTA-LIFE L2 report library"), CAPSW]

def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src

if __name__ == "__main__":
    m0 = open(os.path.join(R, "experiments/H-SLOWFREQ-001/src/main_sf.py"), encoding="utf-8").read()
    l0 = open(os.path.join(R, "validation/A2D-v1-EVAL/src/wplib_ev.py"), encoding="utf-8").read()
    m1, l1 = apply(m0, MAIN), apply(l0, LIB)
    open(os.path.join(D, "main_ra.py"), "w", encoding="utf-8").write(m1)
    open(os.path.join(D, "wplib_ra.py"), "w", encoding="utf-8").write(l1)
    ra = open(os.path.join(D, "wpra.py"), encoding="utf-8").read()
    spec = dict(main=dict(src_ck=ck(m0), out_ck=ck(m1), out_len=len(m1), reps=MAIN),
                wplib=dict(src_ck=ck(l0), out_ck=ck(l1), out_len=len(l1), reps=LIB), wpra=dict(ck=ck(ra), len=len(ra)))
    json.dump(spec, open(os.path.join(D, "ra_spec.json"), "w"), indent=1)
    print("main", ck(m0), "->", ck(m1), len(m1), "| wplib", ck(l0), "->", ck(l1), len(l1), "| wpra", ck(ra), len(ra))
