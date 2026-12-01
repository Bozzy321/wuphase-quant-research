# Builds the FRONTIER-001 harness from CE-003 files by exact string replacements (each old string occurs exactly once):
# main_fr.py from CE-003 main_c3.py (ck 183590917), wpra_fr.py from RA-001 wpra.py (ck 46671746), wpc3_fr.py from
# CE-003 wpc3.py (ck 39175186). wplib.py and wpce.py are used unchanged (wpce keeps TV 0.10 and IDM cap 2.5, so the
# CE-002 eligibility set is identical at every vol target and in every counterfactual). wpfr.py is new.
# In QC the derived files are uploaded as main.py, wpra.py, wpc3.py.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
X = os.path.abspath(os.path.join(D, "..", ".."))


def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h


MAIN = [
    ("# WuPhase CE-003 harness (2026-11-30):",
     "# WuPhase FRONTIER-001 harness (2026-12-01): CE-003 main (ck 183590917) plus cfg risk controls, margin safeguard and wpfr hooks.\n# WuPhase CE-003 harness (2026-11-30):"),
    ("CLIP, TARGET_VOL, IDM_CAP, MAX_NOTIONAL, BUFFER = 2.0, 0.10, 2.5, 2.0, 0.10\n",
     "from wpcfg import FR_CLIP as CLIP, FR_TV as TARGET_VOL, FR_IDMCAP as IDM_CAP, FR_NOTIONAL as MAX_NOTIONAL, FR_BUFFER as BUFFER\n"),
    ("import wpc3 as _c3\n", "import wpc3 as _c3\nimport wpfr as _fr\n"),
    ("        keys = [k for k in keys if FP[k] is not None]\n",
     "        FP = _fr.mask(self, FP)\n        keys = [k for k in keys if FP[k] is not None]\n"),
    ("        _c3.day(self, keys, tgt, tgt_sym, tpv, FP, a if keys else {}, C if keys else None)\n",
     "        _c3.day(self, keys, tgt, tgt_sym, tpv, FP, a if keys else {}, C if keys else None)\n"
     "        _fr.day(self, keys, tgt, tgt_sym, tpv, FP, a if keys else {}, C if keys else None, idm if keys else 0.0)\n"),
    ("and abs(cur) <= SF_RISKX * abs(want)):", "and abs(cur) <= SF_RISKX * abs(want) and tk not in self.rcap):"),
    ("    def _episode(self, tk, q):\n",
     "    def on_margin_call(self, requests):\n        self.cnt[\"FR_margin_call\"] += 1\n        return requests\n\n    def _episode(self, tk, q):\n"),
    ("        _c3.report(self)\n", "        _c3.report(self)\n        _fr.report(self)\n"),
]
WPRA = [
    ("TV, CAPR, ERC_IT, ERC_TOL, BUF = 0.10, 0.15, 100, 1e-6, 0.10\n",
     "from wpcfg import FR_TV as TV, FR_IDMCAP\nCAPR, ERC_IT, ERC_TOL, BUF = 0.15, 100, 1e-6, 0.10\n"),
    ("idm = min(2.5, 1.0 / pv) if pv > 0 else 1.0", "idm = min(FR_IDMCAP, 1.0 / pv) if pv > 0 else 1.0"),
]
WPC3 = [("TV, IDM_CAP = 0.10, 2.5\n", "from wpcfg import FR_TV as TV, FR_IDMCAP as IDM_CAP\n")]


def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src


if __name__ == "__main__":
    out = {}
    for nm, path, reps, dst in (("main", "CE-003-structural-cta/src/main_c3.py", MAIN, "main_fr.py"),
                                ("wpra", "RA-001-risk-architecture/src/wpra.py", WPRA, "wpra_fr.py"),
                                ("wpc3", "CE-003-structural-cta/src/wpc3.py", WPC3, "wpc3_fr.py")):
        s0 = open(os.path.join(X, path), encoding="utf-8").read()
        s1 = apply(s0, reps)
        assert len(s1) < 64000, (nm, len(s1))
        open(os.path.join(D, dst), "w", encoding="utf-8").write(s1)
        out[nm] = dict(src=path, src_ck=ck(s0), out=dst, out_ck=ck(s1), out_len=len(s1), reps=reps)
        print(nm, ck(s0), "->", ck(s1), len(s1))
    w = open(os.path.join(D, "wpfr.py"), encoding="utf-8").read()
    out["wpfr"] = dict(ck=ck(w), len=len(w))
    print("wpfr", ck(w), len(w))
    json.dump(out, open(os.path.join(D, "fr_spec.json"), "w"), indent=1)
