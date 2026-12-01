# Builds the combined CE-M1-R0 + C1 harness main_combo.py from the CE-002 harness main_ce.py (ck 183454734, identical to
# QC project 40220870 main.py) by exact string replacements; CE logic is untouched: it sees only daily bars (DailyView),
# its order handler never receives C1 fills, and C1 never touches CE positions or orders.
import os, sys
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(D, "..", "..", "..", ".."))
def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h
REPS = [
    ("import wpce as _ce\n", "import wpce as _ce\nimport c1sleeve as _c1\n"),
    ("        self.schedule.on(self.date_rules.every_day(), self.time_rules.at(19, 0), self._decide)\n",
     "        self.schedule.on(self.date_rules.every_day(), self.time_rules.at(19, 0), self._decide)\n        _c1.init(self)\n"),
    ("    def on_order_event(self, oe):\n",
     "    def on_order_event(self, oe):\n        if _c1.on_order_event(self, oe):\n            return\n        self._ce_on_order_event(oe)\n\n    def _ce_on_order_event(self, oe):\n"),
    ("    def on_data(self, data):\n",
     "    def on_data(self, data):\n        _c1.on_data(self, data)\n        v = _c1.daily_view(self, data)\n        if len(v.bars) > 0:\n            self._ce_on_data(v)\n\n    def _ce_on_data(self, data):\n"),
    ("        _ce.ce_report(self)\n", "        _ce.ce_report(self)\n        _c1.report(self)\n"),
]
src = open(os.path.join(R, "experiments/CE-002-capital-portfolios/src/main_ce.py"), encoding="utf-8").read()
assert ck(src) == 183454734
for o, n in REPS:
    assert src.count(o) == 1, o
    src = src.replace(o, n)
src = src.replace("# WuPhase CE-002 harness (2026-11-30):", "# WuPhase C1 combined book (amendment-3): CE-002 harness plus C1 sleeve (c1sleeve.py).\n# WuPhase CE-002 harness (2026-11-30):", 1)
open(os.path.join(D, "main_combo.py"), "w", encoding="utf-8").write(src)
print(len(src), ck(src))
