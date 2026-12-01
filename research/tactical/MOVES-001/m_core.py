# MOVES-001 core (definitions.md committed at 35987f7 before any outcome). Pure numpy/pandas: the same code runs on the
# research node (real data, month-block bootstrap N2) and locally (random walks with volatility clustering, N1).
# Input per market: dict(df=DataFrame[open, high, low, close, vol, oi, spr, roll], tick, mult). Only result tables leave QC.
import numpy as np, pandas as pd, math
from numpy.lib.stride_tricks import sliding_window_view as _swv

MMK = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
MGRP = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
        "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
MCLS = {t: g for g, L_ in MGRP.items() for t in L_}
PEERS = {t: [u for u in MGRP[MCLS[t]] if u != t] for t in MMK if MCLS[t] != "energy"}
LEAD = {"6E": ("ZN", 1), "6J": ("ZN", 1), "6B": ("ZN", 1), "6A": ("ZN", 1), "ZT": ("CL", -1), "ZF": ("CL", -1), "ZB": ("CL", -1)}
MD0, MD1 = pd.Timestamp("2010-01-01"), pd.Timestamp("2026-10-30")
STATES = ["VOLUP", "VOLDN", "PROPC", "PROPX", "CORRHI", "TSCHG", "VOLEXP", "OIEXP"]
DIRECTIONAL = {"PROPC", "PROPX", "TSCHG"}
OUTS = ["PS", "PA", "F20", "F60"]
PERS = ("10-16", "17-22", "23-26")


def _rq(x, w, q):
    """rolling quantile over the last w values including t (NaN until w finite values)."""
    out = np.full(len(x), np.nan)
    if len(x) < w:
        return out
    W = _swv(x, w)
    with np.errstate(all="ignore"):
        out[w - 1:] = np.nanquantile(W, q, axis=1)
    ok = pd.Series(np.isfinite(x)).rolling(w).sum().values >= w
    return np.where(ok, out, np.nan)


def _rrank(x, w):
    """share of the last w values (including t) strictly below x_t (e1_core vol tercile rule)."""
    out = np.full(len(x), np.nan)
    if len(x) < w:
        return out
    W = _swv(x, w)
    out[w - 1:] = (W < W[:, -1:]).mean(axis=1)
    ok = pd.Series(np.isfinite(x)).rolling(w).sum().values >= w
    return np.where(ok, out, np.nan)


def per_of(dates):
    y = pd.DatetimeIndex(dates).year
    return np.where(y <= 2016, "10-16", np.where(y <= 2022, "17-22", "23-26"))


