# Mandate 2026-12-01 section 3: periods of being invested without meaningful returns, and missed opportunities by class.
# Description only; nothing here is an entry filter. Needs mvm.py globals (LED, OPW, GROUPS, P2, SIG, SD, MULT).
# Fixed definitions (stated before running): non-overlapping 63-session windows on the ES calendar, 2010-07-01 to
# 2026-10-30. Gross risk G(t) = sum over markets |position(t-1)| x multiplier x sigma(t-1). A window is INVESTED when its
# mean G is at least half the run's mean G; it is IDLE when invested and |window marks P&L| <= 0.5 x (daily marks P&L
# standard deviation over the run) x sqrt(63). Market description per window: markets in a strong-trend state at the
# window end (|trailing 120-session sum r| / sqrt(120) >= 2), mean |63-session move| in vol units over the 20 markets,
# share of markets moving more than 1 vol unit, mean pairwise correlation of daily r. Strategy description: markets held,
# turnover (sum |change in risk| / sum G), sum of winning and losing market contributions (offsetting versus nothing moving).
import math
cal = P2["ES"].loc["2010-07-01":"2026-10-30"].index
WIN = [cal[i:i + 63] for i in range(0, len(cal) - 62, 63)]
Rm = pd.DataFrame({t: SIG[t][0] for t in P2}).reindex(cal)
ST120 = pd.DataFrame({t: (SIG[t][0].fillna(0.0).rolling(120).sum().abs() / math.sqrt(120)) >= 2 for t in P2}).reindex(cal).fillna(False)
def mkt_desc(w):
    r = Rm.loc[w]; mv = (r.sum() / math.sqrt(63)).abs()
    c = r.corr().values; iu = np.triu_indices(c.shape[0], 1); cc = np.nanmean(c[iu])
    return dict(strong=ST120.loc[w[-1]].sum(), absmv=mv.mean(), big=(mv > 1).mean(), corr=cc)
MD = pd.DataFrame([mkt_desc(w) for w in WIN], index=[w[0] for w in WIN])
out = [f"windows {len(WIN)} of 63 sessions; market description of all windows: strong {MD.strong.mean():.1f}, |move| {MD.absmv.mean():.2f}, share > 1 vol unit {MD.big.mean():.0%}, mean corr {MD.corr.mean():+.3f}"]
for key in [k for k in ("A2D", "M1", "BASE", "M1R1", "M3R1") if k in LED]:
    L = LED[key]; cap = L["cap"]
    DP = pd.DataFrame({t: L["DPNL"][t] for t in P2}).reindex(cal).fillna(0.0)
    RK = pd.DataFrame({t: (L["POSD"][t].shift(1).abs() * MULT[t] * SD[t].shift(1)) for t in P2}).reindex(cal).fillna(0.0)
    G = RK.sum(axis=1); d = DP.sum(axis=1); band = 0.5 * d.std() * math.sqrt(63); gm = G.mean()
    rows = []
    for w in WIN:
        g = G.loc[w].mean(); p = d.loc[w].sum(); mk = DP.loc[w].sum()
        cls = "low risk" if g < 0.5 * gm else ("idle" if abs(p) <= band else ("gain" if p > 0 else "loss"))
        turn = RK.loc[w].diff().abs().sum().sum() / max(RK.loc[w].sum().sum(), 1e-9)
        rows.append(dict(w0=w[0], cls=cls, pnl=p, held=(RK.loc[w] > 0).sum(axis=1).mean(), turn=turn, pos=mk[mk > 0].sum(), neg=mk[mk < 0].sum(), g=g))
    W = pd.DataFrame(rows).set_index("w0").join(MD)
    out.append(f"== {key}: band +-{band / cap:.2%} of capital per window; classes (n, of which 2023-26) and descriptions ==")
    out.append("class,n,n23_26,pnl_%cap,held,turnover,win_mkts_%cap,lose_mkts_%cap,strong,abs_move,share_gt1,corr")
    for c in ("idle", "gain", "loss", "low risk"):
        x = W[W.cls == c]
        if len(x) == 0: out.append(f"{c},0"); continue
        out.append(f"{c},{len(x)},{int((x.index >= '2023-01-01').sum())},{x.pnl.mean() / cap:+.2%},{x.held.mean():.1f},{x.turn.mean():.2f},{x.pos.mean() / cap:+.2%},{x.neg.mean() / cap:+.2%},"
                   f"{x.strong.mean():.1f},{x.absmv.mean():.2f},{x.big.mean():.0%},{x.corr.mean():+.3f}")
    idl = W[W.cls == "idle"]
    out.append(f"idle share of all windows {len(idl) / len(W):.0%} (2010-22 {(idl.index < '2023-01-01').sum() / (W.index < '2023-01-01').sum():.0%}, 2023-26 {(idl.index >= '2023-01-01').sum() / max((W.index >= '2023-01-01').sum(), 1):.0%});"
               f" idle windows: " + " ".join(f"{str(i.date())[:7]}" for i in idl.index))
# ---- missed opportunities by class
out.append("== opportunity windows by class: n | aligned/flat/opposite (day weighted) | never positioned | USD inside k | size-weighted capture ==")
for key in [k for k in ("A2D", "M1", "BASE", "M1R1", "M3R1") if k in LED]:
    L = LED[key]; o_ = L.get("OPP")
    if o_ is None: continue
    parts = []
    for g_, Lm in GROUPS.items():
        sel = OPW.tk.isin(Lm); w_, x = OPW[sel], o_[sel]; wd = w_.n
        if len(w_) == 0: continue
        parts.append(f"{g_} n{len(w_)} {(x.al * wd).sum() / wd.sum():.0%}/{(x.fl * wd).sum() / wd.sum():.0%}/{(x.op * wd).sum() / wd.sum():.0%} never {int((~x.anyp).sum())} "
                     f"{x.usd.sum() / 1e3:+,.0f}k cap {x.usd.sum() / (w_.move.sum() * L['risk']):+.2f}")
    out.append(f"{key}: " + " | ".join(parts))
IDLE_OUT = "\n".join(out)
print(IDLE_OUT)
