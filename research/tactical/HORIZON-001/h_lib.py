# HORIZON-001 library (definitions.md, committed before outcomes). Pure numpy/pandas: no QC calls, so it runs on the
# research node (exec after wp_load) and locally on synthetic surrogates. No price data is printed or saved.
import numpy as np, pandas as pd, math
SM, SSL = 1.5675936044542167, 1.356577446746488          # harness SCALE_MAIN (20/60/130/260) and SCALE_SLOW (130/260)
HZ = (20, 60, 130, 260)
HD10, HDEND = pd.Timestamp("2010-01-01"), pd.Timestamp("2026-10-30")
NCYC = {"ES": 4, "NQ": 4, "RTY": 4, "NKD": 4, "ZT": 4, "ZF": 4, "ZN": 4, "ZB": 4, "6E": 4, "6J": 4, "6B": 4, "6A": 4,
        "GC": 6, "SI": 5, "HG": 5, "CL": 12, "NG": 12, "ZW": 5, "ZC": 5, "ZS": 5}
HFEE = {"ES": 2.15, "NQ": 2.15, "RTY": 2.15}
HGRP = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
        "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
HMK = [t for L_ in HGRP.values() for t in L_]
HCLS = {t: g for g, L_ in HGRP.items() for t in L_}
UNIT = 1000.0                                             # USD per entry-date daily sd per risk unit
PERS = (("10-16", "2010-01-01", "2016-12-31"), ("17-22", "2017-01-01", "2022-12-31"), ("23-26", "2023-01-01", "2026-10-30"))


def hper(d):
    y = pd.DatetimeIndex(np.atleast_1d(d)).year
    return np.where(y <= 2016, "10-16", np.where(y <= 2022, "17-22", "23-26"))


def feat(df, tick, mult, tk):
    """df: open/high/low/close indexed by normalized date (one row per bar). Returns a dict of arrays."""
    O, H, L, C = (df[c].values.astype(float) for c in ("open", "high", "low", "close")); n = len(C)
    Cs = pd.Series(C); dC = Cs.diff()
    sd = np.sqrt((dC ** 2).ewm(alpha=1 / 61, adjust=False).mean()).values; sd = np.where(sd > 0, sd, np.nan)
    r = (dC / pd.Series(sd).shift(1)).values
    f = {h: (C - Cs.shift(h).values) / (sd * math.sqrt(h)) for h in HZ}
    F = np.clip(SM * (f[20] + f[60] + f[130] + f[260]) / 4.0, -2, 2)
    Fs = np.clip(SSL * (f[130] + f[260]) / 2.0, -2, 2)
    T12 = np.sign(C - Cs.shift(252).values)
    rk = pd.Series(sd).rolling(252).apply(lambda x: np.mean(x < x[-1]), raw=True).values
    V = np.where(np.isnan(rk), 0, np.where(rk < 1 / 3, 1, np.where(rk < 2 / 3, 2, 3)))
    dates = pd.DatetimeIndex(df.index)
    On = np.r_[O[1:], np.nan]
    valid = np.isfinite(sd) & np.isfinite(T12) & (T12 != 0) & (V > 0) & np.isfinite(On) & (dates >= HD10) & (dates <= HDEND)
    fee = HFEE.get(tk, 2.47)
    cps = 1.5 * tick / sd + fee / (mult * sd)              # cost per side per unit of exposure, in vol units of sd_t
    P = dict(tk=tk, n=n, dates=dates, O=O, H=H, L=L, C=C, sd=sd, r=r, f=f, F=F, Fs=Fs, T12=T12, V=V, valid=valid,
             tick=tick, mult=mult, fee=fee, cps=cps, ncyc=NCYC.get(tk, 4))
    pl = {}
    for t in np.flatnonzero(valid):
        pl.setdefault((int(T12[t]), int(V[t])), []).append(t)
    P["pools"] = {k: np.array(v) for k, v in pl.items()}
    return P


