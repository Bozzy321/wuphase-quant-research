# ENTRY-001 Task 2: timing value of our own entries (A2-D = BD2, CE-M1-R0) with the same lens, and loss attribution of
# never-favourable losers (registration, Task 2 section, and amendment 2). Needs wp_load.py globals (P2, MULT, SIG, SD,
# GROUPS, qb), e1_core / e1_rep globals, and the QC project files rr_orders.py and mvm.py (episode ledger unchanged; only
# its ledger() function is used, read inside the kernel, no order or price record leaves QC).
import numpy as np, pandas as pd
_src = open("mvm.py").read(); _src = _src[:_src.index("LED = globals()")]
exec(_src, globals())
LED1 = globals().get("LED1", {})
for _k in ("A2D", "M1"):
    if _k not in LED1:
        LED1[_k] = ledger(_k)
OR, ATT = [], []
for key in ("A2D", "M1"):
    EP = LED1[key]["EP"].copy()
    EP["t0"] = -1; EP["t1"] = -1
    for tk in EP.tk.unique():
        P = EPRE[tk]; m = EP.tk == tk
        EP.loc[m, "t0"] = np.searchsorted(P["dates"].values, pd.to_datetime(EP.loc[m, "d0"]).values, side="right") - 1
        d1 = pd.to_datetime(EP.loc[m, "d1"]).values
        EP.loc[m, "t1"] = np.where(pd.isna(d1), -1, np.searchsorted(P["dates"].values, d1, side="right") - 1)
    for (tk, s), g in EP.groupby(["tk", "s"]):
        P = EPRE[tk]; PL = pools(P); em = np.zeros(P["n"], bool); em[g.t0.values[g.t0.values >= 0]] = True; ex = exzone(em)
        for i, e in g.iterrows():
            t = int(e.t0)
            if t < 0 or not P["valid"][t]:
                continue
            c = match(P, PL, ex, t); X = P["M"][int(s)][c]
            rec = dict(typ=key, d=int(s), tk=tk, cls=ECLS[tk], date=P["dates"][t], nctl=len(c), ep=i)
            cs = np.nansum(X, 0); cn = np.isfinite(X).sum(0)
            for mm in MET:
                rec["e_" + mm] = P["M"][int(s)][t, MI[mm]]; rec["s_" + mm] = cs[MI[mm]]; rec["n_" + mm] = cn[MI[mm]]
            OR.append(rec)
            # attribution for closed never-favourable losers
            if (not e.open) and e.pnl < 0 and e.MFE < e.R and e.t1 >= 0:
                k = int(min(max(e.t1 - t, 1), 60)); C, O, sd, cst = P["C"], P["O"], P["sd"], P["cst"]
                ek = s * (C[t + k] - O[t + 1]) / sd[t] - cst[t] if t + k < P["n"] else np.nan
                per = per_of([P["dates"][t]])[0]
                D = np.flatnonzero(P["valid"] & (P["T12"] == P["T12"][t]) & (P["V"] == P["V"][t]) & (per_of(P["dates"]) == per))
                D = D[D + k < P["n"]]
                ck = np.nanmean(s * (C[D + k] - O[D + 1]) / sd[D] - cst[D]) if len(D) else np.nan
                if e.pathlast >= 0:
                    cat = "execution"
                elif not (ck > 0):
                    cat = "direction"
                elif ek < ck:
                    cat = "timing"
                elif e.maxq >= 2 * e.q0:
                    cat = "sizing"
                else:
                    cat = "management"
                ATT.append(dict(strat=key, side=e.side, per=per, pnl=e.pnl, cat=cat, k=k, ek=ek, ck=ck, pR=e.pR))
OR = pd.DataFrame(OR); OR["per"] = per_of(OR.date); ATT = pd.DataFrame(ATT)
o = ["ENTRY-001 Task 2: our entries vs matched controls (amendment 2 pooled forward controls). EV in event-date daily vol; * = month-block 95% excludes 0."]
for key in ("A2D", "M1"):
    L = LED1[key]; EP = L["EP"]
    o.append(f"== {key}: episodes {len(EP)} (closed {int((~EP.open).sum())}), total P&L {EP.pnl.sum():,.0f}, orders {L['n_orders']} missing pages {L['miss']}; entries with valid controls {int(((OR.typ == key) & (OR.nctl > 0)).sum())}")
    for side, d in (("long", 1), ("short", -1)):
        g = OR[(OR.typ == key) & (OR.d == d) & (OR.nctl > 0)]
        o.append(f"  {side} n{len(g)} ev/ctl F5 {g.e_F5.mean():+.2f}/{cm(g, 'F5'):+.2f} F20 {g.e_F20.mean():+.2f}/{cm(g, 'F20'):+.2f} | EV " + " ".join(f"F{h} {cell(g, 'F' + str(h), z=True)}" for h in (1, 5, 20, 60))
                 + f" | MFE20 {cell(g, 'MFE20')} MAE20 {cell(g, 'MAE20')} UB {cell(g, 'UB', pct=True)}")
        for p in ("10-16", "17-22", "23-26"):
            gp = g[g.per == p]
            o.append(f"    {p} n{len(gp)}: " + " ".join(f"F{h} {cell(gp, 'F' + str(h))}" for h in (1, 5, 20, 60)))
    g = OR[(OR.typ == key) & (OR.nctl > 0)]
    o.append("  by class F20 (both sides): " + "; ".join(f"{c} n{len(gc)} {cell(gc, 'F20')}" for c, gc in g.groupby("cls")))
    A = ATT[ATT.strat == key]; allloss = EP[(~EP.open) & (EP.pnl < 0)].pnl.sum()
    o.append(f"  never-favourable closed losers (MFE < 1R): n{len(A)}, loss {A.pnl.sum():,.0f} ({A.pnl.sum() / allloss:.0%} of all closed losses {allloss:,.0f}); median k {A.k.median():.0f} sessions")
    for (per, side), q in A.groupby(["per", "side"]):
        o.append(f"    {per} {side} n{len(q)} {q.pnl.sum() / 1e3:+,.0f}k: " + ", ".join(f"{c} {int((q.cat == c).sum())}/{q[q.cat == c].pnl.sum() / 1e3:+,.0f}k" for c in ("direction", "timing", "management", "sizing", "execution")))
    o.append("    all: " + ", ".join(f"{c} {int((A.cat == c).sum())} {A[A.cat == c].pnl.sum() / 1e3:+,.0f}k ({A[A.cat == c].pnl.sum() / A.pnl.sum():.0%})" for c in ("direction", "timing", "management", "sizing", "execution"))
             + f"; mean e_k {A.ek.mean():+.2f} vs c_k {A.ck.mean():+.2f}")
E1_OURS_OUT = "\n".join(o)
print(E1_OURS_OUT)
