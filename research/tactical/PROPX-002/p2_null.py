# PROPX-002 N1: random walks with volatility clustering (MOVES-001 m_null specification unchanged: Student t(4), GARCH(1,1)
# 0.02/0.08/0.90, class factor about 0.3 within class, opens = previous close plus noise), on the PROPX-002 market set and
# its real data spans. No market data; run locally:
#   python3 -I p2_null.py <m_core.py> <p2_core.py> <seeds> <out.txt>
import sys, math, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
G = {"MCORE": sys.argv[1]}
exec(open(sys.argv[2]).read(), G)
seeds = int(sys.argv[3])
SPAN = {"GE": (None, "2023-03-31")}


def synth(seed):
    rng = np.random.default_rng(9100 + seed); idx = pd.bdate_range("2008-01-01", "2026-10-30"); n = len(idx)
    cls = sorted(set(G["P2CLS"].values()))
    zc = {g: rng.standard_t(4, n) / math.sqrt(2) for g in cls}
    out = {}
    for tk in G["P2MK"]:
        z = math.sqrt(0.3) * zc[G["P2CLS"][tk]] + math.sqrt(0.7) * rng.standard_t(4, n) / math.sqrt(2)
        h = np.empty(n); e = np.empty(n); h[0] = 1.0
        for i in range(n):
            if i:
                h[i] = 0.02 + 0.08 * e[i - 1] ** 2 + 0.90 * h[i - 1]
            e[i] = math.sqrt(h[i]) * z[i]
        c = 1000 + np.cumsum(e); o = np.r_[c[0], c[:-1]] + 0.2 * np.sqrt(h) * rng.standard_normal(n)
        hi = np.maximum(o, c) + 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n)); lo = np.minimum(o, c) - 0.5 * np.sqrt(h) * np.abs(rng.standard_normal(n))
        df = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, vol=np.nan, oi=np.nan, spr=np.nan, roll=False), index=idx)
        a, b = SPAN.get(tk, (None, None))
        if a:
            df = df[df.index >= a]
        if b:
            df = df[df.index <= b]
        out[tk] = dict(df=df, tick=0.05, mult=2000.0)
    return out


R = []
for s in range(seeds):
    D = synth(s)
    PRE = {tk: G["prep"](tk, d["df"], d["tick"], d["mult"]) for tk, d in D.items()}
    pr = G["pstates"](PRE)
    S = G["summarise2"](G["collect2"](PRE, pr), ci=False, outs=("F20", "F60")); S["seed"] = s; R.append(S)
    print("seed", s, flush=True)
A = pd.concat(R).groupby(["grp", "cell", "out"], sort=False).agg(ev_m=("ev", "mean"), ev_s=("ev", "std"), n_m=("n", "mean")).reset_index()
lines = [f"PROPX-002 N1 random walks with volatility clustering, {seeds} seeds: EV mean (sd across seeds) n mean"]
for r in A.itertuples():
    lines.append(f"{r.grp:9s} {r.cell:6s} {r.out} {r.ev_m:+.3f}({r.ev_s:.3f}) n{r.n_m:.0f}")
open(sys.argv[4], "w").write("\n".join(lines))
print("\n".join(lines)[:2000])