def gk(P, t, k, s=1):
    """Gross move from the next open to the close k bars later, in units of sd_t, direction s (t may be an array)."""
    t = np.atleast_1d(np.asarray(t, int)); out = np.full(len(t), np.nan); ok = (t >= 0) & (t + k < P["n"])
    tt = t[ok]; out[ok] = s * (P["C"][tt + k] - P["O"][tt + 1]) / P["sd"][tt]
    return out


def ctl_idx(P, t, ex=None, lo=6, hi=252):
    """ENTRY-001 amendment 2 controls: same market, T12 and vol tercile at the control date, bars t+lo..t+hi."""
    if not (0 <= t < P["n"]) or not np.isfinite(P["T12"][t]) or P["V"][t] == 0:
        return np.array([], int)
    pool = P["pools"].get((int(P["T12"][t]), int(P["V"][t])), np.array([], int))
    pool = pool[(pool >= t + lo) & (pool <= t + hi)]
    if ex is not None and len(pool):
        pool = pool[~ex[pool]]
    return pool


def hexz(n, ts):
    z = np.zeros(n, bool)
    for t in ts:
        if 0 <= t < n:
            z[t:min(n, t + 6)] = True
    return z


def seg(P, X, a, sd0):
    """X: exposures held during bars a..a+len(X)-1 (units of entry risk; last element 0 if exited). Returns gross and
    cost per bar in vol units of sd0 (cost: 1.5 ticks + fee per contract per side, rolls 2 sides at ncyc/252 a session)."""
    m = len(X)
    if m == 0:
        return np.zeros(0), np.zeros(0)
    u = np.arange(a, a + m); Xp = np.r_[0.0, X[:-1]]
    g = (Xp * (P["O"][u] - P["C"][u - 1]) + X * (P["C"][u] - P["O"][u])) / sd0
    c0 = P["cps"][a - 1] * P["sd"][a - 1] / sd0           # cps at the entry decision, re-expressed in sd0 units
    c = np.abs(X - Xp) * c0 + np.abs(X) * 2.0 * c0 * P["ncyc"] / 252.0
    return np.nan_to_num(g), np.nan_to_num(c)


def x_fixed(P, t0, s, tx):
    """Hold s from bar t0+1 through bar tx (exit decided at the close of tx, executed at the open of tx+1)."""
    n = P["n"]; a = t0 + 1
    if a >= n:
        return a, np.zeros(0), True
    if tx + 1 <= n - 1:
        X = np.r_[np.full(tx - t0, float(s)), 0.0]; return a, X, False
    return a, np.full(n - a, float(s)), True


def t_struct(P, t0, s):
    T = P["T12"]; n = P["n"]
    w = np.flatnonzero((T[t0 + 1:] != s)) if t0 + 1 < n else np.array([], int)
    return t0 + 1 + int(w[0]) if len(w) else n + 5


def t_mech(P, t0, s):
    """(a') A2-D lifecycle rule without sizing: young -> exit when sign(F) != s; graduated (age >= 21, progress >= 1 U0,
    persistent) -> exit when sign(Fs) != s."""
    F, Fs, C, n = P["F"], P["Fs"], P["C"], P["n"]; u0 = P["sd"][t0] * math.sqrt(21); grad = False
    for t in range(t0 + 1, n):
        if not grad and t - t0 >= 21 and s * (C[t] - C[t0]) / u0 >= 1:
            grad = True
        if grad:
            if not (np.sign(Fs[t]) == s):
                return t, True
        elif not (np.sign(F[t]) == s):
            return t, False
    return n + 5, grad


def mech_entries(P, start=HD10):
    """Mechanical A2-D-like book on one market (one position at a time, no sizing): when flat, enter in the sign of F;
    a young exit on an opposite F sign flips at the same decision; after a graduated (slow) exit no position that day,
    and a same-direction re-entry needs F to take the opposite sign first (A2-D's new-extreme release is omitted).
    Returns a list of (t0, s, tx)."""
    F, n = P["F"], P["n"]; out = []; t = int(np.searchsorted(P["dates"].values, np.datetime64(start))); block = 0
    while t < n - 1:
        sF = int(np.sign(F[t])) if np.isfinite(F[t]) else 0
        if block and sF == -block:
            block = 0
        if sF != 0 and np.isfinite(P["sd"][t]) and sF != block:
            tx, g = t_mech(P, t, sF); out.append((t, sF, tx))
            if tx >= n:
                break
            if g:
                block = sF; t = tx + 1
            else:
                t = tx
            continue
        t += 1
    return out


