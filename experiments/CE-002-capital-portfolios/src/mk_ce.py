# Builds the CE-002 harness main_ce.py from the RA harness main_ra.py (ck 181763020) by exact string replacements.
# wplib_ra.py and wpra.py are used unchanged; wpce.py is new. CE hooks: traded-contract volume per bar, micro forecast
# and risk mapping plus monthly eligibility at the start of the target step, key filter, correlation by parent market,
# rounding error after sizing, CE report.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(D, "..", "..", ".."))

def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h

MAIN = [
    ("# WuPhase RA research harness (2026-11-30):",
     "# WuPhase CE-002 harness (2026-11-30): RA harness (main ck 181763020) plus CE hooks (wpce.py).\n# WuPhase RA research harness (2026-11-30):"),
    ("import wpra as _ra\n", "import wpra as _ra\nimport wpce as _ce\n"),
    ("    def _dcheck(self, tk, f, data, c):\n", "    def _dcheck(self, tk, f, data, c):\n        _ce.vol(self, tk, data)\n"),
    ("        # 2. targets\n", "        # 2. targets\n        _ce.pre(self, tgt_sym, tpv)\n"),
    ("        tgt = {tk: 0.0 for tk in self.F}\n", "        keys = _ce.filt(self, keys)\n        tgt = {tk: 0.0 for tk in self.F}\n"),
    ("Z = np.array([[r.get(k, 0.0) for k in keys] for r in rows])", "Z = np.array([[r.get(_ce.par(k), 0.0) for k in keys] for r in rows])"),
    ("        _lib.rz_guard(self, tgt)\n", "        _ce.post(self, keys, tgt)\n        _lib.rz_guard(self, tgt)\n"),
    ("        _ra.ra_report(self)\n", "        _ra.ra_report(self)\n        _ce.ce_report(self)\n"),
]

def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src

if __name__ == "__main__":
    m0 = open(os.path.join(R, "experiments/RA-001-risk-architecture/src/main_ra.py"), encoding="utf-8").read()
    m1 = apply(m0, MAIN)
    open(os.path.join(D, "main_ce.py"), "w", encoding="utf-8").write(m1)
    ce = open(os.path.join(D, "wpce.py"), encoding="utf-8").read()
    json.dump(dict(main=dict(src_ck=ck(m0), out_ck=ck(m1), out_len=len(m1), reps=MAIN), wpce=dict(ck=ck(ce), len=len(ce))),
              open(os.path.join(D, "ce_spec.json"), "w"), indent=1)
    print("main", ck(m0), "->", ck(m1), len(m1), "| wpce", ck(ce), len(ce))
