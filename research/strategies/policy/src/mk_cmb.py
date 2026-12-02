# Builds main_cmb.py (combined CE-M1-R1 plus one POLICY-001 sleeve) from the CE-003 harness main_c3.py (ck 183590917)
# by exact string replacements (each old string occurs exactly once). The CTA logic is unchanged except that its
# current position excludes the sleeve's contracts and the sleeve's delta is netted into the CTA's order.
# wplib, wpra, wpce, wpc3 and wpcfg (CE-M1-R1, ck 4336254) are used unchanged; wppol.py and fomc.py are added.
import os, sys
D = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(D, "..", "..", "..", ".."))


def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h


MAIN = [
    ("# WuPhase CE-003 harness (2026-11-30):",
     "# WuPhase POLICY-001 combined harness (2026-12-02): CE-003 main ck 183590917 plus a policy sleeve (wppol.py).\n# WuPhase CE-003 harness (2026-11-30):"),
    ("import wpc3 as _c3\n", "import wpc3 as _c3\nimport wppol as _pol\n"),
    ("self.time_rules.at(19, 0), self._decide)\n", "self.time_rules.at(19, 0), self._decide)\n        _pol.init(self)\n"),
    ("    def on_data(self, data):\n        try:\n", "    def on_data(self, data):\n        _pol.data(self, data)\n        try:\n"),
    ("cur = float(self.portfolio[cur_sym].quantity) if cur_sym is not None else 0.0",
     "cur = _pol.cta_cur(self, tk, float(self.portfolio[cur_sym].quantity)) if cur_sym is not None else 0.0"),
    ("        _lib.rz_guard(self, tgt)\n", "        _lib.rz_guard(self, tgt)\n        _pol.day(self, tgt_sym, tpv)\n"),
    ('o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")',
     'o = self.market_order(sym, want - cur + _pol.take(self, tk), tag=f"{VARIANT} {tk}")'),
    ("                self._episode(tk, cur)\n\n    def _episode(self, tk, q):",
     "                self._episode(tk, cur)\n        _pol.rest(self, tgt_sym)\n\n    def _episode(self, tk, q):"),
    ("_c3.report(self)\n", "_c3.report(self)\n        _pol.report(self)\n"),
]


def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src


if __name__ == "__main__":
    m0 = open(os.path.join(R, "experiments/CE-003-structural-cta/src/main_c3.py"), encoding="utf-8").read()
    m1 = apply(m0, MAIN)
    open(os.path.join(D, "main_cmb.py"), "w", encoding="utf-8").write(m1)
    print("main", ck(m0), "->", ck(m1), len(m1))
