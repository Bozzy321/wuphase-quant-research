# PROPX-002 real data run (registration.md committed before this ran). Research node, QC data only, no Object Store.
# Leaders CL, BZ, RB, ZN and follower GE: QC continuous futures, BACKWARDS_PANAMA_CANAL depth 0, LAST_TRADING_DAY (as
# MOVES-001 m_real). FX followers 6C 6S 6M 6N: contract-level series (p2_fx.cl_series, DD-008). Only result tables leave QC.
from AlgorithmImports import *
import numpy as np, pandas as pd, math
if "qb" not in globals():
    qb = QuantBook()
exec(open("p2_core.py").read(), globals())
exec(open("p2_fx.py").read(), globals())
_LTD = DataMappingMode.LAST_TRADING_DAY
GE_END = pd.Timestamp(globals().get("GE_END_STR", "2023-03-31"))


def cload(tk):
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=_LTD, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY, data_mapping_mode=_LTD,
                   data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL, contract_depth_offset=0).reset_index()
    h["d"] = pd.to_datetime(h["time"]).dt.normalize()
    df = h.groupby("d")[["open", "high", "low", "close"]].last().astype(float).dropna()
    for c in ("vol", "oi", "spr"):
        df[c] = np.nan
    df["roll"] = False
    sp = qb.securities[f.symbol].symbol_properties
    return dict(df=df, tick=float(sp.minimum_price_variation), mult=float(sp.contract_multiplier))


P2DAT = globals().get("P2DAT", {})
for tk in P2MK:
    if tk in P2DAT:
        continue
    if tk in FXF:
        P2DAT[tk] = cl_series(tk)
    else:
        P2DAT[tk] = cload(tk)
        if tk == "GE":
            P2DAT[tk]["df"] = P2DAT[tk]["df"][P2DAT[tk]["df"].index <= GE_END]
P2PRE = {tk: prep(tk, d["df"], d["tick"], d["mult"]) for tk, d in P2DAT.items()}
P2PAIRS = pstates(P2PRE)
P2REC = collect2(P2PRE, P2PAIRS)
P2SUM = summarise2(P2REC, ci=True)
o = ["PROPX-002 real. F vol units net of 3 ticks, PS points; EV vs pooled forward-window matched controls; [month-block 95%] * excludes 0"]
o.append("data: " + " ".join(f"{tk}:{d['df'].index[0].date()}..{d['df'].index[-1].date()}/n{len(d['df'])}/valid{int(P2PRE[tk]['valid'].sum())}" for tk, d in P2DAT.items()))
o.append("pairs: " + " ".join(f"{pname(p)} ON{int((P2PRE[p[1]]['st'][pname(p)] & P2PRE[p[1]]['valid']).sum())}" for p in P2PAIRS))
yrs = {"all": 16.83, "10-16": 7.0, "17-22": 6.0, "23-26": 3.83}
for r in P2SUM.itertuples():
    if r.n == 0:
        o.append(f"{r.grp:9s} {r.cell:6s} {r.out:3s} n0"); continue
    k = 100 if r.out == "PS" else 1
    star = "*" if (r.lo > 0 or r.hi < 0) else ""
    extra = f" trig{r.trig} usd/day {r.ev * 1000:+,.0f}" if r.out == "F20" else ""
    if r.out == "F20" and r.cell in yrs:
        extra += f" usd/yr {r.ev / 20 * r.n / yrs[r.cell] * 1000:+,.0f}"
    o.append(f"{r.grp:9s} {r.cell:6s} {r.out:3s} n{r.n:5d} ev {r.ev * k:+.3f} [{r.lo * k:+.3f},{r.hi * k:+.3f}]{star} ctl {r.ctl * k:+.3f}{extra}")
X = P2REC.copy(); X["yr"] = pd.DatetimeIndex(X.date).year
o.append("pooled F20 by year: " + " ".join(f"{y} {ev_of(g, 'F20')[0]:+.2f}({len(g)})" for y, g in X.groupby("yr")))
o.append("pooled leave-one-year-out F20: " + " ".join(f"-{y} {ev_of(X[X.yr != y], 'F20')[0]:+.2f}" for y in sorted(X.yr.unique())))
for fam, g in X.groupby("fam"):
    o.append(f"fam {fam} F20 by year: " + " ".join(f"{y} {ev_of(h, 'F20')[0]:+.2f}({len(h)})" for y, h in g.groupby("yr")))
P2REAL_OUT = "\n".join(o)
print(P2REAL_OUT[:3000])