def prep(tk, df, tick, mult):
    O, H, L, C = (df[c].values.astype(float) for c in ("open", "high", "low", "close")); n = len(C)
    dates = pd.DatetimeIndex(df.index)
    Cs = pd.Series(C); dC = Cs.diff().values
    sd = np.sqrt(pd.Series(dC ** 2).ewm(alpha=1 / 61, adjust=False).mean().values); sd = np.where(sd > 0, sd, np.nan)
    sdp = np.r_[np.nan, sd[:-1]]
    r = dC / sdp
    rz = np.nan_to_num(r)
    cs = np.r_[0.0, np.cumsum(rz)]
    z20 = pd.Series(r).rolling(20).sum().values / math.sqrt(20)
    rv10 = np.sqrt(pd.Series(dC ** 2).rolling(10).mean().values); rv60 = np.sqrt(pd.Series(dC ** 2).rolling(60).mean().values)
    q33 = _rq(rv60, 252, 1 / 3)
    with np.errstate(all="ignore"):
        ratio = rv10 / rv60
    st = {}
    st["VOLUP"] = (rv60 <= q33) & (ratio >= 1.5)
    st["VOLDN"] = ratio <= 2 / 3
    v = df["vol"].values.astype(float) if "vol" in df else np.full(n, np.nan)
    v = np.where(v > 0, v, np.nan)
    m10 = pd.Series(v).rolling(10, min_periods=8).mean().values
    m250 = pd.Series(v).rolling(250, min_periods=200).mean().shift(10).values
    with np.errstate(all="ignore"):
        st["VOLEXP"] = (m10 >= 1.5 * m250) & np.isfinite(m10) & np.isfinite(m250)
    oi = df["oi"].values.astype(float) if "oi" in df else np.full(n, np.nan)
    oi = np.where(oi > 0, oi, np.nan)
    with np.errstate(all="ignore"):
        st["OIEXP"] = (oi / pd.Series(oi).shift(20).values - 1) >= 0.10
    spr = df["spr"].values.astype(float) if "spr" in df else np.full(n, np.nan)
    roll = df["roll"].values.astype(bool) if "roll" in df else np.zeros(n, bool)
    dS20 = spr - pd.Series(spr).shift(20).values
    rw = pd.Series(roll.astype(float)).rolling(20, min_periods=1).sum().values > 0
    dS20 = np.where(rw, np.nan, dS20)
    sdd = pd.Series(dS20).rolling(252, min_periods=120).std().shift(1).values
    with np.errstate(all="ignore"):
        tson = np.abs(dS20) >= 1.5 * sdd
    st["TSCHG"] = tson & np.isfinite(dS20) & np.isfinite(sdd)
    dTS = np.where(st["TSCHG"], np.sign(dS20), 0.0)
    T12 = np.sign(C - Cs.shift(252).values)
    rk = _rrank(sd, 252)
    V = np.where(np.isnan(rk), 0, np.where(rk < 1 / 3, 1, np.where(rk < 2 / 3, 2, 3)))
    E = np.r_[O[1:], np.nan]
    valid = np.isfinite(sd) & np.isfinite(T12) & (T12 != 0) & (V > 0) & np.isfinite(E) & (dates >= MD0) & (dates <= MD1)
    cst = 3 * tick / sd
    idx = np.arange(n)
    F = {}
    for h in (20, 60):
        fc = np.r_[C[h:], [np.nan] * h] - E
        for d in (1, -1):
            F[(h, d)] = np.where(idx + h < n, d * fc / sd - cst, np.nan)
    # ---- episodes (section 1)
    z60 = np.full(n, np.nan)
    z60[: n - 60] = (cs[61:n + 1] - cs[1:n - 59]) / math.sqrt(60)   # sum r_{t+1..t+60}
    q = np.where(np.abs(z60) >= 2, np.sign(z60), 0.0); q[~np.isfinite(z60)] = 0
    q[dates < pd.Timestamp("2009-01-01")] = 0
    eps = []
    for d in (1, -1):
        qi = np.flatnonzero(q == d)
        if len(qi) == 0:
            continue
        a = qi[0]; b = qi[0]
        for i in qi[1:]:
            if i - b <= 20:
                b = i
            else:
                eps.append((a, b, d)); a = b = i
        eps.append((a, b, d))
    rows = []
    for a, b, d in eps:
        w = d * rz[a + 1:a + 61]; M = w.sum()
        b3 = np.convolve(w, np.ones(3), "valid"); j = int(np.argmax(b3)); J3 = b3[j] / M
        typ = "abrupt" if J3 >= 0.5 else ("gradual" if J3 < 0.25 else "mixed")
        rows.append(dict(tk=tk, ts=a, last=b, d=d, date=dates[a], M=M, J3=J3, typ=typ, f5=w[:5].sum() / M, jump10=j < 10,
                         spanend=min(b + 60, n - 1)))
    EP = pd.DataFrame(rows)
    if len(EP):
        EP = EP.sort_values("ts").reset_index(drop=True)
    start = {1: np.zeros(n, bool), -1: np.zeros(n, bool)}
    for e in rows:
        start[e["d"]][e["ts"]] = True
    PS = {}
    for d in (1, -1):
        fw = pd.Series(start[d][::-1].astype(float)).rolling(20, min_periods=1).max().values[::-1]   # any start in t..t+19
        PS[d] = np.where(idx + 19 + 60 < n, fw, np.nan)
    PA = np.where(np.isfinite(PS[1]), np.maximum(PS[1], PS[-1]), np.nan)
    own = np.full(n, -1)                       # earliest episode owning each day of its span
    for k, e in (EP.iterrows() if len(EP) else []):
        s_ = slice(e.ts + 1, e.spanend + 1); free = own[s_] < 0
        tmp = own[s_]; tmp[free] = k; own[s_] = tmp
    # ---- mechanical A2-D blend proxy
    fh = []
    for h in (20, 60, 130, 260):
        fh.append((C - Cs.shift(h).values) / (sd * math.sqrt(h)))
    Fb = np.clip(1.5676 * np.mean(fh, axis=0), -2, 2)
    Fb0 = np.nan_to_num(Fb)
    pos = Fb0 / np.where(np.isfinite(sd), sd, np.inf)
    fee = 2.15 if MCLS.get(tk) == "equity" else 2.47
    cpu = 1.5 * tick + fee / mult
    pnl = np.r_[0.0, Fb0[:-1]] * rz - np.abs(np.diff(pos, prepend=0.0)) * cpu
    pnl[dates < MD0] = 0.0; pnl[dates > MD1] = 0.0
    return dict(tk=tk, n=n, dates=dates, C=C, sd=sd, r=r, z20=z20, st=st, dTS=dTS, T12=T12, V=V, valid=valid, F=F,
                PS=PS, PA=PA, EP=EP, own=own, Fb=Fb, pnl=pnl, tick=tick, mult=mult,
                avail=dict(vol=bool(np.isfinite(v).sum() > 500), oi=bool(np.isfinite(oi).sum() > 500), spr=bool(np.isfinite(spr).sum() > 500)))


