# HORIZON-001 method checks (definitions.md, Question 4). Needs h_lib.py globals.
# S1 synthetic random walks (no market data; local), S2 month-block bootstrap of real daily increments (research node),
# S3 the same mechanical machinery on real data. Mechanical entries = every new F sign of the mechanical A2-D-like book;
# families M (a', the reference), B5..B120, C, D. Reported gross and net: family minus M annual P&L and Sharpe with
# month-block intervals, plus the exit value (post-exit move minus pooled same-environment control) of M's exits.
import numpy as np, pandas as pd, math

NFAMS = ("M", "B5", "B20", "B60", "B120", "C", "D")


def synth(seed, mk=None):
    mk = mk or HMK
    rng = np.random.default_rng(5000 + seed); idx = pd.bdate_range("2008-01-01", "2026-10-30"); n = len(idx)
    zc = {g: rng.standard_t(4, n) / math.sqrt(2) for g in HGRP}
    out = {}
    for tk in mk:
        z = math.sqrt(0.3) * zc[HCLS[tk]] + math.sqrt(0.7) * rng.standard_t(4, n) / math.sqrt(2)
        h = np.empty(n); e = np.empty(n); h[0] = 1.0
        for i in range(n):
            if i:
                h[i] = 0.02 + 0.08 * e[i - 1] ** 2 + 0.90 * h[i - 1]
            e[i] = math.sqrt(h[i]) * z[i]
        c = 1000 + np.cumsum(e); o = np.r_[c[0], c[:-1]] + 0.2 * np.sqrt(h) * rng.standard_normal(n)
        hi = np.maximum(o, c) + 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n)); lo = np.minimum(o, c) - 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n))
        out[tk] = dict(df=pd.DataFrame(dict(open=o, high=hi, low=lo, close=c), index=idx), tick=0.02, mult=2000.0)
    return out


def boot(seed, EDAT, MULT):
    """Calendar-month blocks of real per-bar increments (O-Cprev, H-O, L-O, C-O in units of the previous sd), the same
    months for every market; prices rebuilt with the surrogate's own recursive sd; tick and multiplier rescaled so that
    cost per sd matches the market's median."""
    rng = np.random.default_rng(7000 + seed)
    inc, ref = {}, {}
    for tk, d in EDAT.items():
        df = d["df"]; C = df.close.values; dC = np.diff(C, prepend=np.nan)
        sd = np.sqrt(pd.Series(dC ** 2).ewm(alpha=1 / 61, adjust=False).mean().values); sp = np.r_[np.nan, sd[:-1]]
        X = np.c_[(df.open.values - np.r_[np.nan, C[:-1]]) / sp, (df.high.values - df.open.values) / sp,
                  (df.low.values - df.open.values) / sp, (C - df.open.values) / sp]
        ok = np.isfinite(X).all(1) & (np.arange(len(C)) > 60)
        inc[tk] = pd.DataFrame(X[ok], index=df.index[ok], columns=["g", "h", "l", "c"])
        med = np.nanmedian(sd[60:]); ref[tk] = (d["tick"] / med, MULT[tk] * med)
    UDr = pd.DatetimeIndex(sorted(set().union(*[set(v.index) for v in inc.values()])))
    months = UDr.to_period("M"); um = months.unique()
    pick = um[rng.integers(0, len(um), len(um))]
    seqU = [UDr[months == p] for p in pick]
    newdates = pd.bdate_range("2008-01-01", periods=sum(len(x) for x in seqU))
    newmap, j = [], 0
    for blk in seqU:
        newmap.append(pd.Series(newdates[j:j + len(blk)], index=blk)); j += len(blk)
    res = {}
    for tk, v in inc.items():
        parts = []
        for blk, nm in zip(seqU, newmap):
            vv = v.loc[v.index.isin(blk)]
            if len(vv):
                parts.append(pd.DataFrame(vv.values, index=nm.loc[vv.index].values, columns=v.columns))
        W = pd.concat(parts)
        n = len(W); C = np.empty(n); O = np.empty(n); H = np.empty(n); L = np.empty(n); sd = 1.0; cp = 1000.0; var = 1.0
        g, hh, ll, cc = (W[c_].values for c_ in ("g", "h", "l", "c"))
        for i in range(n):
            O[i] = cp + g[i] * sd; H[i] = O[i] + hh[i] * sd; L[i] = O[i] + ll[i] * sd; C[i] = O[i] + cc[i] * sd
            d_ = C[i] - cp; var = (1 - 1 / 61) * var + d_ * d_ / 61; sd = math.sqrt(var); cp = C[i]
        tk_ratio, mult_x = ref[tk]
        res[tk] = dict(df=pd.DataFrame(dict(open=O, high=H, low=L, close=C), index=pd.DatetimeIndex(W.index)), tick=tk_ratio * 1.0, mult=mult_x / 1.0)
    return res


