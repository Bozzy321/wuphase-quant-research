# Builds the CE shadow harness (v3.1-CE) for the three CE-003 arms (CE-M1-R0, CE-M1-R1, CE-M3-R1) from the frozen shadow
# harness v3.1 (main_sh31.py ck 179019055, wplib_sh21.py ck 188404346) by exact string replacements (each old string
# occurs exactly once): the RA-001 capital switch and sizing hook (experiments/RA-001-risk-architecture/src/mk_ra.py)
# and the CE-002 eligibility hooks (experiments/CE-002-capital-portfolios/src/mk_ce.py), without their end of run
# performance reports (the shadow record reads only the SH lines). wpra.py and wpce.py are the research modules
# unchanged. The v3.1 files and projects are not modified; this writes new files only.
import importlib.util, json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(D, "..", "..", ".."))

def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h

def _load(p, n):
    s = importlib.util.spec_from_file_location(n, os.path.join(R, p))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m

RA = _load("experiments/RA-001-risk-architecture/src/mk_ra.py", "mk_ra")
CE = _load("experiments/CE-002-capital-portfolios/src/mk_ce.py", "mk_ce")
HDR = ("# WuPhase shadow harness v3.1 (2026-11-30):",
       "# WuPhase shadow harness v3.1-CE (2026-11-30): v3.1 (main ck 179019055) plus the RA-001 capital switch and sizing hook\n"
       "# (wpra.py) and the CE-002 eligibility hooks (wpce.py), for the CE-003 shadow arms. Reporting unchanged (SH lines).\n"
       "# WuPhase shadow harness v3.1 (2026-11-30):")
MAIN = [HDR] + [r for r in RA.MAIN[1:] if "ra_report" not in r[1]] + [r for r in CE.MAIN[2:] if "ce_report" not in r[1]]
MAIN.insert(3, ("import wplib as _lib\nimport wpra as _ra\n", "import wplib as _lib\nimport wpra as _ra\nimport wpce as _ce\n"))
LIB = [("# shadow wplib v2.1 (2026-11-30):", "# shadow wplib v2.1-CE: v2.1 (ck 188404346) plus the RA capital switch. shadow wplib v2.1 (2026-11-30):"),
       RA.CAPSW,
       # v3.1-CE record size: QC keeps at most 50 custom runtime statistics, and 30 markets (micros included) need 63
       # SH keys, so the per market SH and SH o lines are written only for markets that are in the frozen eligible
       # set, held, targeted or ordered at the decision; the others (flat, ineligible, no order) are listed by name in
       # one "SH idle" line. Reporting only.
       ('        st("SH eq6", E5)\n',
        '        st("SH eq6", E5)\n        _rec = _shm(self, tgt)\n'
        '        st("SH idle", "not recorded (not eligible, flat, no target, no order): " + " ".join(k for k in self.F if k not in _rec))\n'),
       ("        for tk in self.F:\n            lc = LC.get(tk)\n", "        for tk in _rec:\n            lc = LC.get(tk)\n"),
       ("        for tk in self.F:\n            L = O.get(tk, [])\n", "        for tk in _rec:\n            L = O.get(tk, [])\n"),
       ("def sho(self, tk, q, sym, k):",
        "def _shm(self, tgt):   # v3.1-CE: markets with a record line (eligible, held, targeted or ordered)\n"
        "    A = getattr(self, \"ce\", {}).get(\"active\") or set()\n"
        "    O = getattr(self, \"sho\", {})\n"
        "    out = []\n"
        "    for tk in self.F:\n"
        "        hs = self.held.get(tk)\n"
        "        q = float(self.portfolio[hs].quantity) if hs is not None else 0.0\n"
        "        if tk in A or q != 0 or O.get(tk) or abs(tgt.get(tk, 0) or 0) > 0:\n"
        "            out.append(tk)\n"
        "    return out\n\n\n"
        "def sho(self, tk, q, sym, k):")]

def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src

if __name__ == "__main__":
    m0 = open(os.path.join(D, "main_sh31.py"), encoding="utf-8").read()
    l0 = open(os.path.join(D, "wplib_sh21.py"), encoding="utf-8").read()
    m1, l1 = apply(m0, MAIN), apply(l0, LIB)
    open(os.path.join(D, "main_shce.py"), "w", encoding="utf-8").write(m1)
    open(os.path.join(D, "wplib_shce.py"), "w", encoding="utf-8").write(l1)
    json.dump(dict(main=dict(src_ck=ck(m0), out_ck=ck(m1), out_len=len(m1), reps=MAIN),
                   wplib=dict(src_ck=ck(l0), out_ck=ck(l1), out_len=len(l1), reps=LIB)),
              open(os.path.join(D, "shce_spec.json"), "w"), indent=1)
    print("main", ck(m0), "->", ck(m1), len(m1), "| wplib", ck(l0), "->", ck(l1), len(l1))
