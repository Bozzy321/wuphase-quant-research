# ENTRY-001 amendment 2 calibration: the full event and control machinery (e1_core.py, e1_rep.py estimator) run on
# synthetic martingale surrogates (no market data): 20 markets, business days 2008-2026, Student t(4) innovations with
# GARCH(1,1)-type volatility clustering, opens = previous close plus noise. Any entry value measured here is estimator
# bias (or noise), because a martingale has none. Run locally: python3 e1_null_calib.py <path to e1_core.py> <seeds>
import sys, types, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
sys.modules["AlgorithmImports"] = types.ModuleType("AlgorithmImports")
core = open(sys.argv[1]).read(); core = core[:core.index("_t0 = _t.time()")]
EMK = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
mets = ["F1", "F5", "F20", "F60", "UB", "N05", "R1A"]
res = []
for seed in range(int(sys.argv[2])):
    rng = np.random.default_rng(1000 + seed); idx = pd.bdate_range("2008-01-01", "2026-10-30"); n = len(idx)
    g = dict(qb=object()); exec(core, g)
    rows = []
    for tk in EMK:
        z = rng.standard_t(4, n) / np.sqrt(2); h = np.empty(n); h[0] = 1.0; e = np.empty(n)
        for i in range(n):
            if i: h[i] = 0.02 + 0.08 * e[i - 1] ** 2 + 0.90 * h[i - 1]
            e[i] = np.sqrt(h[i]) * z[i]
        c = 1000 + np.cumsum(e); o = np.r_[c[0], c[:-1]] + 0.2 * np.sqrt(h) * rng.standard_normal(n)
        hi = np.maximum(o, c) + 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n)); lo = np.minimum(o, c) - 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n))
        df = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx); df["tend"] = idx
        P = g["eprep"](df, 0.01); PL = g["pools"](P)
        for (typ, d), em in P["ev"].items():
            ex = g["exzone"](em)
            for t in np.flatnonzero(em):
                cc = g["match"](P, PL, ex, t); X = P["M"][d][cc]
                r = dict(typ=typ, d=d)
                for m in mets:
                    r["e_" + m] = P["M"][d][t, g["MI"][m]]; r["s_" + m] = np.nansum(X[:, g["MI"][m]]); r["n_" + m] = np.isfinite(X[:, g["MI"][m]]).sum()
                rows.append(r)
    E = pd.DataFrame(rows)
    for (typ, d), q in E.groupby(["typ", "d"]):
        r = dict(seed=seed, ev=f"{typ}{'+' if d > 0 else '-'}", n=len(q))
        for m in mets:
            r[m] = q["e_" + m].mean() - q["s_" + m].sum() / max(q["n_" + m].sum(), 1)
        res.append(r)
R = pd.DataFrame(res)
S = R.groupby("ev").agg(["mean", "std"])
out = ["ENTRY-001 null calibration: entry value measured on martingale surrogates (mean over seeds, sd across seeds in brackets); seeds " + sys.argv[2]]
for ev, row in S.iterrows():
    out.append(f"{ev:4s} n{row[('n', 'mean')]:.0f} " + " ".join(f"{m} {row[(m, 'mean')] * (100 if m in ('UB', 'N05', 'R1A') else 1):+.2f}({row[(m, 'std')] * (100 if m in ('UB', 'N05', 'R1A') else 1):.2f})" for m in mets))
print("\n".join(out))