def run_null(D, label, seed_line=True, ev=True):
    FE = {tk: feat(d["df"], d["tick"], d["mult"], tk) for tk, d in D.items()}
    mk = [tk for tk in HMK if tk in FE]
    UD = union_cal(FE); Cs = corr_stack(FE, UD, mk)
    rows = []
    for tk in mk:
        for t0, s, tx in mech_entries(FE[tk]):
            rows.append(dict(tk=tk, t0=t0, s=s, tx=tx, d0=FE[tk]["dates"][t0]))
    EPS = pd.DataFrame(rows)
    res, epr, txc, dinfo = run_fams(FE, EPS, UD, Cs, mk, fams=NFAMS)
    sel = (UD >= "2010-01-01") & (UD <= "2026-10-30"); codes = month_codes(UD, sel)
    out = {}
    for f in NFAMS[1:]:
        for kind in ("gross", "net"):
            y1 = (res[f]["g"] - (res[f]["c"] if kind == "net" else 0))[sel] * UNIT
            y0 = (res["M"]["g"] - (res["M"]["c"] if kind == "net" else 0))[sel] * UNIT
            (dlo, dhi), (slo, shi) = boot_pair(y1, y0, codes)
            s1, s0 = sstats(y1), sstats(y0)
            out[(f, kind)] = dict(dp=s1["ann"] - s0["ann"], dlo=dlo, dhi=dhi, ds=s1["sh"] - s0["sh"], slo=slo, shi=shi, sh=s1["sh"], sh0=s0["sh"])
    evs = {}
    if ev:
        ex = EPS[EPS.tx < np.array([FE[t]["n"] for t in EPS.tk]) - 61]
        for k in (20, 60):
            vals, cs_, cn_, dd, sm, gr, lf = [], [], [], [], [], [], []
            for (tk, s), g in ex.groupby(["tk", "s"]):
                P = FE[tk]; z = hexz(P["n"], g.tx.values)
                for t0, t1 in zip(g.t0.values, g.tx.values):
                    vals.append(gk(P, t1, k, s)[0]); cx = ctl_idx(P, int(t1), z); vv = s * gk(P, cx, k) if len(cx) else np.array([])
                    cs_.append(np.nansum(vv)); cn_.append(np.isfinite(vv).sum()); dd.append(P["dates"][int(t1)]); sm.append(P["T12"][int(t1)] == s)
                    gr.append(t_mech(P, int(t0), s)[1]); lf.append(t1 - t0)
            vals, cs_, cn_, dd, sm, gr, lf = (np.array(x) for x in (vals, cs_, cn_, dd, sm, gr, lf))
            evs[k] = evb_pooled(vals, cs_, cn_, dd)
            for nm, m_ in (("same", sm), ("flip", ~sm), ("grad", gr), ("young", ~gr), ("life<=5", lf <= 5), ("life>60", lf > 60)):
                evs[(k, nm)] = evb_pooled(vals[m_], cs_[m_], cn_[m_], dd[m_])
    return out, evs, len(EPS), dinfo["bind"]


def null_report(results, label):
    o = [f"== {label}: {len(results)} surrogates; mechanical entries per surrogate {np.mean([r[2] for r in results]):,.0f}; D limit binds {np.mean([r[3] for r in results]):.0%} of days"]
    for kind in ("gross", "net"):
        for f in NFAMS[1:]:
            v = [r[0][(f, kind)] for r in results]
            ndp = sum(1 for x in v if x["dlo"] > 0 or x["dhi"] < 0); nds = sum(1 for x in v if x["slo"] > 0 or x["shi"] < 0)
            o.append(f"  {kind:5s} {f:5s} minus M: dP&L mean {np.mean([x['dp'] for x in v]) / 1e3:+7,.1f}k/yr (sd across seeds {np.std([x['dp'] for x in v]) / 1e3:5,.1f}k), CI excl 0 in {ndp}/{len(v)}"
                     f" | dSharpe mean {np.mean([x['ds'] for x in v]):+.3f} (sd {np.std([x['ds'] for x in v]):.3f}), CI excl 0 in {nds}/{len(v)} | family Sharpe mean {np.mean([x['sh'] for x in v]):+.3f}, M {np.mean([x['sh0'] for x in v]):+.3f}")
    for k in [20, 60] + [(h, nm) for nm in ("same", "flip", "grad", "young", "life<=5", "life>60") for h in (20, 60)]:
        v = [r[1][k] for r in results if k in r[1]]
        if v:
            o.append(f"  M exit value EV{k} : mean {np.mean([x[0] for x in v]):+.3f} (sd {np.std([x[0] for x in v]):.3f}); intervals excluding 0: {sum(1 for x in v if x[1] > 0 or x[2] < 0)}/{len(v)}")
    return o
