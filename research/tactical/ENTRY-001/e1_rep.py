# ENTRY-001 daily report from e1_core.py globals (EVT, BASEL). Amendment 2: entry value EV = mean event outcome minus the
# pooled control mean (sum over events of control sums / sum of control counts). 95% interval: block bootstrap over
# calendar months of event dates (2,000 reps, seed 20261201); dates are nested in months, so this clusters by date.
# z = EV / bootstrap standard deviation.
import numpy as np, pandas as pd

def evb(df, m, freq="M", B=2000):
    e = df["e_" + m].values.astype(float); s = df["s_" + m].values.astype(float); n = df["n_" + m].values.astype(float)
    ok = np.isfinite(e)
    if ok.sum() < 5 or n.sum() == 0:
        return np.nan, np.nan, np.nan, np.nan
    key = pd.DatetimeIndex(df.date.values).to_period(freq); codes, _ = pd.factorize(key); J = codes.max() + 1
    Se = np.bincount(codes, weights=np.where(ok, e, 0)); Ne = np.bincount(codes, weights=ok.astype(float))
    Sc = np.bincount(codes, weights=s); Nc = np.bincount(codes, weights=n)
    mu = Se.sum() / Ne.sum() - Sc.sum() / Nc.sum()
    ix = np.random.default_rng(20261201).integers(0, J, size=(B, J))
    with np.errstate(invalid="ignore", divide="ignore"):
        bs = Se[ix].sum(1) / Ne[ix].sum(1) - Sc[ix].sum(1) / Nc[ix].sum(1)
    bs = bs[np.isfinite(bs)]
    return mu, np.percentile(bs, 2.5), np.percentile(bs, 97.5), bs.std()

def cell(df, m, freq="M", z=False, pct=False, dec=2):
    mu, lo, hi, sd = evb(df, m, freq)
    if not np.isfinite(mu):
        return "na"
    k = 100 if pct else 1; f = "{:+.0f}" if pct else "{:+.%df}" % dec
    s = "*" if (lo > 0 or hi < 0) else ""
    return (f.format(mu * k) + "[" + f.format(lo * k) + "," + f.format(hi * k) + "]" + s + (f" z{mu / sd:+.1f}" if z and sd > 0 else ""))

def cm(df, m):
    return df["s_" + m].sum() / max(df["n_" + m].sum(), 1)

E = EVT[EVT.nctl > 0]
o = ["ENTRY-001 daily. Units: event-date daily vol. EV = event mean minus pooled matched-control mean (same market, 12m sign, vol tercile, direction; controls from the 252 sessions after the event). * = month-block 95% interval excludes 0. P/H/UB/N05/R1A in percentage points."]
o.append("BASELINE always in 12m trend direction (mean F1/F5/F20/F60, net): " + " | ".join(
    f"{p} " + "/".join(f"{BASEL[BASEL.per == p if p != 'all' else BASEL.per.notna()][f'F{h}'].mean():+.3f}" for h in (1, 5, 20, 60)) for p in ("all", "10-16", "17-22", "23-26")))
for (typ, d), g in E.groupby(["typ", "d"], sort=False):
    nm = f"{typ}{'+' if d > 0 else '-'}"
    o.append(f"== {nm} n{len(g)} (10-16 {int((g.per == '10-16').sum())}, 17-22 {int((g.per == '17-22').sum())}, 23-26 {int((g.per == '23-26').sum())}), controls/event {g.nctl.mean():.0f}")
    o.append("  event/control mean F1,F5,F20,F60: " + " ".join(f"{g['e_F' + str(h)].mean():+.2f}/{cm(g, 'F' + str(h)):+.2f}" for h in (1, 5, 20, 60)))
    o.append("  EV all: " + " ".join(f"F{h} {cell(g, 'F' + str(h), z=True)}" for h in (1, 5, 20, 60)) + " | 3M blocks F20 " + cell(g, "F20", "Q") + " F60 " + cell(g, "F60", "Q"))
    for p in ("10-16", "17-22", "23-26"):
        gp = g[g.per == p]
        o.append(f"  {p}: " + " ".join(f"F{h} {cell(gp, 'F' + str(h))}" for h in (1, 5, 20, 60)))
    o.append("  EV excursions: " + " ".join(f"{m} {cell(g, m)}" for m in ("MFE5", "MAE5", "MFE20", "MAE20")) + " " + " ".join(f"{m} {cell(g, m, pct=True)}" for m in ("P5", "P20", "H5", "H20", "UB")))
    o.append(f"  hit +1u within 1/5/20/60 event {g.e_H1.mean():.0%}/{g.e_H5.mean():.0%}/{g.e_H20.mean():.0%}/{g.e_H60.mean():.0%} ctl {cm(g, 'H1'):.0%}/{cm(g, 'H5'):.0%}/{cm(g, 'H20'):.0%}/{cm(g, 'H60'):.0%}; mean bars to +1u (if reached) event {g.e_TT.mean():.1f} ctl {cm(g, 'TT'):.1f}")
    o.append("  side x class F5 | F20: " + "; ".join(f"{c} n{len(gc)} {cell(gc, 'F5')} | {cell(gc, 'F20')}" for c, gc in g.groupby("cls")))
    if typ in ("PB", "LR"):
        o.append(f"  [post-reg add 1] N05 event {g.e_N05.mean():.0%} ctl {cm(g, 'N05'):.0%} EV {cell(g, 'N05', pct=True)}; R1A event {g.e_R1A.mean():.0%} ctl {cm(g, 'R1A'):.0%} EV {cell(g, 'R1A', pct=True)}; joint EV {cell(g, 'J05', pct=True)}"
                 + " | R1A EV by period " + " ".join(f"{p} {cell(g[g.per == p], 'R1A', pct=True)}" for p in ("10-16", "17-22", "23-26")))
E1_REP_OUT = "\n".join(o)
print(E1_REP_OUT)
