# H-PAYOFF-002 opportunity expenditure (mandate 2026-11-30e section 4). Independent investigation, not optimisation.
# Needs mvm.py globals (LED: episode ledgers of A2D, M1, BASE with POSD/DPNL; P2, MULT, SIG, SD).
# SB-009 registered no numeric attempt budget, so everything here is EXPLORATORY. Rules fixed before running (round
# numbers, no alternatives tried):
#  Unresolved opportunity (per market and direction d): consecutive d-episodes belong to one opportunity unless, between
#  the previous d-episode's exit and the next d-entry, (i) the strategy held the opposite direction in one episode lasting
#  at least 20 sessions, or (ii) more than 60 sessions passed. Failed attempt = episode P&L <= 0 (fills; open episodes at
#  their marked value). f_prev = consecutive failed attempts immediately before an attempt in its opportunity (reset to 0
#  after a winning attempt).
#  Attempt budget (illustrative round value, not from SB-009): after 3 consecutive failed attempts, all further attempts
#  in that opportunity are skipped. Counterfactual at ledger level: skipped episodes' P&L removed (fills) and their daily
#  marks removed (marks basis); positions in other markets and directions unchanged.
#  Persistent low exposure: after a failed attempt exits, keep 1/3 of its last position (parent-equivalent, no
#  whole-contract rounding) in direction d until the next d-attempt of the same opportunity enters, or until the
#  opportunity ends (an opposite episode of >= 20 sessions starts, or 60 sessions pass). Marked on the Panama series;
#  trading costs of the sliver ignored (it replaces part of a later re-entry, so costs would be lower, not higher).
#  Scarcity: strong-trend state of a market, point in time = |sum r over the trailing 120 sessions| / sqrt(120) >= 2;
#  months grouped by the number of the 20 markets in that state at month end: 0-2, 3-5, 6-8, 9+ (fixed bins).
import math
def sess_between(tk, a, b):
    idx = P2[tk].index
    return int(((idx > a) & (idx < b)).sum())
def opportunities(EP):
    EP = EP.sort_values(["tk", "d0"]).copy(); EP["opp"] = -1; EP["k"] = 0; EP["fprev"] = 0; EP["dur"] = 0
    for i, e in EP.iterrows():
        end = e.f1 if not e.open else P2[e.tk].index[-1]
        EP.at[i, "dur"] = sess_between(e.tk, e.f0, end) + 1
    oid = 0
    for tk, g in EP.groupby("tk"):
        for d in (1, -1):
            gd = g[g.s == d]; opp_ = g[(g.s == -d) & (g.dur >= 20)]
            prev = None; k = 0; fp = 0
            for i, e in gd.iterrows():
                new = prev is None
                if not new:
                    pe = prev[1]
                    if pd.isna(pe) or sess_between(tk, pe, e.d0) > 60: new = True
                    elif ((opp_.f0 > pe) & (opp_.f0 < e.d0)).any(): new = True
                if new:
                    oid += 1; k = 0; fp = 0
                k += 1
                EP.at[i, "opp"] = oid; EP.at[i, "k"] = k; EP.at[i, "fprev"] = fp
                fp = fp + 1 if e.pnl <= 0 else 0
                prev = (e.d0, e.f1)
    EP["oper"] = EP.groupby("opp").d0.transform("min").map(lambda x: "23-26" if x >= pd.Timestamp("2023-01-01") else "10-22")
    return EP
def epi_marks(L, e):
    dp = L["DPNL"][e.tk]; end = e.f1 if not e.open else dp.index[-1]
    return dp[(dp.index > e.f0) & (dp.index <= end)]
def sr(x):
    return x.mean() / x.std() * math.sqrt(252) if x.std() > 0 else float("nan")
