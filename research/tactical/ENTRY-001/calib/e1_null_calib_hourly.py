# ENTRY-001 hourly null calibration for post-registration addition 1 (N05h, R1Ah, J05h) and the 1h/4h entry value:
# the unchanged e1_core.py, e1_rep.py and e1_hour.py run on synthetic martingale surrogates (no market data). Per market:
# GARCH(1,1)-type daily variance with Student t(4) shocks, split into 8 regular-hours hourly bars per day plus an overnight
# increment (so the daily open differs from the previous close, as in QC's regular-hours bars). Daily OHLC aggregate the
# hourly bars; daily bars end at the last hourly bar. Any entry value measured here is estimator bias or noise.
# Run: python3 e1_null_calib_hourly.py <dir with e1_core.py e1_rep.py e1_hour.py> <seeds>
import sys, types, re, numpy as np, pandas as pd, warnings
from datetime import datetime
warnings.filterwarnings("ignore")
m = types.ModuleType("AlgorithmImports"); m.datetime = datetime
class _R: HOUR = "h"; DAILY = "d"
m.Resolution = _R; sys.modules["AlgorithmImports"] = m
D = sys.argv[1]; core = open(D + "/e1_core.py").read(); rep = open(D + "/e1_rep.py").read(); hour = open(D + "/e1_hour.py").read()
EMK = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
rows = []
for seed in range(int(sys.argv[2])):
    rng = np.random.default_rng(5000 + seed)
    days = pd.bdate_range("2008-01-01", "2026-10-30"); nd = len(days)
    EDAT, HD = {}, {}
    for tk in EMK:
        z = rng.standard_t(4, nd) / np.sqrt(2); h = np.empty(nd); e = np.empty(nd); h[0] = 1.0
        for i in range(nd):
            if i: h[i] = 0.02 + 0.08 * e[i - 1] ** 2 + 0.90 * h[i - 1]
            e[i] = np.sqrt(h[i]) * z[i]
        # overnight share 30% of daily variance, 8 hourly bars share the rest
        on = np.sqrt(0.3 * h) * rng.standard_normal(nd)
        hr = (np.sqrt(0.7 * h / 8)[:, None] * rng.standard_t(5, (nd, 8)) / np.sqrt(5 / 3))
        lvl = 10000.0; O = np.empty((nd, 8)); C = np.empty((nd, 8))
        for i in range(nd):
            lvl += on[i]
            for k in range(8):
                O[i, k] = lvl; lvl += hr[i, k]; C[i, k] = lvl
        wig = np.abs(rng.standard_normal((nd, 8, 2))) * np.sqrt(0.7 * h / 8)[:, None, None] * 0.6
        Hh = np.maximum(O, C) + wig[:, :, 0]; Lh = np.minimum(O, C) - wig[:, :, 1]
        ends = np.array([days + pd.Timedelta(hours=10 + k) for k in range(8)]).T
        hdf = pd.DataFrame(dict(open=O.ravel(), high=Hh.ravel(), low=Lh.ravel(), close=C.ravel()), index=pd.DatetimeIndex(ends.ravel()))
        ddf = pd.DataFrame(dict(open=O[:, 0], high=Hh.max(1), low=Lh.min(1), close=C[:, -1]), index=days)
        ddf["tend"] = days + pd.Timedelta(hours=17)
        EDAT[tk] = dict(df=ddf, tick=0.01, sym=tk); HD[tk] = hdf
    g = dict(EDAT=EDAT, HD=HD, qb=object(), HLOG=[])
    exec(core, g); exec(rep, g); exec(hour, g)
    for line in g["E1_HOUR_OUT"].split("\n"):
        mm = re.match(r"^(\w\w)([+-]) n(\d+): .*EV F1h ([+-][\d.]+).*F4h ([+-][\d.]+)", line)
        if mm:
            cur = dict(seed=seed, ev=mm.group(1) + mm.group(2), n=int(mm.group(3)), F1h=float(mm.group(4)), F4h=float(mm.group(5))); rows.append(cur)
        m2 = re.search(r"N05h ev \d+% ctl \d+% EV ([+-]\d+).*R1Ah ev \d+% ctl \d+% EV ([+-]\d+).*J05h EV ([+-]\d+)", line)
        if m2:
            rows[-1].update(N05h=int(m2.group(1)), R1Ah=int(m2.group(2)), J05h=int(m2.group(3)))
R = pd.DataFrame(rows)
S = R.groupby("ev").agg(["mean", "std"])
out = [f"ENTRY-001 hourly null calibration (martingale surrogates, seeds {sys.argv[2]}): mean over seeds (sd across seeds)"]
for ev, r in S.iterrows():
    out.append(f"{ev:4s} n{r[('n', 'mean')]:.0f} F1h {r[('F1h', 'mean')]:+.3f}({r[('F1h', 'std')]:.3f}) F4h {r[('F4h', 'mean')]:+.3f}({r[('F4h', 'std')]:.3f})"
               + (f" N05h {r[('N05h', 'mean')]:+.1f}({r[('N05h', 'std')]:.1f}) R1Ah {r[('R1Ah', 'mean')]:+.1f}({r[('R1Ah', 'std')]:.1f}) J05h {r[('J05h', 'mean')]:+.1f}({r[('J05h', 'std')]:.1f})" if ('N05h', 'mean') in r.index and r[('N05h', 'mean')] == r[('N05h', 'mean')] else ""))
print("\n".join(out))
