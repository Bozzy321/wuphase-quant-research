# AS-001 stage 1 (research node, exploratory, risk units; registration.md plus mandate 2026-11-30d clarifications 1-6).
# Needs wp_load.py globals (P2, SIG). 20 discovery markets, statistics from 2011-07-01, cost 0.02 per unit of risk turnover.
# Direction: sign(BLEND20-260) (main) and the 12-month monthly sign (slow variant, arms only). Positions in risk units:
# a market's P&L = x * r, r = price change per unit of lagged EWMA sigma. Ex-ante risk from the trailing 63-session
# realised covariance of r known at the close of t (positions set at t earn r[t+1]). TGT = 10% a year ex ante.
# Two risk modes (clarification 1):
#  MATCHED: every arm's final book is rescaled each day to TGT ex ante (continuously matched portfolio risk).
#  BUDGET: equal starting budgets, no final rescale, aggregate risk may fall. u = TGT / risk(d) is the symmetric book's
#   per-market scale. A0 = u d. A1 = u max(d,0). A2 = long sleeve scaled alone to 0.8 TGT plus short sleeve scaled alone
#   to 0.2 TGT (standalone sleeve budgets, clarification 2). A3 = u max(d,0) plus equity-index shorts scaled alone to
#   0.2 TGT, active only when the long book's ex-ante risk exceeds 0.5 TGT. A4 = A1 with long risk halved while the
#   equity-index slow direction (mean 250-session sum of r over ES, NQ, RTY, NKD) is down (released risk is cash).
#  In MATCHED mode A1, A4 and the P1 policy are relevered by construction; that is reported, not hidden.
# Profit policies on A0 and A2 (BLEND direction): episode = run of constant direction per market; progress = cumulative
#  d x r since the episode start (entry-vol units, point in time). P0 uncapped. P1 one third off once progress >= 3
#  (sticky in the episode), core kept. P2 halve after a giveback of 2 from the episode peak, exit after 4 (sticky).
#  P3 = P1 with released risk redistributed to the uncut open positions (scale factor f in [1, 2] restoring the uncut
#  book's ex-ante risk). P4 = P1 with released risk held as cash (scales computed on the uncut book, never rescaled).
#  P1 is run in MATCHED mode (released risk redeployed by vol targeting); P1 in BUDGET mode is identical to P4.
# Fixed numbers from the registration (80/20, 1/3 at 3 units, 2 and 4 units, 0.5 TGT, 20%); nothing searched.
TGT, CST, NW = 0.10, 0.02, 63
TK = list(P2.keys()); NM = len(TK); EQI = [TK.index(t) for t in ("ES", "NQ", "RTY", "NKD")]
IDX = sorted(set().union(*[P2[t].index for t in TK])); IDX = pd.DatetimeIndex(IDX)
RR = pd.DataFrame({t: SIG[t][0] for t in TK}).reindex(IDX).fillna(0.0)
AV = pd.DataFrame({t: P2[t] for t in TK}).reindex(IDX).ffill().notna()
DB = pd.DataFrame({t: np.sign(SIG[t][1]["BLEND20-260"]) for t in TK}).reindex(IDX).ffill().fillna(0.0) * AV
D12 = pd.DataFrame({t: np.sign(SIG[t][1]["TS12m-monthly"]) for t in TK}).reindex(IDX).ffill().fillna(0.0) * AV
EQS = RR.iloc[:, EQI].rolling(250).sum().where(AV.iloc[:, EQI]).mean(axis=1)
Rv = RR.values; T = len(IDX); s0 = IDX.searchsorted(S0); A = 252.0
COV = np.full((T, NM, NM), np.nan)
for t in range(NW - 1, T): COV[t] = np.cov(Rv[t - NW + 1:t + 1].T)
def rk(w, t): v = float(w @ COV[t] @ w); return math.sqrt(max(v, 0.0) * A)
def sc(w, t, tg):
    r_ = rk(w, t); return w * (tg / r_) if r_ > 1e-12 else w * 0.0