def cross(PRE):
    """union-calendar states: PROPC, PROPX (directional) and CORRHI; written back into each market's st and dir arrays."""
    mk = [t for t in MMK if t in PRE]
    UD = pd.DatetimeIndex(sorted(set().union(*[set(PRE[t]["dates"]) for t in mk]))); nU = len(UD)
    POS = {t: UD.get_indexer(PRE[t]["dates"]) for t in mk}
    Z = pd.DataFrame(np.nan, index=range(nU), columns=mk); R = np.zeros((nU, len(mk)))
    for j, t in enumerate(mk):
        Z.iloc[POS[t], j] = PRE[t]["z20"]; R[POS[t], j] = np.nan_to_num(PRE[t]["r"])
    Z = Z.ffill().values
    J = {t: j for j, t in enumerate(mk)}
    for t in mk:
        P = PRE[t]; p = POS[t]; own_z = P["z20"]
        D = np.zeros(P["n"]); on = np.zeros(P["n"], bool)
        if t in PEERS:
            pe = [u for u in PEERS[t] if u in J]
            zp = Z[p][:, [J[u] for u in pe]]
            av = np.isfinite(zp).sum(1); up = (zp >= 1.5).sum(1); dn = (zp <= -1.5).sum(1)
            need = np.where(av >= 3, 2, np.where(av >= 1, 1, 99))
            cu = (up >= need) & (dn == 0); cd = (dn >= need) & (up == 0)
            quiet = np.abs(own_z) < 1
            on = (cu | cd) & quiet; D = np.where(cu, 1.0, np.where(cd, -1.0, 0.0)) * on
        P["st"]["PROPC"] = on; P["dPROPC"] = D
        D2 = np.zeros(P["n"]); on2 = np.zeros(P["n"], bool)
        if t in LEAD and LEAD[t][0] in J:
            u, sg = LEAD[t]; zl = Z[p][:, J[u]]
            on2 = (np.abs(zl) >= 1.5) & (np.abs(own_z) < 1); D2 = np.where(on2, sg * np.sign(zl), 0.0)
        P["st"]["PROPX"] = on2; P["dPROPX"] = D2
    # mean pairwise 60-session correlation of daily r (missing = 0)
    n = nU; w = 60
    S1 = np.vstack([np.zeros(len(mk)), np.cumsum(R, 0)])
    S2 = np.concatenate([np.zeros((1, len(mk), len(mk))), np.cumsum(R[:, :, None] * R[:, None, :], 0)])
    mc = np.full(n, np.nan); iu = np.triu_indices(len(mk), 1)
    for i in range(w, n + 1):
        m1 = (S1[i] - S1[i - w]) / w; m2 = (S2[i] - S2[i - w]) / w
        cov = m2 - np.outer(m1, m1); v = np.diag(cov)
        okp = (v[iu[0]] > 1e-12) & (v[iu[1]] > 1e-12)
        if okp.sum() == 0:
            continue
        cc = cov[iu] / np.sqrt(np.where(v[iu[0]] > 0, v[iu[0]], 1) * np.where(v[iu[1]] > 0, v[iu[1]], 1))
        mc[i - 1] = cc[okp].mean()
    q67 = _rq(mc, 756, 2 / 3)
    hi = (mc >= q67) & np.isfinite(q67)
    for t in mk:
        PRE[t]["st"]["CORRHI"] = hi[POS[t]]
    return dict(UD=UD, mc=mc, hi=hi)


