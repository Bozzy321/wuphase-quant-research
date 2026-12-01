# ECON-001 COT-HP quick node check (registration.md, committed d48be91 before outcomes). Research node, QC data only,
# no Object Store. Prints result tables only. Output variable EC_OUT. Needs p2_fx.py in the project (cl_series).
from AlgorithmImports import *
import numpy as np, pandas as pd
if "qb" not in globals():
    qb = QuantBook()
_L = []
def P(*a):
    _L.append(" ".join(str(x) for x in a))
MAP = {"ES": "E_MINI_SP_500", "NQ": "NASDAQ_MINI", "RTY": "RUSSELL_E_MINI", "NKD": "NIKKEI_STOCK_AVERAGE",
       "ZT": "UST_2_Y_NOTE", "ZF": "UST_5_Y_NOTE", "ZN": "UST_10_Y_NOTE", "ZB": "UST_BOND", "6E": "EURO_FX",
       "6J": "JAPANESE_YEN", "6B": "BRITISH_POUND", "6A": "AUSTRALIAN_DOLLAR", "GC": "GOLD", "SI": "SILVER",
       "HG": "COPPER_1", "CL": "CRUDE_OIL_LIGHT_SWEET_WTI", "NG": None, "ZW": "WHEAT_SRW", "ZC": "CORN", "ZS": "SOYBEANS"}
CLS = {"ES": "eq", "NQ": "eq", "RTY": "eq", "NKD": "eq", "ZT": "rates", "ZF": "rates", "ZN": "rates", "ZB": "rates",
       "6E": "fx", "6J": "fx", "6B": "fx", "6A": "fx", "GC": "metals", "SI": "metals", "HG": "metals", "CL": "energy",
       "NG": "energy", "ZW": "ags", "ZC": "ags", "ZS": "ags"}
FX = ("6E", "6J", "6B", "6A")
D0, D1 = pd.Timestamp("2010-01-01"), pd.Timestamp("2026-10-30")
# NG: only the NYMEX physical contract, if a helper for it exists and returns data
for nm in [m for m in dir(CFTC.Markets) if m.isupper() and ("NYME" in m or "NYMEX" in m) and "NAT" in m and "OPTION" not in m]:
    try:
        s = qb.add_data(CFTCLegacy, getattr(CFTC.Markets, nm), Resolution.DAILY).symbol
        if len(qb.history(s, datetime(2009, 1, 1), datetime(2026, 11, 1), Resolution.DAILY)) > 800:
            MAP["NG"] = nm; break
    except Exception:
        pass
P("NG mapping:", MAP["NG"])