def episodes(D):
    """per market progress, peak and sticky multipliers for P1 and P2; episode ids"""
    Dv = D.values; m1 = np.ones((T, NM)); m2 = np.ones((T, NM)); eid = np.zeros((T, NM), dtype=int)
    for j in range(NM):
        prog = peak = 0.0; c1 = 1.0; c2 = 1.0; e = 0
        for t in range(1, T):
            if Dv[t, j] != Dv[t - 1, j]: prog = peak = 0.0; c1 = c2 = 1.0; e += 1
            else: prog += Dv[t, j] * Rv[t, j]
            peak = max(peak, prog)
            if prog >= 3: c1 = 2 / 3
            if peak - prog >= 4: c2 = 0.0
            elif peak - prog >= 2 and c2 > 0.5: c2 = 0.5
            m1[t, j] = c1; m2[t, j] = c2; eid[t, j] = e
    return m1, m2, eid
def build(D, pol=False):
    Dv = D.values; m1, m2, eid = episodes(D) if pol else (None, None, None)
    X = {}; keys = ["A0", "A1", "A2", "A3", "A4"]
    for k in keys:
        for md in ("B", "M"): X[(k, md)] = np.zeros((T, NM))
    if pol:
        for k in ("A0", "A2"):
            for p in ("P1M", "P2B", "P2M", "P3", "P4"): X[(k, p)] = np.zeros((T, NM))
    SL = {k: np.zeros((T, NM)) for k in ("A0L", "A2L", "A2S", "A3L", "A3P")}
    for t in range(NW - 1, T):
        d = Dv[t]; L = np.maximum(d, 0); S = np.minimum(d, 0)
        rd = rk(d, t)
        if rd < 1e-12: continue
        u = TGT / rd
        b = {"A0": u * d, "A1": u * L, "A4": u * L * (0.5 if EQS.iloc[t] < 0 else 1.0)}
        xl, xs = sc(L, t, 0.8 * TGT), sc(S, t, 0.2 * TGT); b["A2"] = xl + xs
        P = np.zeros(NM); P[EQI] = S[EQI]
        xp = sc(P, t, 0.2 * TGT) if (rk(u * L, t) > 0.5 * TGT and P.any()) else np.zeros(NM); b["A3"] = u * L + xp
        for k in keys:
            X[(k, "B")][t] = b[k]; X[(k, "M")][t] = sc(b[k], t, TGT)
        SL["A0L"][t] = u * np.where(d > 0, d, 0); SL["A2L"][t] = xl; SL["A2S"][t] = xs; SL["A3L"][t] = u * L; SL["A3P"][t] = xp
        if pol:
            for k, base, parts in (("A0", u * d, None), ("A2", None, (xl, xs))):
                full = base if parts is None else parts[0] + parts[1]
                c1 = full * m1[t]; c2 = full * m2[t]
                X[(k, "P4")][t] = c1; X[(k, "P1M")][t] = sc(c1, t, TGT); X[(k, "P2B")][t] = c2; X[(k, "P2M")][t] = sc(c2, t, TGT)
                a = full * (m1[t] < 1) * m1[t]; bb = full * (m1[t] >= 1); tr = rk(full, t) ** 2 / A
                qa, qb_, qab = a @ COV[t] @ a, bb @ COV[t] @ bb, a @ COV[t] @ bb
                f = 1.0
                if qb_ > 1e-15:
                    disc = qab ** 2 - qb_ * (qa - tr)
                    if disc >= 0: f = min(2.0, max(1.0, (-qab + math.sqrt(disc)) / qb_))
                X[(k, "P3")][t] = a + f * bb
    return X, SL, eid
def series(x):
    g = (np.vstack([np.zeros(NM), x[:-1]]) * Rv).sum(axis=1); c = CST * np.abs(np.diff(x, axis=0, prepend=np.zeros((1, NM)))).sum(axis=1)
    return pd.Series(g - c, index=IDX).iloc[s0:], pd.Series(np.abs(np.diff(x, axis=0, prepend=np.zeros((1, NM)))).sum(axis=1), index=IDX).iloc[s0:]