def collect(PRE, states=None):
    """per ON market-day: outcome and pooled matched-control sums (amendment 2 design)."""
    states = states or STATES
    rec = []
    for t, P in PRE.items():
        n = P["n"]; valid = P["valid"]; T12 = P["T12"]; V = P["V"]; dates = P["dates"]
        Y = {("PS", d): P["PS"][d] for d in (1, -1)}
        for d in (1, -1):
            Y[("PA", d)] = P["PA"]; Y[("F20", d)] = P["F"][(20, d)]; Y[("F60", d)] = P["F"][(60, d)]
        mon = pd.DatetimeIndex(dates).to_period("M").astype(str).values; per = per_of(dates)
        for s in states:
            onm = P["st"][s].astype(bool)
            if s in DIRECTIONAL:
                dr = {"PROPC": P.get("dPROPC"), "PROPX": P.get("dPROPX"), "TSCHG": P["dTS"]}[s]
            else:
                dr = T12
            on = onm & valid & (dr != 0)
            if on.sum() == 0:
                continue
            off = (~onm) & valid
            pref = {}
            for k1 in (1, -1):
                for k2 in (1, 2, 3):
                    ix = np.flatnonzero(off & (T12 == k1) & (V == k2))
                    pp = {}
                    for o in OUTS:
                        for d in (1, -1):
                            y = Y[(o, d)][ix]; f = np.isfinite(y)
                            pp[(o, d)] = (np.r_[0.0, np.cumsum(np.where(f, y, 0.0))], np.r_[0, np.cumsum(f)])
                    pref[(k1, k2)] = (ix, pp)
            for i in np.flatnonzero(on):
                ix, pp = pref[(int(T12[i]), int(V[i]))]
                lo = np.searchsorted(ix, i + 6); hi = np.searchsorted(ix, i + 252, "right")
                d = int(dr[i])
                r_ = [s, t, MCLS[t], i, mon[i], per[i], d, int(T12[i])]
                for o in OUTS:
                    a, c = pp[(o, d)]
                    r_ += [Y[(o, d)][i], a[hi] - a[lo], c[hi] - c[lo]]
                rec.append(r_)
    cols = ["state", "tk", "cls", "i", "month", "per", "d", "T12"] + [f"{p}_{o}" for o in OUTS for p in ("e", "s", "n")]
    return pd.DataFrame(rec, columns=cols)


