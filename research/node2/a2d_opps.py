# A2-D ledger completion part 2 (research node, exploratory; needs a2d_ledger.py globals EP, POSD, DPNL).
# (a) Missed-opportunity population, defined independently of A2-D by a fixed rule: for each market, 120-session windows
#     starting every 20 sessions inside the BD2 period (2010-06-01 .. 2026-10-30); a window qualifies when
#     |sum of r over its 120 sessions| / sqrt(120) >= 2 (a move beyond 2 vol units at that horizon); overlapping qualifying
#     windows in the same direction are merged into one opportunity. Future information defines the population and is
#     used for attribution only. For each opportunity, A2-D's held direction each session (sign of the position at the
#     previous close) splits the move into captured (aligned), missed (flat) and surrendered (opposite), in risk units
#     (sum of r), plus A2-D's USD marks inside the window.
# (b) Rule-based tags for closed losing and winning episodes (overlapping, mechanical; thresholds fixed round numbers):
#     losses: never favourable (MFE < 1 R), favourable then lost (MFE >= 4 R), premature exit (next 60 sessions after exit
#     move >= 1 vol unit in the episode direction; future info, attribution only), repeated attempt (same market and
#     direction re-entered within 28 calendar days of a losing episode's exit), cost dominated (fees >= half of the loss),
#     slow trend turned (slow 250 sign at entry agreed with the episode, at exit opposed it), resized up (max contracts >=
#     2 x entry contracts); wins: inside an opportunity in the same direction (overlap >= 20 sessions) or not.
BEG, FIN = pd.Timestamp("2010-06-01"), pd.Timestamp("2026-10-30")
OPP = []
for tk in P2:
    r = SIG[tk][0].loc[BEG:FIN].fillna(0.0); v = r.values; idx = r.index; cs = np.concatenate([[0.0], np.cumsum(v)])
    wins = []
    for i in range(0, len(v) - 120, 20):
        m = (cs[i + 120] - cs[i]) / math.sqrt(120)
        if abs(m) >= 2: wins.append([i, i + 120, int(np.sign(m))])
    merged = []
    for w in wins:
        if merged and w[2] == merged[-1][2] and w[0] <= merged[-1][1]: merged[-1][1] = max(merged[-1][1], w[1])
        else: merged.append(list(w))
    hd = np.sign(POSD[tk].reindex(idx).ffill().fillna(0.0).shift(1).fillna(0.0).values)
    dp = DPNL[tk].reindex(idx).fillna(0.0).values
    for a, b, dsg in merged:
        rr = v[a:b]; h = hd[a:b]; mv = dsg * rr.sum()
        al = (h == dsg); fl = (h == 0); op = (h == -dsg)
        first = np.argmax(al) if al.any() else None
        OPP.append(dict(tk=tk, cls=G[tk], d0=idx[a], d1=idx[b - 1], dir=dsg, n=b - a, move=mv, cap=(dsg * rr * al).sum(),
                        miss=(dsg * rr * fl).sum(), surr=(dsg * rr * op).sum(), p_al=al.mean(), p_fl=fl.mean(), p_op=op.mean(),
                        lag=first, usd=dp[a:b].sum()))
OP = pd.DataFrame(OPP); OP["per"] = np.where(OP.d0 >= "2023-01-01", "23-26", "10-22"); OP["side"] = np.where(OP.dir > 0, "up", "down")
out = [f"== opportunities (|120-session move| >= 2 vol units, merged): {len(OP)}; sessions inside {OP.n.sum()} ==",
       "group: n | move sum (risk units) | captured / missed / surrendered as share of move | days aligned/flat/opposite | median entry lag | A2-D USD inside"]
def oline(x):
    m = x.move.sum()
    return (f"n {len(x):3d} | move {m:7.0f} | cap {x.cap.sum() / m:+.2f} miss {x.miss.sum() / m:+.2f} surr {x.surr.sum() / m:+.2f} | "
            f"days {x.p_al.mean():.0%}/{x.p_fl.mean():.0%}/{x.p_op.mean():.0%} | lag {x.lag.dropna().median():.0f} | {x.usd.sum() / 1e3:+,.0f}k")
for per in ("10-22", "23-26"):
    for sd_ in ("up", "down"):
        out.append(f"{per} {sd_:4s} " + oline(OP[(OP.per == per) & (OP.side == sd_)]))