def union_cal(FE):
    UD = pd.DatetimeIndex(sorted(set().union(*[set(P["dates"]) for P in FE.values()])))
    for P in FE.values():
        P["U"] = UD.get_indexer(P["dates"])
    return UD


def corr_stack(FE, UD, mk, win=252):
    Z = np.zeros((len(UD), len(mk)))
    for j, tk in enumerate(mk):
        P = FE[tk]; Z[P["U"], j] = np.nan_to_num(P["r"])
    Cs = np.zeros((len(UD), len(mk), len(mk)))
    for i in range(len(UD)):
        if i < 40:
            Cs[i] = np.eye(len(mk)); continue
        W = Z[max(0, i - win + 1):i + 1]
        with np.errstate(all="ignore"):
            Cm = np.corrcoef(W.T)
        Cm = np.where(np.isfinite(Cm), Cm, 0.0); np.fill_diagonal(Cm, 1.0); Cs[i] = Cm
    return Cs


def run_fams(FE, EPS, UD, Cs, mk, fams=("A", "B5", "B20", "B60", "B120", "C", "D", "M"), lim=9.45, buf=0.1, refresh=21,
             with_actual=None):
    """EPS: DataFrame with tk, t0, s (and for A: an exposure path supplier with_actual(i, e) -> (a, X, open)).
    Returns per-family union-daily arrays (gross, cost, abs exposure) in vol units, per-episode results, per market-day
    arrays for window analysis and D diagnostics."""
    nU = len(UD); mi = {tk: j for j, tk in enumerate(mk)}
    res = {f: dict(g=np.zeros(nU), c=np.zeros(nU), x=np.zeros(nU), gm={tk: np.zeros(FE[tk]["n"]) for tk in mk},
                   xm={tk: np.zeros(FE[tk]["n"]) for tk in mk}) for f in fams}
    ep = {f: np.full((len(EPS), 4), np.nan) for f in fams}  # gross vu, cost vu, held bars, open flag
    txc = np.zeros(len(EPS), int)

    def add(f, i, P, a, X, op, sd0):
        g, c = seg(P, X, a, sd0)
        u = np.arange(a, a + len(X))
        R = res[f]; U = P["U"][u]
        np.add.at(R["g"], U, g); np.add.at(R["c"], U, c); np.add.at(R["x"], U, np.abs(X) * P["sd"][u] / sd0)
        np.add.at(R["gm"][P["tk"]], u, g - c); np.add.at(R["xm"][P["tk"]], u, X)
        ep[f][i] = (g.sum(), c.sum(), float((X != 0).sum()), float(op))

    rows = list(EPS.itertuples())
    for i, e in enumerate(rows):
        P = FE[e.tk]; t0, s = int(e.t0), int(e.s); sd0 = P["sd"][t0]
        if not (t0 + 1 < P["n"] and np.isfinite(sd0)):
            continue
        txc[i] = t_struct(P, t0, s)
        for f in fams:
            if f == "A" and with_actual is not None:
                a, X, op = with_actual(i, e)
            elif f[0] == "B":
                a, X, op = x_fixed(P, t0, s, t0 + int(f[1:]))
            elif f == "C":
                a, X, op = x_fixed(P, t0, s, txc[i])
            elif f == "M":
                a, X, op = x_fixed(P, t0, s, t_mech(P, t0, s)[0])
            else:
                continue
            add(f, i, P, a, X, op, sd0)
    dinfo = None
    if "D" in fams:
        Xn = np.zeros((nU, len(mk)))
        for i, e in enumerate(rows):
            P = FE[e.tk]; t0 = int(e.t0)
            if txc[i] == 0:
                continue
            u0 = P["U"][t0]; u1 = P["U"][txc[i]] if txc[i] < P["n"] else nU
            Xn[u0, mi[e.tk]] += e.s
            if u1 < nU:
                Xn[u1, mi[e.tk]] -= e.s
        Xn = np.cumsum(Xn, axis=0)
        sig = np.zeros(nU)
        for i in range(nU):
            ci = (i // refresh) * refresh
            x = Xn[i]; sig[i] = math.sqrt(max(float(x @ Cs[ci] @ x), 0.0))
        gg = np.where(sig > lim, lim / np.maximum(sig, 1e-12), 1.0)
        for i, e in enumerate(rows):
            P = FE[e.tk]; t0, s = int(e.t0), int(e.s); sd0 = P["sd"][t0]
            if txc[i] == 0:
                continue
            n = P["n"]; tx = txc[i]; Xd = []; xh = 0.0
            for t in range(t0, min(tx, n - 1)):
                tg = s * sd0 / P["sd"][t] * gg[P["U"][t]]
                if t == t0 or abs(tg - xh) > buf:
                    xh = tg
                Xd.append(xh)
            op = tx > n - 2
            if not op:
                Xd.append(0.0)
            add("D", i, P, t0 + 1, np.array(Xd), op, sd0)
        dinfo = dict(sig=sig, g=gg, bind=float((sig > lim).mean()), units=Xn)
    return res, ep, txc, dinfo


def month_codes(UD, sel):
    k = pd.DatetimeIndex(UD[sel]).to_period("M"); codes, _ = pd.factorize(k); return codes


def boot_pair(y1, y0, codes, B=2000, seed=20261201):
    """Month-block bootstrap of annual mean difference and Sharpe difference of two daily series."""
    J = codes.max() + 1
    S1, Q1 = np.bincount(codes, y1, J), np.bincount(codes, y1 * y1, J)
    S0, Q0 = np.bincount(codes, y0, J), np.bincount(codes, y0 * y0, J)
    N = np.bincount(codes, minlength=J).astype(float)
    ix = np.random.default_rng(seed).integers(0, J, size=(B, J))
    n = N[ix].sum(1); m1 = S1[ix].sum(1) / n; m0 = S0[ix].sum(1) / n
    v1 = Q1[ix].sum(1) / n - m1 ** 2; v0 = Q0[ix].sum(1) / n - m0 ** 2
    with np.errstate(all="ignore"):
        sh = m1 / np.sqrt(v1) * math.sqrt(252) - m0 / np.sqrt(v0) * math.sqrt(252)
    dm = (m1 - m0) * 252
    return np.nanpercentile(dm, [2.5, 97.5]), np.nanpercentile(sh, [2.5, 97.5])


def sstats(y):
    if len(y) < 20 or np.std(y) == 0:
        return dict(ann=y.sum() / max(len(y), 1) * 252, vol=0.0, sh=np.nan, dd=0.0)
    cum = np.cumsum(y); dd = float((cum - np.maximum.accumulate(np.r_[0.0, cum])[1:]).min())
    return dict(ann=y.mean() * 252, vol=y.std() * math.sqrt(252), sh=y.mean() / y.std() * math.sqrt(252), dd=dd)


def fam_table(res, UD, fams, base="A", unit=UNIT, label=""):
    out = []
    for pn, a, b in PERS + (("all", "2010-01-01", "2026-10-30"),):
        sel = (UD >= a) & (UD <= b); codes = month_codes(UD, sel); yrs = sel.sum() / 252.0
        y0 = (res[base]["g"] - res[base]["c"])[sel] * unit if base in res else None
        for f in fams:
            R = res[f]; y = (R["g"] - R["c"])[sel] * unit; st = sstats(y)
            us = R["x"][sel].sum() / yrs
            line = (f"{label}{pn:5s} {f:5s} net {st['ann'] / 1e3:+8,.0f}k/yr gross {R['g'][sel].sum() * unit / yrs / 1e3:+8,.0f}k cost {R['c'][sel].sum() * unit / yrs / 1e3:6,.0f}k"
                    f" | unit-sessions/yr {us:7,.0f} net/1000us {st['ann'] / max(us, 1e-9) * 1000 / 1e3:+6.1f}k | vol {st['vol'] / 1e3:6,.0f}k Sharpe {st['sh']:+.2f} maxDD {st['dd'] / 1e3:+8,.0f}k")
            if y0 is not None and f != base:
                (dlo, dhi), (slo, shi) = boot_pair(y, y0, codes)
                s0 = sstats(y0)
                line += (f" | vs {base}: dP&L {(st['ann'] - s0['ann']) / 1e3:+,.0f}k [{dlo / 1e3:+,.0f},{dhi / 1e3:+,.0f}]{'*' if dlo > 0 or dhi < 0 else ''}"
                         f" dSharpe {st['sh'] - s0['sh']:+.2f} [{slo:+.2f},{shi:+.2f}]{'*' if slo > 0 or shi < 0 else ''}")
            out.append(line)
    return out


def evb_pooled(vals, csum, cn, dates, B=2000, seed=20261201):
    """ENTRY-001 estimator: mean event value minus pooled control mean, month-block interval over event dates."""
    vals, csum, cn = (np.asarray(x, float) for x in (vals, csum, cn)); ok = np.isfinite(vals) & (cn > 0)
    if ok.sum() < 5:
        return np.nan, np.nan, np.nan
    vals, csum, cn = vals[ok], csum[ok], cn[ok]
    codes, _ = pd.factorize(pd.DatetimeIndex(np.asarray(dates)[ok]).to_period("M")); J = codes.max() + 1
    Se, Ne = np.bincount(codes, vals, J), np.bincount(codes, minlength=J).astype(float)
    Sc, Nc = np.bincount(codes, csum, J), np.bincount(codes, cn, J)
    mu = Se.sum() / Ne.sum() - Sc.sum() / Nc.sum()
    ix = np.random.default_rng(seed).integers(0, J, size=(B, J))
    with np.errstate(all="ignore"):
        bs = Se[ix].sum(1) / Ne[ix].sum(1) - Sc[ix].sum(1) / Nc[ix].sum(1)
    return mu, np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5)


