# MOVES-001 N1: random walks with volatility clustering (definitions.md section 4). No market data; run locally:
#   python3 -I m_null.py <path to m_core.py> <seeds> <out.txt>
# Prints, per state / cell / outcome, the mean and sd across seeds of the EV that the unchanged m_core machinery measures
# on martingale surrogates, plus episode counts by type. Ticks and multipliers are set so cost per sd is typical.
import sys, math, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
G = {}
exec(open(sys.argv[1]).read(), G)
seeds = int(sys.argv[2])


def synth(seed):
    rng = np.random.default_rng(9000 + seed); idx = pd.bdate_range("2008-01-01", "2026-10-30"); n = len(idx)
    zc = {g: rng.standard_t(4, n) / math.sqrt(2) for g in G["MGRP"]}
    out = {}
    for tk in G["MMK"]:
        z = math.sqrt(0.3) * zc[G["MCLS"][tk]] + math.sqrt(0.7) * rng.standard_t(4, n) / math.sqrt(2)
        h = np.empty(n); e = np.empty(n); h[0] = 1.0
        for i in range(n):
            if i:
                h[i] = 0.02 + 0.08 * e[i - 1] ** 2 + 0.90 * h[i - 1]
            e[i] = math.sqrt(h[i]) * z[i]
        c = 1000 + np.cumsum(e); o = np.r_[c[0], c[:-1]] + 0.2 * np.sqrt(h) * rng.standard_normal(n)
        hi = np.maximum(o, c) + 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n)); lo = np.minimum(o, c) - 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n))
        u = np.empty(n); u[0] = 0.0; eu = 0.2 * rng.standard_normal(n)
        for i in range(1, n):
            u[i] = 0.9 * u[i - 1] + eu[i]
        vol = np.exp(8 + 0.5 * np.log(h) + u)
        oi = np.exp(10 + np.cumsum(0.02 * rng.standard_normal(n)))
        sp = np.empty(n); sp[0] = 0.0; es = 0.001 * rng.standard_normal(n)
        for i in range(1, n):
            sp[i] = 0.98 * sp[i - 1] + es[i]
        df = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, vol=vol, oi=oi, spr=sp, roll=False), index=idx)
        if tk == "RTY":
            df = df[df.index >= "2017-07-01"]
        out[tk] = dict(df=df, tick=0.05, mult=2000.0)
    return out


R, EPC = [], []
for s in range(seeds):
    D = synth(s)
    PRE = {tk: G["prep"](tk, d["df"], d["tick"], d["mult"]) for tk, d in D.items()}
    G["cross"](PRE)
    REC = G["collect"](PRE)
    S = G["summarise"](REC, PRE, ci=False); S["seed"] = s; R.append(S)
    E = G["ep_table"](PRE)
    c = E.groupby(["per", "typ"]).size().rename("n").reset_index(); c["seed"] = s; EPC.append(c)
    c2 = pd.DataFrame([dict(per="all", typ=t, n=int((E.typ == t).sum()), seed=s) for t in ("abrupt", "mixed", "gradual")]); EPC.append(c2)
    EPC.append(pd.DataFrame([dict(per="all", typ="J3_median", n=float(E.J3.median()), seed=s), dict(per="all", typ="f5_mean", n=float(E.f5.mean()), seed=s),
                             dict(per="all", typ="jump10", n=float(E.jump10.mean()), seed=s), dict(per="all", typ="M_mean", n=float(E.M.mean()), seed=s)]))
    CT, Bk, Bo, SC = G["cta_by_type"](PRE)
    rows = [dict(per="cta", typ="book_usd_yr", n=Bk.sum() / 16.83 * SC), dict(per="cta", typ="ordinary_usd_yr", n=Bo.sum() / 16.83 * SC),
            dict(per="cta", typ="spans_usd_yr", n=(Bk.sum() - Bo.sum()) / 16.83 * SC)]
    for t_ in ("abrupt", "mixed", "gradual"):
        x = CT[CT.typ == t_]
        rows += [dict(per="cta_" + t_, typ="aligned", n=x.al.mean()), dict(per="cta_" + t_, typ="Fdir", n=x.fb.mean()), dict(per="cta_" + t_, typ="pre20", n=x.pre.mean()),
                 dict(per="cta_" + t_, typ="first5", n=x.first5.mean()), dict(per="cta_" + t_, typ="dev60", n=x.dev.mean()), dict(per="cta_" + t_, typ="span", n=x.span.mean()),
                 dict(per="cta_" + t_, typ="capture", n=x.dev.sum() / x.M.sum())]
    c3 = pd.DataFrame(rows); c3["seed"] = s; EPC.append(c3)
    print("seed", s, "episodes", len(E), flush=True)
R = pd.concat(R); A = R.groupby(["state", "cell", "out"]).agg(ev_m=("ev", "mean"), ev_s=("ev", "std"), n_m=("n", "mean"), ctl_m=("ctl", "mean")).reset_index()
C = pd.concat(EPC).groupby(["per", "typ"]).n.agg(["mean", "std"]).reset_index()
lines = [f"MOVES-001 N1 random walks with volatility clustering, {seeds} seeds. EV mean (sd across seeds); PS/PA in percentage points, F in vol units."]
for (s, cell), g in A.groupby(["state", "cell"], sort=False):
    lines.append(f"{s:6s} {cell:6s} " + " ".join(f"{r.out} {r.ev_m * (100 if r.out in ('PS', 'PA') else 1):+.3f}({r.ev_s * (100 if r.out in ('PS', 'PA') else 1):.3f}) n{r.n_m:.0f} ctl{r.ctl_m * (100 if r.out in ('PS', 'PA') else 1):.2f}" for r in g.itertuples()))
lines.append("episodes (mean over seeds, sd):")
for r in C.itertuples():
    lines.append(f"  {r.per} {r.typ} {r.mean:.3f} ({r.std:.3f})")
txt = "\n".join(lines)
open(sys.argv[3], "w").write(txt)
print(txt[:3000])
