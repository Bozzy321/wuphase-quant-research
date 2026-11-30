# WuPhase Research Node 2 (project 40220287), cell 1: data loader. Exploratory, research node, QC data only.
# 20 discovery markets, QC continuous futures, BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY, 2009-06-01 .. 2026-11-01.
# Builds P2 (adjusted closes), MULT (contract multipliers), and SIG[tk] = (r, sig) exactly as
# research/cta/SB-005-horizons-direction/cell7.py: r = next-day price change per unit of lagged EWMA sigma (alpha 1/61).
# Run in the notebook as: exec(open("wp_load.py").read())
from AlgorithmImports import *
import numpy as np, pandas as pd, math, io, contextlib, json
qb = QuantBook()
GROUPS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
          "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
G = {t: g for g, L in GROUPS.items() for t in L}
P2, MULT, FSYM = {}, {}, {}
for tk in G:
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2009, 6, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    s = h.groupby("time")["close"].last().astype(float); s.index = pd.to_datetime(s.index).normalize()
    P2[tk] = s[~s.index.duplicated()]
    MULT[tk] = float(qb.securities[f.symbol].symbol_properties.contract_multiplier); FSYM[tk] = f.symbol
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
LOAD_OUT = json.dumps({tk: [str(P2[tk].index[0].date()), str(P2[tk].index[-1].date()), len(P2[tk]), MULT[tk]] for tk in P2})
print(LOAD_OUT)
