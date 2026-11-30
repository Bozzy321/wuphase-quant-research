# Exposure-matched comparison of CE-003 arms (mandate 2026-12-01 s1). Uses the monthly net returns of the "C3 months"
# log lines. Each arm's monthly returns are scaled by one constant so its full-period realised volatility equals 10%
# (a fixed round number, not fitted): r' = r x 10% / vol. Hindsight scaling (whole-period vol), stated as such. Also an
# ordinary least squares regression of R1 on R0 monthly returns: intercept (annualised) is R1's return not explained by
# holding more of R0. Reporting only.
import math, re, sys, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results")
F = {"CE-M1-R0": "CE-M1-R0-313b96f6.txt", "CE-M1-R1": "CE-M1-R1-07066909.txt", "CE-M3-R1": "CE-M3-R1-6c822e19.txt"}
R = {}
for a, f in F.items():
    t = open(os.path.join(D, f)).read()
    R[a] = [float(x) / 100 for x in re.search(r"C3 months\|[^:]*: (.*)", t).group(1).split()]
def vol(x):
    m = sum(x) / len(x); return (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5 * 12 ** 0.5
def st(x):
    n = len(x) / 12; e, pk, dd = 1.0, 1.0, 0.0
    for v in x:
        e *= 1 + v; pk = max(pk, e); dd = min(dd, e / pk - 1)
    w3 = min(math.prod(1 + v for v in x[i:i + 3]) - 1 for i in range(len(x) - 2))
    m = sum(x) / len(x)
    return f"CAGR {100 * (e ** (1 / n) - 1):+.2f}% vol {100 * vol(x):.2f}% Sharpe {m / (vol(x) / 12 ** 0.5) * 12 ** 0.5:.2f} maxDD(monthly) {100 * dd:.1f}% worst month {100 * min(x):.2f}% worst 3 months {100 * w3:.2f}%"
for a, x in R.items():
    k = 0.10 / vol(x)
    print(f"{a}: as run {st(x)} | scaled x{k:.3f} to 10% vol: {st([v * k for v in x])}")
for b in ("CE-M1-R1", "CE-M3-R1"):
    y, x = R[b], R["CE-M1-R0"]
    n = len(x); mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x); beta = sum((u - mx) * (w - my) for u, w in zip(x, y)) / sxx
    al = my - beta * mx; res = [w - al - beta * u for u, w in zip(x, y)]
    se = (sum(e * e for e in res) / (n - 2) / n) ** 0.5
    c = sum((u - mx) * (w - my) for u, w in zip(x, y)) / (sxx * sum((w - my) ** 2 for w in y)) ** 0.5
    print(f"{b} on CE-M1-R0 monthly: beta {beta:.3f}, intercept {1200 * al:+.2f}%/yr (t {al / se:.2f}), correlation {c:.3f}, tracking vol {100 * vol(res):.2f}%")