def px(tk):
    if tk in FX:
        exec(open("p2_fx.py").read(), globals())
        r = cl_series(tk); g = r["df"][["open", "close"]].copy(); tick = r["tick"]
    else:
        f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                          data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
        h = qb.history(f.symbol, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
        g = h.groupby("time")[["open", "close"]].last().astype(float).dropna()
        g.index = pd.to_datetime(g.index).normalize(); g = g[~g.index.duplicated(keep="last")]
        tick = float(qb.securities[f.symbol].symbol_properties.minimum_price_variation)
    d = g.close.diff()
    g["sd"] = np.sqrt((d ** 2).ewm(alpha=1 / 61, adjust=False).mean())
    return g, tick

def cot(nm):
    s = qb.add_data(CFTCLegacy, getattr(CFTC.Markets, nm), Resolution.DAILY).symbol
    h = qb.history(s, datetime(2004, 1, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    h = h[h.openinterest > 0]
    x = (h.commercialnet / h.openinterest).values.astype(float)
    t = pd.to_datetime(h.time).values
    xs = pd.Series(x)
    mu = xs.shift(1).rolling(156, min_periods=104).mean(); sdv = xs.shift(1).rolling(156, min_periods=104).std()
    z = -(xs - mu) / sdv
    return pd.DataFrame({"t": t, "z": z.values}).dropna()

rows = []
for tk, nm in MAP.items():
    if nm is None:
        continue
    try:
        g, tick = px(tk); C = cot(nm)
    except Exception as e:
        P(tk, "LOAD FAIL", str(e)[:150]); continue
    idx = g.index; O = g.open.values; Cl = g.close.values; SD = g.sd.values
    # entry = first trading day strictly after the publication date (publication 15:30 NY, after the regular close here)
    ent = np.searchsorted(idx.values, (pd.to_datetime(C.t).dt.normalize() + pd.Timedelta(days=1)).values)
    C = C.assign(e=ent); C = C[(C.e < len(idx)) & (C.e > 260)]
    C = C.drop_duplicates("e", keep="last").reset_index(drop=True)
    for i in range(len(C) - 1):
        e, e2 = int(C.e[i]), int(C.e[i + 1])
        d = idx[e]
        if d < D0 or d > D1 or e2 <= e or e2 - e > 10:
            continue
        sd = SD[e - 1]
        if not np.isfinite(sd) or sd <= 0:
            continue
        pub = pd.Timestamp(C.t[i]).normalize()
        jp = np.searchsorted(idx.values, pub.to_datetime64(), side="right") - 1      # publication-day close
        jr = np.searchsorted(idx.values, (pub - pd.Timedelta(days=3)).to_datetime64(), side="right") - 1  # Tuesday ref close
        rows.append(dict(tk=tk, cls=CLS[tk], d=d, z=float(C.z[i]), fw=(O[e2] - O[e]) / sd,
                         f20=(O[min(e + 20, len(O) - 1)] - O[e]) / sd if e + 20 < len(O) else np.nan,
                         r12=np.sign(Cl[e - 1] - Cl[e - 253]), r13=(Cl[e - 1] - Cl[e - 66]) / sd / np.sqrt(65),
                         pre=(Cl[jp] - Cl[jr]) / sd if jr >= 0 else np.nan, c=1.5 * tick / sd))
    P(tk, nm, "weeks", sum(1 for r in rows if r["tk"] == tk))
X = pd.DataFrame(rows).sort_values(["tk", "d"]).reset_index(drop=True)
X["w"] = X.z.clip(-2, 2) / 2
def book(X, wcol):
    w = X[wcol]; wp = X.groupby("tk")[wcol].shift(1).fillna(0)
    pnl = w * X.fw - (w - wp).abs() * X.c
    return pd.DataFrame({"d": X.d, "p": pnl}).groupby("d").p.mean()
def sh(s):
    return s.mean() / s.std() * np.sqrt(52) if len(s) > 10 and s.std() > 0 else np.nan
X["wt"] = X.r12; X["wl"] = 1.0
B = {k: book(X, k) for k in ("w", "wt", "wl")}
X["wL"] = X.w.clip(lower=0); X["wS"] = X.w.clip(upper=0)
B["long leg"] = book(X, "wL"); B["short leg"] = book(X, "wS")
X["wg"] = X.w; Bg = {}
PER = [("2010-16", "2010-01-01", "2016-12-31"), ("2017-22", "2017-01-01", "2022-12-31"), ("2023-26", "2023-01-01", "2026-12-31")]
P("== weekly net Sharpe (vol-unit book, equal risk, 1.5 ticks a side)")
P("book all " + " ".join(p[0] for p in PER) + " | mean weekly pnl")
for k, s in B.items():
    P(k, round(sh(s), 2), *[round(sh(s[(s.index >= a) & (s.index <= b)]), 2) for _, a, b in PER], "|", round(s.mean(), 4))
P("gross COT Sharpe", round(sh(pd.DataFrame({"d": X.d, "p": X.w * X.fw}).groupby("d").p.mean()), 2),
  "turnover per week (mean |dw|)", round((X.w - X.groupby("tk").w.shift(1)).abs().mean(), 3))
# alpha on TSMOM, month-block bootstrap
J = pd.concat([B["w"], B["wt"]], axis=1, keys=["c", "t"]).dropna()
def ab(J):
    b = np.cov(J.c, J.t)[0, 1] / J.t.var(); return J.c.mean() - b * J.t.mean(), b
a0, b0 = ab(J); mo = J.index.to_period("M"); ums = mo.unique(); rng = np.random.default_rng(1)
grp = {m: J[mo == m] for m in ums}; ad = []
for _ in range(1000):
    pick = rng.choice(len(ums), len(ums)); ad.append(ab(pd.concat([grp[ums[i]] for i in pick]))[0])
ad = np.array(ad)
P("== alpha on TSMOM: weekly alpha", round(a0, 5), "annual Sharpe-equivalent", round(a0 / J.c.std() * np.sqrt(52), 2),
  "beta", round(b0, 2), "t(boot)", round(a0 / ad.std(), 2), "95%", np.round(np.percentile(ad, [2.5, 97.5]), 5).tolist(),
  "corr", round(J.c.corr(J.t), 2))
# panel regression with controls, month-cluster bootstrap
Y = X.dropna(subset=["fw", "r13"]).copy(); Y["fwn"] = Y.fw - Y.c * 0
A = np.column_stack([np.ones(len(Y)), Y.z.clip(-3, 3), Y.r12, Y.r13]); yv = Y.fw.values
def ols(A, y):
    return np.linalg.lstsq(A, y, rcond=None)[0]
c0 = ols(A, yv); mY = Y.d.dt.to_period("M").values; um = np.unique(mY); gi = {m: np.flatnonzero(mY == m) for m in um}; cb = []
for _ in range(500):
    ii = np.concatenate([gi[um[k]] for k in rng.choice(len(um), len(um))]); cb.append(ols(A[ii], yv[ii]))
cb = np.array(cb)
P("== panel next-week return (vol units) on z | controls 12m sign, 13w move: coef z", round(c0[1], 4), "t", round(c0[1] / cb[:, 1].std(), 2),
  "| r12", round(c0[2], 4), "t", round(c0[2] / cb[:, 2].std(), 2), "| r13", round(c0[3], 4), "t", round(c0[3] / cb[:, 3].std(), 2), "n", len(Y))
A1 = np.column_stack([np.ones(len(Y)), Y.z.clip(-3, 3)]); c1 = ols(A1, yv)
P("   z alone coef", round(c1[1], 4), "| corr(z, r12)", round(np.corrcoef(Y.z, Y.r12)[0, 1], 2), "corr(z, r13)", round(np.corrcoef(Y.z, Y.r13)[0, 1], 2))
P("== by class: net Sharpe COT | TSMOM | n markets")
for cl in ["eq", "rates", "fx", "metals", "energy", "ags"]:
    S = X[X.cls == cl]
    if len(S):
        P(cl, round(sh(book(S, "w")), 2), "|", round(sh(book(S, "wt")), 2), "|", S.tk.nunique())
P("== extremes: mean aligned next-week and 20-session return (vol units), sign(z) * move")
for lo, hi, lab in ((1.5, 99, "z>=1.5 (hedgers very short: long)"), (-99, -1.5, "z<=-1.5 (hedgers very long: short)"), (-0.5, 0.5, "|z|<0.5")):
    S = X[(X.z >= lo) & (X.z <= hi)]; sg = np.sign(S.z) if lab[0] != "|" else 1
    P(lab, "n", len(S), "fw", round((sg * S.fw).mean(), 3), "f20", round((sg * S.f20).mean(), 3), "pre (Tue to Fri, aligned)", round((sg * S.pre).mean(), 3))
P("   all weeks: aligned pre-publication move (Tue ref to Fri close) per unit w", round((X.w * X.pre).mean(), 4), "post next week", round((X.w * X.fw).mean(), 4))
# null: circular shift of z per market
ns = []
zs = {tk: X.loc[X.tk == tk, "z"].values for tk in X.tk.unique()}
for k in range(200):
    Z = X.copy(); r2 = np.random.default_rng(100 + k)
    for tk, z in zs.items():
        n = len(z); off = int(r2.integers(52, max(53, n - 52))); Z.loc[Z.tk == tk, "z"] = np.roll(z, off)
    Z["w"] = Z.z.clip(-2, 2) / 2; ns.append(sh(book(Z, "w")))
ns = np.array(ns)
P("== null (200 circular shifts): Sharpe mean", round(np.nanmean(ns), 2), "sd", round(np.nanstd(ns), 2), "95th pct", round(np.nanpercentile(ns, 95), 2),
  "real", round(sh(B["w"]), 2), "share of null >= real", round(np.mean(ns >= sh(B["w"])), 3))
yr = B["w"].groupby(B["w"].index.year).sum()
P("== yearly COT book (sum of weekly vol-unit pnl):", " ".join(f"{y}:{v:+.2f}" for y, v in yr.items()))
EC_OUT = "\n".join(_L)
print(EC_OUT)
