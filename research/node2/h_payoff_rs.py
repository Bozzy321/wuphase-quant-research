# H-PAYOFF-001 part 2 (exploratory, research node): point-in-time risk-scaled comparison of FULL, FIX13, FIX23, PROBE.
# SIMPLIFIED BLEND-SIGN MODEL, NOT the A2-D lifecycle: direction d = sign(BLEND20-260) per market, episode = run of
# constant d, sizes as in cell22 (FULL 1; FIX13 1/3; FIX23 2/3; PROBE 1/3 below 1 vol unit of episode progress, 2/3 below
# 2, then 1, never reduced within the episode). Fixed fractions from cell22; no threshold search.
# Point-in-time scaling: one portfolio scalar per arm, k[t] = TGT / (std of the arm's unscaled gross daily portfolio return
# over the 63 sessions ending at t), applied to every position set at the close of t (earns r[t+1]); so it only uses
# information available at the close of t. TGT = 5.0 annualised risk units is a units choice (Sharpe, ratios and
# comparisons across arms do not depend on it). Costs 0.02 per unit of |change| of the SCALED position, so the extra
# trading caused by the scalar is charged. Statistics from S0 = 2011-07-01.
# Episode attribution: day t+1 P&L and the cost of the change made at t belong to the episode that is live at t.
# Reference populations come from the FULL arm (common across arms): unsuccessful = FULL episode net P&L < 0; winners =
# top 5% of FULL episodes by net P&L. Abrupt repricing = a market day with |r| >= 4 (fixed rule): P&L on that day and over
# the next 20 sessions in that market. AQR fixed episodes inside the sample: 2011-07..10, 2020-02..04, 2022, 2023-01..26.
TGT, C, L63 = 5.0, 0.02, 63
def arm_positions(rule):
    X, R, E = {}, {}, {}
    for tk, (r, sig) in SIG.items():
        d = np.sign(sig["BLEND20-260"].fillna(0.0)).values; rv = r.fillna(0.0).values
        x = np.zeros(len(rv)); e = np.zeros(len(rv), dtype=int); prog = 0.0; lvl = 0.0; eid = 0
        for i in range(1, len(rv)):
            if d[i] != d[i - 1]:
                prog, lvl = 0.0, 0.0; eid += 1
            else:
                prog += d[i] * rv[i]
            if rule == "FULL": lvl = 1.0
            elif rule == "FIX13": lvl = 1 / 3
            elif rule == "FIX23": lvl = 2 / 3
            else: lvl = max(lvl, 1 / 3 if prog < 1 else (2 / 3 if prog < 2 else 1.0))
            x[i] = d[i] * lvl; e[i] = eid
        X[tk] = pd.Series(x, index=r.index); R[tk] = r.fillna(0.0); E[tk] = pd.Series(e, index=r.index)
    # union calendar: a market's position is carried (not zeroed) over dates on which it has no bar; r is 0 there
    X = pd.DataFrame(X).ffill().fillna(0.0); R = pd.DataFrame(R).reindex(X.index).fillna(0.0); E = pd.DataFrame(E).reindex(X.index).ffill()
    return X, R, E
N = len(SIG)
def scaled(X, R):
    g0 = (X.shift(1) * R).sum(axis=1) / N                      # unscaled gross portfolio return (equal-risk average)
    vol = g0.rolling(L63).std() * math.sqrt(252)               # known at the close of t
    k = (TGT / vol).replace([np.inf, -np.inf], np.nan)
    Xs = X.mul(k, axis=0).fillna(0.0)
    GG = Xs.shift(1) * R; T = Xs.diff().abs().fillna(0.0)
    NET = GG - C * T                                            # per market, per day
    return Xs, GG, T, NET, k