def ev_of(X, o):
    e = X[f"e_{o}"].values; f = np.isfinite(e)
    if f.sum() == 0 or X[f"n_{o}"].values[f].sum() == 0:
        return np.nan, 0, np.nan
    m = e[f].mean(); c = X[f"s_{o}"].values[f].sum() / X[f"n_{o}"].values[f].sum()
    return m - c, int(f.sum()), c


def boot_ci(X, o, reps=2000, seed=20261201):
    e = X[f"e_{o}"].values; f = np.isfinite(e)
    if f.sum() < 10:
        return np.nan, np.nan
    G = pd.DataFrame(dict(m=X.month.values[f], e=e[f], s=X[f"s_{o}"].values[f], n=X[f"n_{o}"].values[f], k=1.0)).groupby("m").sum()
    A = G.values; rng = np.random.default_rng(seed); nm = len(A)
    ix = rng.integers(0, nm, (reps, nm))
    S = A[ix].sum(1)          # columns e, s, n, k
    ev = S[:, 0] / S[:, 3] - S[:, 1] / np.maximum(S[:, 2], 1)
    return np.nanpercentile(ev, 2.5), np.nanpercentile(ev, 97.5)


def summarise(REC, PRE, ci=True):
    """rows: state, cell (all / period / long / short), outcome: n, ON-day years, EV, control rate, CI."""
    yrs = {"all": 16.83, "10-16": 7.0, "17-22": 6.0, "23-26": 3.83}
    out = []
    for s, X in REC.groupby("state"):
        cells = [("all", X)] + [(p, X[X.per == p]) for p in PERS] + [("long", X[X.d > 0]), ("short", X[X.d < 0])]
        for cname, Y in cells:
            for o in OUTS:
                ev, n, c = ev_of(Y, o)
                lo, hi = boot_ci(Y, o) if ci else (np.nan, np.nan)
                out.append(dict(state=s, cell=cname, out=o, n=n, ev=ev, ctl=c, lo=lo, hi=hi,
                                peryr=n / yrs.get(cname, 16.83)))
    return pd.DataFrame(out)


def ep_table(PRE):
    E = pd.concat([P["EP"].assign(per=per_of(P["EP"].date)) for P in PRE.values() if len(P["EP"])], ignore_index=True)
    E = E[(E.date >= MD0) & (E.date <= MD1 - pd.Timedelta(days=90))]
    return E


def cta_by_type(PRE, scale=None):
    """mechanical blend proxy P&L (vol units) by episode type: pre-start 20, development window, span; ordinary days."""
    rows, ordn, allp = [], [], []
    for t, P in PRE.items():
        pnl = P["pnl"]; own = P["own"]; EP = P["EP"]; dates = P["dates"]
        inr = (dates >= MD0) & (dates <= MD1)
        allp.append(pd.Series(pnl[inr], index=dates[inr]))
        ordn.append(pd.Series(np.where(own[inr] < 0, pnl[inr], 0.0), index=dates[inr]))
        for k, e in (EP.iterrows() if len(EP) else []):
            if e.date < MD0 or e.date > MD1 - pd.Timedelta(days=90):
                continue
            a = e.ts
            span = own == k
            rows.append(dict(tk=t, typ=e.typ, d=e.d, per=per_of([e.date])[0], pre=pnl[max(0, a - 19):a + 1].sum(),
                             dev=pnl[a + 1:a + 61].sum(), span=pnl[span].sum(), al=np.sign(np.nan_to_num(P["Fb"][a])) == e.d,
                             fb=np.nan_to_num(P["Fb"][a]) * e.d, first5=pnl[a + 1:a + 6].sum(), M=e.M))
    B = pd.concat(allp, axis=1).sum(1); Bo = pd.concat(ordn, axis=1).sum(1)
    sc = scale if scale is not None else 6325.0 / B.std()
    return pd.DataFrame(rows), B, Bo, sc
