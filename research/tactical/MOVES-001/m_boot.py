# MOVES-001 N2: calendar-month block bootstrap of real days (definitions.md section 4). Research node; needs m_real.py
# globals (MDAT, m_core functions) and wp_io.py (save). Per market daily vectors (open gap, high, low, close in units of
# the previous sd; volume / previous 250-session mean; daily log change of open interest; daily spread change with the
# roll flag) are resampled in calendar-month blocks, the same months for every market; prices and series are rebuilt
# and every state, episode and outcome is recomputed with the unchanged m_core code. Only summary tables leave QC.
import numpy as np, pandas as pd, math


def mboot(seed, MD):
    rng = np.random.default_rng(7700 + seed)
    inc = {}
    for tk, d in MD.items():
        df = d["df"]; C = df.close.values; dC = np.diff(C, prepend=np.nan)
        sd = np.sqrt(pd.Series(dC ** 2).ewm(alpha=1 / 61, adjust=False).mean().values); sp = np.r_[np.nan, sd[:-1]]
        X = pd.DataFrame(dict(g=(df.open.values - np.r_[np.nan, C[:-1]]) / sp, h=(df.high.values - df.open.values) / sp,
                              l=(df.low.values - df.open.values) / sp, c=(C - df.open.values) / sp), index=df.index)
        v = df.vol.where(df.vol > 0)
        X["vr"] = (v / v.rolling(250, min_periods=200).mean().shift(1)).values
        X["doi"] = np.log(df.oi.where(df.oi > 0)).diff().values
        X["dsp"] = np.where(df.roll.values, 0.0, df.spr.diff().values)
        X["roll"] = df.roll.values.astype(float)
        ok = np.isfinite(X[["g", "h", "l", "c"]].values).all(1) & (np.arange(len(C)) > 60)
        inc[tk] = (X[ok], d["tick"] / np.nanmedian(sd[60:]), d["mult"] * np.nanmedian(sd[60:]),
                   bool(np.isfinite(X.vr).sum() > 500), bool(np.isfinite(X.doi).sum() > 500), bool(np.isfinite(X.dsp).sum() > 500))
    UDr = pd.DatetimeIndex(sorted(set().union(*[set(v[0].index) for v in inc.values()])))
    months = UDr.to_period("M"); um = months.unique()
    pick = um[rng.integers(0, len(um), len(um))]
    seqU = [UDr[months == p] for p in pick]
    newdates = pd.bdate_range("2008-01-01", periods=sum(len(x) for x in seqU))
    newmap, j = [], 0
    for blk in seqU:
        newmap.append(pd.Series(newdates[j:j + len(blk)], index=blk)); j += len(blk)
    res = {}
    for tk, (v, tkr, mlr, hv, ho, hs) in inc.items():
        parts = []
        for blk, nm in zip(seqU, newmap):
            vv = v.loc[v.index.isin(blk)]
            if len(vv):
                parts.append(pd.DataFrame(vv.values, index=nm.loc[vv.index].values, columns=v.columns))
        W = pd.concat(parts)
        n = len(W); C = np.empty(n); O = np.empty(n); H = np.empty(n); L = np.empty(n); var = 1.0; cp = 1000.0
        g, hh, ll, cc = (W[c_].values for c_ in ("g", "h", "l", "c"))
        for i in range(n):
            s = math.sqrt(var); O[i] = cp + g[i] * s; H[i] = O[i] + hh[i] * s; L[i] = O[i] + ll[i] * s; C[i] = O[i] + cc[i] * s
            var = var + (1 / 61) * ((C[i] - cp) ** 2 - var); cp = C[i]
        df = pd.DataFrame(dict(open=O, high=np.maximum.reduce([H, O, C]), low=np.minimum.reduce([L, O, C]), close=C), index=W.index)
        df["vol"] = W.vr.values if hv else np.nan
        df["oi"] = np.exp(np.cumsum(np.nan_to_num(W.doi.values))) if ho else np.nan
        df["spr"] = np.cumsum(np.nan_to_num(W.dsp.values)) if hs else np.nan
        df["roll"] = W["roll"].values > 0.5
        res[tk] = dict(df=df, tick=tkr, mult=mlr)
    return res


BR, BE = [], []
for _sd in range(10):
    SUR = mboot(_sd, MDAT)
    PR = {tk: prep(tk, d["df"], d["tick"], d["mult"]) for tk, d in SUR.items()}
    cross(PR)
    S = summarise(collect(PR), PR, ci=False); S["seed"] = _sd; BR.append(S)
    E = ep_table(PR)
    rows = [dict(k=f"{p} {t_}", v=int(((E.per == p) & (E.typ == t_)).sum())) for p in PERS for t_ in ("abrupt", "mixed", "gradual")]
    rows += [dict(k=f"all {t_}", v=int((E.typ == t_).sum())) for t_ in ("abrupt", "mixed", "gradual")]
    rows += [dict(k="all J3_median", v=E.J3.median()), dict(k="all f5_mean", v=E.f5.mean()), dict(k="all jump10", v=E.jump10.mean())]
    CT, Bk, Bo, SC = cta_by_type(PR)
    rows += [dict(k="cta book_usd_yr", v=Bk.sum() / 16.83 * SC), dict(k="cta ordinary_usd_yr", v=Bo.sum() / 16.83 * SC), dict(k="cta spans_usd_yr", v=(Bk.sum() - Bo.sum()) / 16.83 * SC)]
    for t_ in ("abrupt", "mixed", "gradual"):
        x = CT[CT.typ == t_]
        rows += [dict(k=f"cta_{t_} aligned", v=x.al.mean()), dict(k=f"cta_{t_} pre20", v=x.pre.mean()), dict(k=f"cta_{t_} dev60", v=x.dev.mean()),
                 dict(k=f"cta_{t_} span", v=x.span.mean()), dict(k=f"cta_{t_} capture", v=x.dev.sum() / x.M.sum())]
    q = pd.DataFrame(rows); q["seed"] = _sd; BE.append(q)
A = pd.concat(BR).groupby(["state", "cell", "out"]).agg(ev_m=("ev", "mean"), ev_s=("ev", "std"), n_m=("n", "mean"), ctl_m=("ctl", "mean")).reset_index()
Cq = pd.concat(BE).groupby("k").v.agg(["mean", "std"])
lines = ["MOVES-001 N2 month-block bootstrap of real days, 10 seeds. EV mean (sd across seeds); PS/PA percentage points, F vol units."]
for (s, cell), g in A.groupby(["state", "cell"], sort=False):
    lines.append(f"{s:6s} {cell:6s} " + " ".join(f"{r.out} {r.ev_m * (100 if r.out in ('PS', 'PA') else 1):+.3f}({r.ev_s * (100 if r.out in ('PS', 'PA') else 1):.3f}) n{r.n_m:.0f}" for r in g.itertuples()))
lines.append("episodes and CTA proxy (mean, sd over seeds):")
for k, r in Cq.iterrows():
    lines.append(f"  {k} {r['mean']:.3f} ({r['std']:.3f})")
MVB_OUT = "\n".join(lines)
save("o_mvboot" + globals().get("MSUF", ""), MVB_OUT)
print(MVB_OUT[:1500])
