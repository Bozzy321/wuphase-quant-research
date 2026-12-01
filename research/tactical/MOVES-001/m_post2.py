# MOVES-001 post-outcome data check (exploratory; written after m_post showed 11 to 21 sd single days in FX inside
# "abrupt" episodes and a TSCHG effect confined to FX). Needs m_real.py globals. Spike day = |r| >= 8 (8 daily sd);
# reversal = the next 3 sessions give back at least half of it. Reports spikes by market, the episodes and TSCHG ON days
# they touch, and the main TSCHG / abrupt numbers with spike-affected observations removed. Not a registered result.
import numpy as np, pandas as pd
o = ["MOVES-001 spike check (|r| >= 8 daily sd; reversal = next 3 sessions give back at least half)"]
SPK = {}
for t, P in MPRE.items():
    r = np.nan_to_num(P["r"]); n = P["n"]; big = np.flatnonzero((np.abs(r) >= 8) & (P["dates"] >= MD0))
    rev = [i for i in big if i + 3 < n and -np.sign(r[i]) * r[i + 1:i + 4].sum() >= 0.5 * abs(r[i])]
    SPK[t] = (big, np.array(rev, int))
o.append("spike days (reversed) by market: " + " ".join(f"{t}:{len(b)}({len(v)})" for t, (b, v) in SPK.items() if len(b)))
o.append("reversed spikes, dates: " + "; ".join(f"{t} " + ",".join(str(MPRE[t]['dates'][i].date()) for i in v) for t, (b, v) in SPK.items() if len(v))[:1500])
# episodes whose development window contains a reversed spike
E = ep_table(MPRE); bad = []
for e in E.itertuples():
    v = SPK[e.tk][1]; bad.append(bool(((v > e.ts) & (v <= e.ts + 60)).any()))
E["bad"] = bad
c = E[~E.bad]
o.append(f"episodes {len(E)}, touching a reversed spike {int(E.bad.sum())}; without them: abrupt {int((c.typ == 'abrupt').sum())} mixed {int((c.typ == 'mixed').sum())} gradual {int((c.typ == 'gradual').sum())}; by period abrupt " + "/".join(str(int(((c.per == p) & (c.typ == 'abrupt')).sum())) for p in PERS) + " gradual " + "/".join(str(int(((c.per == p) & (c.typ == 'gradual')).sum())) for p in PERS))
o.append("  abrupt without spikes by class: " + " ".join(f"{k} {int((c[c.typ == 'abrupt'].tk.isin(v)).sum())}" for k, v in MGRP.items()))
# TSCHG ON days within 20 sessions after a reversed spike, and the EV without them
for s in ("TSCHG", "VOLUP", "PROPX"):
    X = MREC[MREC.state == s].copy()
    near = []
    for r_ in X.itertuples():
        v = SPK[r_.tk][1]; near.append(bool(((v <= r_.i + 20) & (v > r_.i - 20)).any()))
    X["near"] = near
    for lab, Y in (("all", X), ("no spike within 20 sessions either side", X[~X.near])):
        parts = []
        for out in ("PS", "F20", "F60"):
            ev, n, ctl = ev_of(Y, out); k = 100 if out == "PS" else 1
            parts.append(f"{out} {ev * k:+.2f} (n {n})")
        per = []
        for p in PERS:
            ev, n, ctl = ev_of(Y[Y.per == p], "F20"); per.append(f"{p} {ev:+.2f}")
        o.append(f"{s} {lab}: share near {X.near.mean():.0%} | " + " ".join(parts) + " | F20 by period " + " ".join(per))
    Z = X[~X.near]
    o.append(f"  {s} without spikes, F20 by class: " + " ".join(f"{k} {ev_of(g, 'F20')[0]:+.2f}(n{len(g)})" for k, g in Z.groupby("cls")))
MPOST2_OUT = "\n".join(o)
save("o_mvpost2", MPOST2_OUT)
print(MPOST2_OUT)