def comp(r): return float(np.prod(1 + r) - 1)
def stats(r):
    eq = (1 + r).cumprod(); dd = eq / eq.cummax() - 1; n = len(r); cagr = eq.iloc[-1] ** (A / n) - 1
    uw = (dd < 0).astype(int); runs = uw.groupby((uw != uw.shift()).cumsum()).cumsum().max()
    mo = r.groupby([r.index.year, r.index.month]).apply(comp); qu = r.groupby([r.index.year, r.index.quarter]).apply(comp)
    lr = np.log1p(r); r3 = np.expm1(lr.rolling(756).sum() * A / 756); r5 = np.expm1(lr.rolling(1260).sum() * A / 1260)
    return dict(cagr=cagr, dd=dd.min(), cal=cagr / abs(dd.min()) if dd.min() < 0 else np.nan, vol=r.std() * math.sqrt(A),
                dvol=np.minimum(r, 0).std() * math.sqrt(A), uw=int(runs), wm=mo.min(), wq=qu.min(), r3min=r3.min(), r3med=r3.median(),
                r5min=r5.min(), r5med=r5.median(), sr=r.mean() / r.std() * math.sqrt(A),
                c1122=comp(r.loc[:"2022"]) , c2326=comp(r.loc["2023":]))
CR = (("2011-07", "2011-10"), ("2020-02", "2020-04"), ("2022-01", "2022-12"), ("2023-01", "2026-10"))
def line(name, r, to):
    s = stats(r)
    return (f"{name:10s} CAGR {s['cagr']:+6.2%} vol {s['vol']:5.1%} SR {s['sr']:+.2f} maxDD {s['dd']:+6.1%} Calmar {s['cal']:+.2f} dvol {s['dvol']:5.1%} "
            f"UW {s['uw']:4d} wm {s['wm']:+5.1%} wq {s['wq']:+5.1%} r3 min/med {s['r3min']:+5.1%}/{s['r3med']:+5.1%} r5 {s['r5min']:+5.1%}/{s['r5med']:+5.1%} "
            f"| 11-22 {s['c1122']:+6.1%} 23-26 {s['c2326']:+6.1%} | crises " + " ".join(f"{comp(r.loc[a:b]):+.1%}" for a, b in CR) + f" | TO {to.mean():.4f}")
def lev_to_dd(r, target):
    lo, hi = 0.05, 5.0
    for _ in range(40):
        m = (lo + hi) / 2; e = (1 + m * r).cumprod(); dd = (e / e.cummax() - 1).min()
        if dd < target: hi = m
        else: lo = m
    return (lo + hi) / 2