for c in GROUPS:
    out.append(f"{c:7s} " + oline(OP[OP.cls == c]))
tot_usd = sum(DPNL[t].loc[BEG:FIN].fillna(0.0).sum() for t in DPNL)
out.append(f"A2-D USD marks inside opportunity windows {OP.usd.sum() / 1e3:+,.0f}k of all marks {tot_usd / 1e3:+,.0f}k (outside {(tot_usd - OP.usd.sum()) / 1e3:+,.0f}k)")
# ---- tags
C = EP[~EP.open].copy().sort_values(["tk", "d0"])
C["prev_loss_same"] = False
for tk, g in C.groupby("tk"):
    last = {}
    for i, e in g.iterrows():
        p = last.get(e.s)
        if p is not None and p[1] < 0 and (e.d0 - p[0]).days <= 28: C.at[i, "prev_loss_same"] = True
        last[e.s] = (e.f1, e.pnl)
def in_opp(e):
    o = OP[(OP.tk == e.tk) & (OP.dir == e.s)]
    for _, w in o.iterrows():
        lo, hi = max(w.d0, e.f0), min(w.d1, e.f1)
        if hi > lo and len(P2[e.tk].loc[lo:hi]) >= 20: return True
    return False
C["inopp"] = [in_opp(e) for _, e in C.iterrows()]
L = C[C.pnl < 0]; W = C[C.pnl > 0]
tags = {"never favourable (MFE < 1 R)": L.mfeR < 1, "favourable then lost (MFE >= 4 R)": L.mfeR >= 4,
        "premature exit (next 60 sessions >= 1 vol unit in direction)": L.post60 >= 1, "repeated attempt within 28 days": L.prev_loss_same,
        "cost dominated (fees >= half the loss)": L.fee >= 0.5 * L.pnl.abs(), "slow trend turned during episode": (L.S == L.s) & (L.Sx == -L.s),
        "resized up (max >= 2 x entry contracts)": L.maxq >= 2 * L.q0}
out.append(f"== closed losing episodes: {len(L)}, {L.pnl.sum() / 1e3:+,.0f}k; tags overlap ==")
for k, m in tags.items():
    x = L[m]
    out.append(f"  {k:58s} n {len(x):4d} ({len(x) / len(L):.0%}) {x.pnl.sum() / 1e3:+8,.0f}k | 10-22 {x[x.per == '10-22'].pnl.sum() / 1e3:+,.0f}k n{(x.per == '10-22').sum()} | 23-26 {x[x.per == '23-26'].pnl.sum() / 1e3:+,.0f}k n{(x.per == '23-26').sum()}")
out.append(f"== closed winning episodes: {len(W)}, {W.pnl.sum() / 1e3:+,.0f}k ==")
for k, m in {"inside a same-direction opportunity (>= 20 sessions overlap)": W.inopp, "not inside any": ~W.inopp}.items():
    x = W[m]
    out.append(f"  {k:58s} n {len(x):4d} {x.pnl.sum() / 1e3:+8,.0f}k | mean P&L/R {x.pR.mean():+.1f} | capture {x.pnl.sum() / x.MFE.sum():.2f} | 10-22 {x[x.per == '10-22'].pnl.sum() / 1e3:+,.0f}k | 23-26 {x[x.per == '23-26'].pnl.sum() / 1e3:+,.0f}k")
lo_in = L[L.inopp]
out.append(f"losing episodes inside a same-direction opportunity: n {len(lo_in)} {lo_in.pnl.sum() / 1e3:+,.0f}k (right market and direction, still lost)")
out.append("== capture on the mark basis (before execution costs): sum of last marks / sum of MFE, and execution drag = fills - last marks ==")
for per in ("10-22", "23-26"):
    for sd_ in ("long", "short"):
        x = EP[(EP.per == per) & (EP.side == sd_)]
        out.append(f"{per} {sd_:5s} mark capture {x.pathlast.sum() / x.MFE.sum():+.2f} | fill capture {x.pnl.sum() / x.MFE.sum():+.2f} | fills minus marks {(x.pnl.sum() - x.pathlast.sum()) / 1e3:+,.0f}k over n {len(x)}")
A2DOPP_OUT = "\n".join(out)
print(A2DOPP_OUT)
