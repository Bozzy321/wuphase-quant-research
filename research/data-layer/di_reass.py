# DI-001 Part 2 (narrowed 2026-12-01e): trend scarcity and cross-market correlation (research/history/trend-weakening)
# rerun on the clean layer. Runs trend_weakening.py unchanged (uploaded as di_tw.py) twice: on wp_load's LTD Panama series (original) and on
# wp_data contract chains (DI_E from di_audit.py, same window 2009-06-01 .. 2026-11-01). Only result tables leave QC.
from AlgorithmImports import *
import numpy as np, pandas as pd, math, json
if "qb" not in globals():
    qb = QuantBook()
_res = []
exec(open("wp_load.py").read(), globals())
exec(open("di_tw.py").read(), globals())
_res.append("ORIGINAL (wp_load: LAST_TRADING_DAY, BACKWARDS_PANAMA_CANAL)\n" + TW_OUT)
P2_ORIG = P2
P2 = {tk: DI_E[tk].close[(DI_E[tk].index >= "2009-06-01") & (DI_E[tk].index < "2026-11-01")] for tk in G}
H = (5, 10, 20, 60, 130, 260, 520)
S0 = pd.Timestamp("2011-07-01")
def mk(p):
    d = p.diff(); sd = np.sqrt((d ** 2).ewm(alpha=1 / 61, adjust=False).mean())
    r = d / sd.shift(1)
    return d, sd, r
def don(p, n):
    hi, lo = p.rolling(n).max().shift(1), p.rolling(n).min().shift(1); pos = np.zeros(len(p)); cur = 0.0
    for i, (c, a, b) in enumerate(zip(p.values, hi.values, lo.values)):
        if np.isfinite(a) and c > a: cur = 1.0
        elif np.isfinite(b) and c < b: cur = -1.0
        pos[i] = cur
    return pd.Series(pos, index=p.index)
SIG, SD = {}, {}
for tk, p in P2.items():
    d, sd, r = mk(p)
    sig = {f"TS{h}": np.sign(p - p.shift(h)) for h in H}
    sig["LONG"] = pd.Series(1.0, index=p.index)
    m12 = np.sign(p - p.shift(252)); sig["TS12m-monthly"] = m12.where(p.index.to_series().dt.month.diff().fillna(1) != 0).ffill()
    sig["DON100"] = don(p, 100)
    sig["MA50/200"] = np.sign(p.rolling(50).mean() - p.rolling(200).mean())
    sig["P>MA200"] = np.sign(p - p.rolling(200).mean())
    sig["BLEND20-260"] = sum(np.sign(p - p.shift(h)) for h in (20, 60, 130, 260)) / 4.0
    SIG[tk] = (r, sig); SD[tk] = sd
exec(open("di_tw.py").read(), globals())
_res.append("CLEAN (wp_data contract chain, DATAFIX roll rule)\n" + TW_OUT)
DIREASS_OUT = "\n".join(_res)
print(DIREASS_OUT)