out = []
RES = {}
for dname, D, pol in (("BLEND", DB, True), ("TS12m", D12, False)):
    X, SL, eid = build(D, pol)
    out.append(f"== {dname} direction: arms (B = equal starting budgets, risk may fall; M = matched ex-ante risk {TGT:.0%}) ==")
    for key, x in X.items():
        r, to = series(x); RES[(dname,) + key] = (r, x)
        out.append(line(f"{key[0]}-{key[1]}", r, to))
    # sleeve risk contributions and short-sleeve behaviour (budget mode)
    out.append(f"-- {dname}: sleeve budgets vs actual share of ex-ante portfolio variance (time average), budget mode --")
    for arm, parts in (("A0", ("A0L",)), ("A2", ("A2L", "A2S")), ("A3", ("A3L", "A3P"))):
        x = X[(arm, "B")]; shares = []
        for p in parts:
            num, den = 0.0, 0.0; cnt = 0
            for t in range(max(s0, NW), T, 5):
                v = x[t] @ COV[t] @ x[t]
                if v > 0: shares.append((p, (SL[p][t] @ COV[t] @ x[t]) / v))
        sh = pd.DataFrame(shares, columns=["p", "s"]).groupby("p").s.mean()
        out.append(f"  {arm}: " + " ".join(f"{p} {v:+.2f}" for p, v in sh.items()) + f" | realised vol {RES[(dname, arm, 'B')][0].std() * math.sqrt(A):.1%}")
    rl, _ = series(SL["A0L"]); mo_l = rl.groupby([rl.index.year, rl.index.month]).apply(comp); worst = mo_l[mo_l <= mo_l.quantile(0.05)].index
    for arm, sname in (("A0", None), ("A2", "A2S"), ("A3", "A3P")):
        xs_ = X[(arm, "B")] - SL["A0L"] if sname is None else SL[sname]
        rs_, _ = series(xs_); ms = rs_.groupby([rs_.index.year, rs_.index.month]).apply(comp)
        out.append(f"  short sleeve of {arm}: total {comp(rs_):+.1%} (11-22 {comp(rs_.loc[:'2022']):+.1%}, 23-26 {comp(rs_.loc['2023':]):+.1%}); in the long sleeve's worst 5% months ({len(worst)}) sum {ms.reindex(worst).sum():+.1%}, long sleeve {mo_l.reindex(worst).sum():+.1%}")
    out.append(f"-- {dname}: key comparison, A1 (budget) relevered to each arm's realised max drawdown (full-sample, descriptive) --")
    r1 = RES[(dname, "A1", "B")][0]
    for arm in ("A0", "A2", "A3", "A4"):
        ra = RES[(dname, arm, "B")][0]; dd_a = stats(ra)["dd"]; lam = lev_to_dd(r1, dd_a); s1 = stats(lam * r1); sa = stats(ra)
        out.append(f"  {arm}-B CAGR {sa['cagr']:+.2%} at maxDD {dd_a:+.1%} vs A1 x{lam:.2f} CAGR {s1['cagr']:+.2%} (11-22 {s1['c1122']:+.1%} vs {sa['c1122']:+.1%}; 23-26 {s1['c2326']:+.1%} vs {sa['c2326']:+.1%})")
    if pol:
        out.append("-- BLEND profit policies: winner retention on the common reference population (top 5% of A0-P0 budget-mode episodes) --")
        def ep_pnl(x):
            pn = np.vstack([np.zeros(NM), x[:-1]]) * Rv - CST * np.abs(np.diff(x, axis=0, prepend=np.zeros((1, NM))))
            pn = pn[s0:]; ee = np.vstack([eid[:1], eid[:-1]])[s0:]
            dfp = pd.DataFrame({"j": np.repeat(np.arange(NM)[None, :], len(pn), 0).ravel(), "e": ee.ravel(), "p": pn.ravel()})
            g = dfp.groupby(["j", "e"]).p
            return g.sum(), g.apply(lambda s: max(0.0, s.cumsum().max()))
        ref, refm = ep_pnl(X[("A0", "B")]); top = ref[ref >= ref.quantile(0.95)].index
        for arm in ("A0", "A2"):
            base = X[(arm, "B")] if arm == "A0" else X[("A2", "B")]
            for p in ("B", "P1M", "P2B", "P2M", "P3", "P4"):
                x = X[(arm, p)]; e_, mfe = ep_pnl(x); vol = series(x)[0].std()
                bvol = series(X[("A0", "B")])[0].std()
                out.append(f"  {arm}-{p:3s} top-5% P&L retained {e_.reindex(top).sum() / ref.reindex(top).sum():.2f} (per unit vol {e_.reindex(top).sum() / vol / (ref.reindex(top).sum() / bvol):.2f})"
                           f" | capture of own MFE on those {e_.reindex(top).sum() / mfe.reindex(top).sum():.2f} | giveback {(mfe.reindex(top) - e_.reindex(top)).sum():.3f}"
                           f" | all other episodes {e_.drop(top, errors='ignore').sum():+.3f} (A0-P0 {ref.drop(top).sum():+.3f})")
AS001_OUT = "\n".join(out)
print(AS001_OUT)
