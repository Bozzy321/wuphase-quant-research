# C1 success criterion from the runtime statistics of arms A and C (monthly net P&L strings "C1 Mxx", $k per entry month).
# Usage: python3 c1_compare.py A.json C.json  (each a JSON dict of runtimeStatistics as returned by backtests/read)
import json, sys, numpy as np
def months(s):
    txt = "".join(s[k] for k in sorted(k for k in s if k.startswith("C1 M")))
    d = {}
    for tok in txt.split():
        k, v = tok.split(":"); d[k] = float(v)
    return d
A, C = (months(json.load(open(f))) for f in sys.argv[1:3])
allm = [f"{y:02d}{m:02d}" for y in range(10, 27) for m in range(1, 13) if not (y == 26 and m > 10)]
def stat(lo, hi):
    ks = [k for k in allm if lo <= k <= hi]
    d = np.array([A.get(k, 0.0) - C.get(k, 0.0) for k in ks])
    rg = np.random.default_rng(20261201); bs = d[rg.integers(0, len(d), size=(5000, len(d)))].mean(1)
    return len(ks), d.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), sum(A.get(k, 0) for k in ks), sum(C.get(k, 0) for k in ks)
for lo, hi, nm in (("1001", "1612", "2010-16"), ("1701", "2212", "2017-22"), ("2301", "2610", "2023-26"), ("1701", "2610", "2017-26 (criterion)"), ("1001", "2610", "all")):
    n, m, l, h, sa, sc = stat(lo, hi)
    print(f"{nm}: months {n}, mean monthly A minus C {m:+.2f}k [{l:+.2f},{h:+.2f}], A total {sa:+.1f}k, C total {sc:+.1f}k")
