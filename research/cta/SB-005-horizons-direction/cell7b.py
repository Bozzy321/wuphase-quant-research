# SB-005b (versioned correction, 2026-11-30). Uses run(), SIG, GROUPS from cell7 in the same kernel.
# Fixes: (1) per-class Sharpe NET of the c = 0.02 turnover cost (cell7 printed gross under a "net" label);
# (2) sleeve mix normalised by TRAILING 252-session volatility (cell7 used full-sample std, a look-ahead in weights);
# (3) long and short legs compared at matched PORTFOLIO risk: each leg's portfolio return scaled by its own trailing
#     63-session realised vol to a common target (cell7 compared legs in instrument risk units only).
import math
c = 0.02
def sr(x):
    x = x.dropna(); return x.mean() / x.std() * math.sqrt(252) if len(x) > 20 and x.std() > 0 else float("nan")
def per(x):
    return {k: sr(x.loc[a:b]) for k, (a, b) in {"11-15": ("2011-07", "2015-12"), "16-22": ("2016", "2022"), "23-26": ("2023", "2026-10")}.items()}
def runT(nm, mode="sym"):
    pnl, to = [], []
    for tk, (r, sig) in SIG.items():
        x = sig[nm].fillna(0.0)
        if mode == "long": x = x.clip(lower=0)
        if mode == "short": x = x.clip(upper=0)
        pnl.append((x.shift(1) * r).loc[S0:].rename(tk)); to.append(x.diff().abs().loc[S0:].rename(tk))
    return pd.concat(pnl, axis=1).fillna(0.0), pd.concat(to, axis=1).fillna(0.0)
out = []
out.append("== (1) by asset class, Sharpe gross / NET (c 0.02 per unit risk turnover), full period and 2023-26 ==")
for nm in ["TS60", "TS260", "TS12m-monthly", "BLEND20-260", "LONG"]:
    Pn, Tn = runT(nm)
    row = []
    for gcls, L in GROUPS.items():
        L = [k for k in L if k in Pn.columns]
        g_ = Pn[L].mean(axis=1); n_ = (Pn[L] - c * Tn[L]).mean(axis=1)
        row.append(f"{gcls} {sr(g_):+.2f}/{sr(n_):+.2f} ({per(n_)['23-26']:+.2f})")
    out.append(f"{nm:14s} " + " | ".join(row))
out.append("\n== (2) sleeve mix with trailing-vol weights (252 sessions, lagged one day), net ==")
sl = {}
for h in (20, 60, 130, 260):
    Pn, Tn = runT(f"TS{h}"); sl[h] = (Pn - c * Tn).mean(axis=1)
w = {h: 1.0 / sl[h].rolling(252).std().shift(1) for h in sl}
mix = sum(sl[h] * w[h] for h in sl) / 4
Pb, Tb = runT("BLEND20-260"); bl = (Pb - c * Tb).mean(axis=1)
out.append(f"trailing-vol sleeve mix 20-260 net SR {sr(mix):+.2f} (2023-26 {per(mix)['23-26']:+.2f}) vs netted blend net SR {sr(bl):+.2f} ({per(bl)['23-26']:+.2f})")
out.append("\n== (3) long vs short legs at matched portfolio risk (each leg scaled by trailing 63-session realised vol, lagged), net ==")
for nm in ["TS60", "TS260", "TS12m-monthly", "BLEND20-260"]:
    res = []
    for mode in ("long", "short"):
        Pn, Tn = runT(nm, mode); n_ = (Pn - c * Tn).mean(axis=1)
        s_ = n_ / n_.rolling(63).std().shift(1)
        res.append(f"{mode} {sr(s_):+.2f} (23-26 {per(s_)['23-26']:+.2f})")
    out.append(f"{nm:14s} " + "  ".join(res))
out.append("\n== (3b) by class, BLEND20-260 long vs short legs at matched risk, net ==")
for gcls, L in GROUPS.items():
    res = []
    for mode in ("long", "short"):
        Pn, Tn = runT("BLEND20-260", mode); L2 = [k for k in L if k in Pn.columns]
        n_ = (Pn[L2] - c * Tn[L2]).mean(axis=1); s_ = n_ / n_.rolling(63).std().shift(1)
        res.append(f"{mode} {sr(s_):+.2f} (23-26 {per(s_)['23-26']:+.2f})")
    out.append(f"  {gcls:7s} " + "  ".join(res))
SB005B_OUT = "\n".join(out)
print(SB005B_OUT)