def sr(x): return x.mean() / x.std() * math.sqrt(252) if x.std() > 0 else float("nan")
res, out = {}, []
for rule in ("FULL", "FIX13", "FIX23", "PROBE"):
    X, R, E = arm_positions(rule)
    for lab, (Xa, GG, T, NET, k) in (("raw", (X, X.shift(1) * R, X.diff().abs().fillna(0.0), X.shift(1) * R - C * X.diff().abs().fillna(0.0), None)),
                                     ("pit", scaled(X, R))):
        Xa, GG, T, NET = Xa.loc[S0:], GG.loc[S0:], T.loc[S0:], NET.loc[S0:]
        n = NET.sum(axis=1) / N
        # episodes: P&L of day t+1 and cost at t belong to episode live at t
        Ep = E.loc[S0:]
        pnl_e = (Xa.shift(1) * R.loc[S0:]).fillna(0.0); key_g = Ep.shift(1); cst = C * T
        rows = []
        for tk in Xa.columns:
            a = pd.DataFrame({"e": key_g[tk], "p": pnl_e[tk]}).dropna().groupby("e").p.sum()
            b = pd.DataFrame({"e": Ep[tk], "c": cst[tk]}).dropna().groupby("e").c.sum()
            s = a.sub(b, fill_value=0.0)
            for eid, v in s.items(): rows.append((tk, int(eid), v / N))
        EPS = pd.Series({(t_, e_): v for t_, e_, v in rows})
        mo = n.groupby([n.index.year, n.index.month]).sum(); qu = n.groupby([n.index.year, n.index.quarter]).sum()
        res[(rule, lab)] = dict(n=n, EPS=EPS, R=R.loc[S0:], Xa=Xa, NETm=NET, k=k)
        yrs = len(n) / 252
        out.append(f"{rule:5s} {lab:3s} SR {sr(n):+.2f} | 11-22 {sr(n.loc[:'2022']):+.2f} | 23-26 {sr(n.loc['2023':]):+.2f} | ann vol {n.std() * math.sqrt(252):.2f}"
                   f" | mean |x| {Xa.abs().mean().mean():.3f} | turnover/day {T.mean().mean():.4f} | worst month {mo.min():+.2f} q {qu.min():+.2f}"
                   + (f" | k med {k.loc[S0:].median():.2f} max {k.loc[S0:].max():.2f}" if k is not None else ""))
out.append("== episode economics on common FULL reference populations (risk units per year; arm-specific scaling) ==")
for lab in ("raw", "pit"):
    ref = res[("FULL", lab)]["EPS"]; los = ref[ref < 0].index; win = ref[ref >= ref.quantile(0.95)].index
    yrs = len(res[("FULL", lab)]["n"]) / 252
    for rule in ("FULL", "FIX13", "FIX23", "PROBE"):
        ep = res[(rule, lab)]["EPS"]; vol = res[(rule, lab)]["n"].std() * math.sqrt(252)
        lo, wi = ep.reindex(los).sum(), ep.reindex(win).sum()
        out.append(f"{lab} {rule:5s} episodes {len(ep)} | FULL-losing episodes cost {lo / yrs:+.3f}/yr ({lo / yrs / vol:+.3f} per unit of arm vol)"
                   f" | FULL top-5% winners {wi / yrs:+.3f}/yr, retained {wi / ref.reindex(win).sum():.2f} of FULL"
                   f" (per unit vol {wi / vol / (ref.reindex(win).sum() / (res[('FULL', lab)]['n'].std() * math.sqrt(252))):.2f})")
out.append("== abrupt repricings (|r| >= 4 in a market): arm P&L on the day and next 20 sessions, summed, per unit of arm vol ==")
R0 = res[("FULL", "pit")]["R"]; ev = [(tk, d) for tk in R0.columns for d in R0.index[R0[tk].abs() >= 4]]
out.append(f"events {len(ev)} (11-22 {sum(d.year <= 2022 for _, d in ev)}, 23-26 {sum(d.year >= 2023 for _, d in ev)})")
for lab in ("raw", "pit"):
    for rule in ("FULL", "FIX13", "FIX23", "PROBE"):
        NETm = res[(rule, lab)]["NETm"]; vol = res[(rule, lab)]["n"].std() * math.sqrt(252); d0, d20 = 0.0, 0.0
        idx = NETm.index
        for tk, d in ev:
            i = idx.get_loc(d); d0 += NETm[tk].iloc[i] / N; d20 += NETm[tk].iloc[i + 1:i + 21].sum() / N
        out.append(f"{lab} {rule:5s} event day {d0 / vol:+.3f} | next 20 {d20 / vol:+.3f} (vol units of the arm, summed over events)")
out.append("== AQR fixed episodes, cumulative net return per unit of arm annual vol (pit arms) ==")
for a, b in (("2011-07", "2011-10"), ("2020-02", "2020-04"), ("2022-01", "2022-12"), ("2023-01", "2026-10")):
    out.append(f"{a}..{b} " + " | ".join(f"{rule} {res[(rule, 'pit')]['n'].loc[a:b].sum() / (res[(rule, 'pit')]['n'].std() * math.sqrt(252)):+.2f}" for rule in ("FULL", "FIX13", "FIX23", "PROBE")))
dl = res[("PROBE", "pit")]["n"] - res[("FULL", "pit")]["n"]
out.append(f"PROBE minus FULL (pit scaled): {dl.mean() * 252:+.3f} risk units a year (target vol {TGT}), t {dl.mean() / dl.std() * math.sqrt(len(dl)):+.2f} daily; "
           f"monthly t {dl.groupby([dl.index.year, dl.index.month]).sum().pipe(lambda m: m.mean() / m.std() * math.sqrt(len(m))):+.2f}")
HPRS_OUT = "\n".join(out)
print(HPRS_OUT)
