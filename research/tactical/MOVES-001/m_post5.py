# MOVES-001 post-outcome breakdown of PROPX on the FX treatment v3 data (exploratory, after the candidate rule flagged
# it). Needs m_real.py globals from the v3 run (MPRE, MREC). Reports: by leg (rates led by CL, FX led by ZN), by market,
# by year, by D, the number of distinct trigger episodes (onsets after 10 or more OFF sessions, pooled over the three
# rate markets on the same date), leave-one-year-out full-sample EV, and the share of the F20 effect from the 3 best
# years. Only small tables leave QC.
import numpy as np, pandas as pd
X = MREC[MREC.state == "PROPX"].copy()
X["leg"] = np.where(X.tk.isin(["6E", "6J", "6B", "6A"]), "FX<-ZN", "rates<-CL")
X["yr"] = [MPRE[t]["dates"][i].year for t, i in zip(X.tk, X.i)]
X["date"] = [MPRE[t]["dates"][i] for t, i in zip(X.tk, X.i)]
o = ["MOVES-001 PROPX breakdown (FX v3 data). EV vs pooled matched controls; F in vol units, PS in points"]
for lab, Y in [("all", X)] + [(k, g) for k, g in X.groupby("leg")]:
    p = []
    for out in ("PS", "F20", "F60"):
        ev, n, c = ev_of(Y, out); p.append(f"{out} {ev * (100 if out == 'PS' else 1):+.2f}")
    per = " ".join(f"{q} {ev_of(Y[Y.per == q], 'F20')[0]:+.2f}(n{int((Y.per == q).sum())})" for q in PERS)
    o.append(f"{lab}: n {len(Y)} | " + " ".join(p) + f" | F20 by period {per}")
o.append("by market F20: " + " ".join(f"{k} {ev_of(g, 'F20')[0]:+.2f}(n{len(g)})" for k, g in X.groupby("tk")))
o.append("by D F20: " + " ".join(f"{'long' if k > 0 else 'short'} {ev_of(g, 'F20')[0]:+.2f}(n{len(g)})" for k, g in X.groupby("d")))
o.append("by year F20 (n): " + " ".join(f"{k} {ev_of(g, 'F20')[0]:+.2f}({len(g)})" for k, g in X.groupby("yr")))
for leg, Y in X.groupby("leg"):
    ds = np.array(sorted(set(Y.date)))
    on = 0; last = None
    for d in ds:
        if last is None or np.busday_count(last.date(), d.date()) > 10:
            on += 1
        last = d
    o.append(f"{leg}: distinct trigger episodes (dates more than 10 business days apart) {on}; ON dates {len(ds)}")
loo = []
for y in sorted(X.yr.unique()):
    loo.append((y, ev_of(X[X.yr != y], "F20")[0]))
o.append("leave-one-year-out F20: " + " ".join(f"-{y} {v:+.2f}" for y, v in loo) + f" | min {min(v for _, v in loo):+.2f}")
g = X.groupby("yr").apply(lambda z: (z.e_F20 - z.s_F20 / z.n_F20.clip(lower=1)).sum())
top3 = g.sort_values(ascending=False).head(3)
o.append(f"sum of ON-day excess F20 by year, top 3: " + " ".join(f"{k} {v:+.0f}" for k, v in top3.items()) + f" of total {g.sum():+.0f}")
Xr = X[X.leg == "rates<-CL"]
for lab, Y in (("rates leg without 2022", Xr[Xr.yr != 2022]), ("rates leg without 2014-15 and 2022", Xr[~Xr.yr.isin([2014, 2015, 2022])])):
    o.append(f"{lab}: n {len(Y)} F20 {ev_of(Y, 'F20')[0]:+.2f} F60 {ev_of(Y, 'F60')[0]:+.2f} | by period " + " ".join(f"{q} {ev_of(Y[Y.per == q], 'F20')[0]:+.2f}" for q in PERS))
MPOST5_OUT = "\n".join(o)
save("o_mvpost5", MPOST5_OUT)
print(MPOST5_OUT)