out = []
HP2 = {}
for key, L in LED.items():
    EP = opportunities(L["EP"]); cap = L["cap"]; HP2[key] = EP
    OPS = EP.groupby("opp").agg(tk=("tk", "first"), s=("s", "first"), per=("oper", "first"), n=("k", "max"), pnl=("pnl", "sum"),
                                Rsum=("R", "sum"), R1=("R", "first"), loss=("pnl", lambda x: x[x <= 0].sum()), win=("pnl", lambda x: x[x > 0].sum()))
    first_win = EP[EP.pnl > 0].groupby("opp").k.min()
    OPS["fw"] = first_win.reindex(OPS.index)
    out.append(f"== {key} (capital {cap:,.0f}): episodes {len(EP)}, opportunities {len(OPS)}; attempts per opportunity mean {OPS.n.mean():.2f}, share with 1 / 2 / 3 / 4+ attempts "
               f"{(OPS.n == 1).mean():.0%} / {(OPS.n == 2).mean():.0%} / {(OPS.n == 3).mean():.0%} / {(OPS.n >= 4).mean():.0%}")
    for per in ("10-22", "23-26"):
        o = OPS[OPS.per == per]; yrs = 12.58 if per == "10-22" else 3.83
        out.append(f"  {per}: opportunities {len(o)} ({len(o) / yrs:.0f}/yr) | mean attempts {o.n.mean():.2f} | risk spent per opportunity (sum of entry R / first R) mean {(o.Rsum / o.R1).mean():.2f}"
                   f" | P&L {o.pnl.sum() / 1e3:+,.0f}k: losses {o.loss.sum() / 1e3:+,.0f}k, wins {o.win.sum() / 1e3:+,.0f}k | resolved by a winner {o.fw.notna().mean():.0%};"
                   f" first winner at attempt 1 / 2 / 3 / 4 / 5+: " + " / ".join(f"{((o.fw == j).sum() if j < 5 else (o.fw >= 5).sum())}" for j in range(1, 6)))
        mult_ = o[o.n >= 2]
        out.append(f"    opportunities with 2+ attempts: {len(mult_)}, P&L {mult_.pnl.sum() / 1e3:+,.0f}k (losses {mult_.loss.sum() / 1e3:+,.0f}k, wins {mult_.win.sum() / 1e3:+,.0f}k);"
                   f" never resolved {int(mult_.fw.isna().sum())} costing {mult_[mult_.fw.isna()].pnl.sum() / 1e3:+,.0f}k")
    tp = EP[EP.pnl > 0].pnl.sum()
    out.append("  by consecutive failed attempts before the attempt (f_prev): n | win rate | P&L | winners' P&L (share of all winning P&L) | mean P&L/R")
    for j in range(5):
        x = EP[EP.fprev == j] if j < 4 else EP[EP.fprev >= 4]
        lab = f"{j}" if j < 4 else "4+"
        out.append(f"    f_prev {lab:2s}: n {len(x):4d} | win {(x.pnl > 0).mean():.0%} | P&L {x.pnl.sum() / 1e3:+8,.0f}k | winners {x[x.pnl > 0].pnl.sum() / 1e3:+8,.0f}k ({x[x.pnl > 0].pnl.sum() / tp:.0%})"
                   f" | {x.pR.mean():+.1f}R | 10-22 {x[x.per == '10-22'].pnl.sum() / 1e3:+,.0f}k, 23-26 {x[x.per == '23-26'].pnl.sum() / 1e3:+,.0f}k")
    # attempt budget 3
    skip = pd.Series(False, index=EP.index)
    for oid, g in EP.groupby("opp"):
        stop = False
        for i, e in g.sort_values("k").iterrows():
            if stop or e.fprev >= 3: stop = True; skip[i] = True
    sk = EP[skip]
    top10 = EP.pnl.sort_values(ascending=False).head(max(1, len(EP) // 10)).index
    base_d = sum(L["DPNL"][t] for t in P2).loc["2010-06-01":] / cap
    sk_d = pd.Series(0.0, index=base_d.index)
    for _, e in sk.iterrows():
        m_ = epi_marks(L, e); sk_d = sk_d.add(m_ / cap, fill_value=0.0)
    bud_d = (base_d - sk_d.reindex(base_d.index).fillna(0.0))
    # persistent low exposure 1/3
    sl_d = pd.Series(0.0, index=base_d.index); n_sl = 0; sl_tot = 0.0
    for oid, g in EP.groupby("opp"):
        g = g.sort_values("k")
        for j, (i, e) in enumerate(g.iterrows()):
            if e.open or e.pnl > 0: continue
            tk = e.tk; pos = L["POSD"][tk]; before = pos[pos.index < e.f1]
            qx = abs(before.iloc[-1]) if len(before) else 0.0
            if qx == 0: continue
            nxt = g.iloc[j + 1] if j + 1 < len(g) else None
            idx = P2[tk].index; aft = idx[idx > e.f1]
            if nxt is not None:
                stop = nxt.f0
            else:
                st60 = aft[min(59, len(aft) - 1)] if len(aft) else e.f1
                eo = HP2[key]; oppo = eo[(eo.tk == tk) & (eo.s == -e.s) & (eo.dur >= 20) & (eo.f0 > e.f1)]
                stop = min(st60, oppo.f0.min()) if len(oppo) else st60
            days = idx[(idx > e.f1) & (idx <= stop)]
            if len(days) == 0: continue
            dpx = P2[tk].diff().reindex(days)
            pl = e.s * qx / 3 * dpx * MULT[tk]
            sl_d = sl_d.add(pl / cap, fill_value=0.0); n_sl += 1; sl_tot += pl.sum()
    per_d = base_d + sl_d.reindex(base_d.index).fillna(0.0)
    out.append(f"  attempt budget 3: skipped {len(sk)} attempts ({len(sk) / len(EP):.0%}); fills P&L of skipped {sk.pnl.sum() / 1e3:+,.0f}k (saved losses {-sk[sk.pnl <= 0].pnl.sum() / 1e3:+,.0f}k,"
               f" missed wins {sk[sk.pnl > 0].pnl.sum() / 1e3:,.0f}k; top-10% episodes missed {int(skip[top10].sum())} worth {EP.loc[top10][skip[top10]].pnl.sum() / 1e3:,.0f}k)")
    out.append(f"    by period: " + " | ".join(f"{per} skipped {len(sk[sk.per == per])} net effect of removal {-sk[sk.per == per].pnl.sum() / 1e3:+,.0f}k" for per in ("10-22", "23-26")))
    out.append(f"  persistent 1/3 after failed attempts: slivers {n_sl}, marks P&L {sl_tot / 1e3:+,.0f}k; by period 10-22 {sl_d.loc[:'2022'].sum() * cap / 1e3:+,.0f}k, 23-26 {sl_d.loc['2023':].sum() * cap / 1e3:+,.0f}k")
    for lab, x in (("actual (marks)", base_d), ("budget 3", bud_d), ("persistent 1/3", per_d)):
        out.append(f"    {lab:15s} marks return/yr {x.mean() * 252:+.2%} vol {x.std() * math.sqrt(252):.2%} SR {sr(x):+.2f} | 10-22 SR {sr(x.loc[:'2022']):+.2f} | 23-26 SR {sr(x.loc['2023':]):+.2f}"
                   f" ({x.loc['2023':].mean() * 252:+.2%}/yr)")
# ---- scarcity of strong opportunities and participation
ST = {}
for tk in P2:
    r = SIG[tk][0].fillna(0.0)
    ST[tk] = (r.rolling(120).sum().abs() / math.sqrt(120)) >= 2
ST = pd.DataFrame(ST).fillna(False).loc["2010-06-01":"2026-10-30"]
me = ST.groupby([ST.index.year, ST.index.month]).last().sum(axis=1)
yr = me.groupby(level=0).mean()
out.append("== strong-trend markets at month end (of 20), yearly mean: " + " ".join(f"{y}:{v:.1f}" for y, v in yr.items()))
for key, L in LED.items():
    cap = L["cap"]
    pos = pd.DataFrame({t: L["POSD"][t] for t in P2}).loc["2010-06-01":"2026-10-30"].fillna(0.0)
    rk = pd.DataFrame({t: (L["POSD"][t].abs() * MULT[t] * SD[t]) for t in P2}).reindex(pos.index).fillna(0.0)
    dp = pd.DataFrame({t: L["DPNL"][t] for t in P2}).reindex(pos.index).fillna(0.0).sum(axis=1) / cap
    w = rk.div(rk.sum(axis=1).replace(0, np.nan), axis=0)
    effn = 1.0 / (w ** 2).sum(axis=1).replace(0, np.nan)
    rs = (rk * ST.reindex(rk.index).fillna(False)).sum(axis=1) / rk.sum(axis=1).replace(0, np.nan)
    held = (pos != 0).sum(axis=1)
    key_m = [pos.index.year, pos.index.month]
    M = pd.DataFrame({"pnl": dp.groupby(key_m).sum(), "held": held.groupby(key_m).mean(), "effn": effn.groupby(key_m).mean(), "rs": rs.groupby(key_m).mean()})
    M["strong"] = me.reindex(M.index).values
    M["bin"] = pd.cut(M.strong, [-1, 2, 5, 8, 99], labels=["0-2", "3-5", "6-8", "9+"])
    out.append(f"== {key}: months by count of strong-trend markets (n months | mean P&L % capital | hit rate | markets held | effective positions by risk | share of risk in strong markets)")
    for b, g in M.groupby("bin", observed=False):
        out.append(f"    {b:4s} n {len(g):3d} | {g.pnl.mean():+.2%} | {(g.pnl > 0).mean():.0%} | {g.held.mean():.1f} | {g.effn.mean():.1f} | {g.rs.mean():.0%}"
                   f" | 23-26 months {int((g.index.get_level_values(0) >= 2023).sum())}")
HP2_OUT = "\n".join(out)
print(HP2_OUT)
