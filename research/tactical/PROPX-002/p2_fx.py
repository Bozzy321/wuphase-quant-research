# PROPX-002 contract-level series (DD-008 option "raw contract-level returns"). QC continuous FX series carry unadjusted
# serial-expiry level shifts (DD-008; the step-1 probe found them in 6C to 2017-02 and in 6M to 2018-11). This builds a
# follower series from individual QC contracts instead: hold the nearest quarterly contract (Mar, Jun, Sep, Dec) until
# 5 business days before its expiry, then the next quarterly; every daily change (open, high, low, close) is measured
# within one contract against that contract's own previous close; the series is the additive back-adjusted chain of
# those changes, ending at the last real close. Serial months are never held. Needs qb (QuantBook).
from AlgorithmImports import *
import numpy as np, pandas as pd


def cl_series(tk, start=datetime(2008, 1, 1), end=datetime(2026, 11, 1)):
    f = qb.add_future(tk, Resolution.DAILY)
    f.set_filter(timedelta(0), timedelta(220))
    tick = float(qb.securities[f.symbol].symbol_properties.minimum_price_variation)
    mult = float(qb.securities[f.symbol].symbol_properties.contract_multiplier)
    parts = []
    y0 = start.year
    while y0 <= end.year:          # yearly chunks keep memory small
        a = max(start, datetime(y0, 1, 1)); b = min(end, datetime(y0 + 1, 1, 1))
        h = qb.future_history(f.symbol, a, b, Resolution.DAILY)
        df = h.data_frame if hasattr(h, "data_frame") else h
        if df is not None and len(df):
            x = df.reset_index()
            keep = [c for c in ("expiry", "symbol", "time", "open", "high", "low", "close") if c in x.columns]
            parts.append(x[keep].dropna(subset=["close"]))
        y0 += 1
    X = pd.concat(parts, ignore_index=True)
    X["d"] = pd.to_datetime(X["time"]).dt.normalize(); X["expiry"] = pd.to_datetime(X["expiry"]).dt.normalize()
    X = X[X.expiry.dt.month.isin([3, 6, 9, 12])]
    X = X.groupby(["expiry", "d"])[["open", "high", "low", "close"]].last().astype(float).reset_index()
    X = X.sort_values(["expiry", "d"])
    X["pc"] = X.groupby("expiry")["close"].shift(1)
    W = {e: g.set_index("d") for e, g in X.groupby("expiry")}
    exps = np.array(sorted(W)); days = pd.DatetimeIndex(sorted(X.d.unique()))
    bd = pd.offsets.BDay(5)
    rows = []; held = []
    for d in days:
        cand = [e for e in exps if d < e - bd]
        if not cand:
            continue
        e = cand[0]
        g = W[e]
        if d not in g.index or not np.isfinite(g.at[d, "pc"]):
            continue
        r = g.loc[d]
        rows.append((d, r.open - r.pc, r.high - r.pc, r.low - r.pc, r.close - r.pc, r.close)); held.append(e)
    R = pd.DataFrame(rows, columns=["d", "do", "dh", "dl", "dc", "c"]).set_index("d")
    C = R.dc.cumsum(); C = C - C.iloc[-1] + R.c.iloc[-1]; Cp = C.shift(1)
    out = pd.DataFrame(dict(open=Cp + R["do"], high=Cp + R.dh, low=Cp + R.dl, close=C), index=R.index).iloc[1:]
    out["high"] = np.maximum.reduce([out.high, out.open, out.close]); out["low"] = np.minimum.reduce([out.low, out.open, out.close])
    hs = pd.Series(held, index=R.index).iloc[1:]
    out["roll"] = (hs != hs.shift(1)).values
    out.loc[out.index[0], "roll"] = False
    for c in ("vol", "oi", "spr"):
        out[c] = np.nan
    return dict(df=out, tick=tick, mult=mult)
