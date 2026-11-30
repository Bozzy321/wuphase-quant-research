# Illustrative collateral yield line for CE-003 (reporting only, never part of the trading return).
# Monthly trading returns from the "C3 months" log line (month-end to month-end, first month from the first held day);
# collateral yield each month = TB3MS monthly average (percent, discount basis, data/tb3ms_2010_2026.txt) / 12 on the
# equity at the start of the month (the whole equity is assumed held in bills; margin is about 7% of equity on average).
# Usage: python3 collateral.py results/<arm>.txt
import math, os, re, sys
D = os.path.dirname(os.path.abspath(__file__))
tb = {}
for ln in open(os.path.join(D, "..", "data", "tb3ms_2010_2026.txt")):
    if ln[:2] == "20":
        y, v = ln.split(":")
        for m, x in enumerate(v.split(), 1):
            tb[(int(y), m)] = float(x) / 100
txt = open(sys.argv[1]).read()
m = re.search(r"C3 months\| from (\d{4})-(\d\d) month-end to month-end net %: (.*)", txt)
y, mo, rs = int(m.group(1)), int(m.group(2)), [float(x) / 100 for x in m.group(3).split()]
E, Ec, rt, rc, cy = 1.0, 1.0, [], [], []
for r in rs:
    c = tb[(y, mo)] / 12
    rt.append(r); rc.append(r + c); cy.append(c)
    mo += 1
    if mo == 13:
        y, mo = y + 1, 1
n = len(rs) / 12
def st(x):
    g = math.prod(1 + v for v in x) ** (1 / n) - 1
    mu = sum(x) / len(x); sd = (sum((v - mu) ** 2 for v in x) / (len(x) - 1)) ** 0.5
    return f"CAGR {100 * g:+.2f}% vol {100 * sd * 12 ** 0.5:.2f}% Sharpe(monthly, no rf) {mu / sd * 12 ** 0.5:.2f}"
ex = [a - b for a, b in zip(rc, cy)]
print(f"months {len(rs)}; trading only: {st(rt)}; collateral yield mean {100 * sum(cy) / n:.2f}%/yr; "
      f"trading plus illustrative collateral: {st(rc)}; Sharpe of combined in excess of bills equals trading-only Sharpe")