def fmt_ci(t, d=2):
    mu, lo, hi = t
    if not np.isfinite(mu):
        return "na"
    f = "{:+.%df}" % d
    return f.format(mu) + "[" + f.format(lo) + "," + f.format(hi) + "]" + ("*" if lo > 0 or hi < 0 else "")


def mblock(vals, dates, B=2000, seed=20261201):
    vals = np.asarray(vals, float); ok = np.isfinite(vals)
    if ok.sum() < 5:
        return np.nan, np.nan, np.nan
    codes, _ = pd.factorize(pd.DatetimeIndex(np.asarray(dates)[ok]).to_period("M")); J = codes.max() + 1
    S, N = np.bincount(codes, vals[ok], J), np.bincount(codes, minlength=J).astype(float)
    ix = np.random.default_rng(seed).integers(0, J, size=(B, J))
    bs = S[ix].sum(1) / N[ix].sum(1)
    return S.sum() / N.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def baseline_horizons(FE, sigs=("f20", "f60", "f130", "f260", "F", "Fs", "T12"), ks=(1, 5, 20, 60, 120)):
    out = ["predictive horizon by signal (direction = sign of signal at the close; next-open entry; net of 3 ticks; vol units; month-block 95%; (10-16/17-22/23-26 means)):"]
    pre = {tk: (np.flatnonzero(P["valid"]), P) for tk, P in FE.items()}
    for sg in sigs:
        cells = []
        for k in ks:
            V_, D_ = [], []
            for tk, (t, P) in pre.items():
                x = P["f"][int(sg[1:])][t] if sg[0] == "f" else P[sg][t]
                d = np.sign(x); v = d * gk(P, t, k) - 3 * P["tick"] / P["sd"][t]; v[d == 0] = np.nan
                V_.append(v); D_.append(P["dates"][t].values)
            v = np.concatenate(V_); dd = np.concatenate(D_); pr = hper(dd)
            cells.append(f"F{k} {fmt_ci(mblock(v, dd))} (" + "/".join(f"{np.nanmean(v[pr == p]):+.2f}" for p in ("10-16", "17-22", "23-26")) + ")")
        out.append(f"  {sg:4s} " + " | ".join(cells))
    return out
