# ENTRY-001 permission, not obligation (registration section; window W = 20 sessions fixed in advance). Needs e1_core
# and e1_rep globals. Flip: 12m sign changes, no other flip in the previous 20 sessions. Immediate entry at the next open
# versus waiting for the first setup X (in the new direction, event date in t..t+20; none = no position, return 0).
# Common exit at the close of t+60 and t+120; vol units of sd at the flip; net of 3 ticks round trip.
import numpy as np, pandas as pd
def bmean(x, dts, B=2000):
    x = np.asarray(x, float); ok = np.isfinite(x)
    if ok.sum() < 5:
        return np.nan, np.nan, np.nan
    x = x[ok]; codes, _ = pd.factorize(pd.DatetimeIndex(np.asarray(dts)[ok]).to_period("M"))
    S = np.bincount(codes, weights=x); N = np.bincount(codes).astype(float); J = len(S)
    ix = np.random.default_rng(20261201).integers(0, J, size=(B, J)); bs = S[ix].sum(1) / N[ix].sum(1)
    return x.mean(), np.percentile(bs, 2.5), np.percentile(bs, 97.5)
def fm(t3):
    m, lo, hi = t3
    return "na" if not np.isfinite(m) else f"{m:+.2f}[{lo:+.2f},{hi:+.2f}]" + ("*" if lo > 0 or hi < 0 else "")
PR = []
for tk in EMK:
    P = EPRE[tk]; T = P["T12"]; n = P["n"]; C, O, sd, cst = P["C"], P["O"], P["sd"], P["cst"]; last = -10 ** 9
    for t in range(1, n):
        if not (np.isfinite(T[t]) and np.isfinite(T[t - 1]) and T[t] != 0 and T[t - 1] != 0 and T[t] != T[t - 1]):
            continue
        ok = (t - last > 20) and P["valid"][t]; last = t
        if not ok:
            continue
        d = int(T[t]); first = {}
        for typ in TYPES:
            e = np.flatnonzero(P["ev"][(typ, d)][t:t + 21])
            first[typ] = t + int(e[0]) if len(e) else None
        fa = [v for v in first.values() if v is not None]; first["ANY"] = min(fa) if fa else None
        for X in (60, 120):
            if t + X >= n:
                continue
            r = dict(tk=tk, cls=ECLS[tk], date=P["dates"][t], d=d, X=X, imm=d * (C[t + X] - O[t + 1]) / sd[t] - cst[t])
            for k, e in first.items():
                r["has_" + k] = e is not None
                r["w_" + k] = (d * (C[t + X] - O[e + 1]) / sd[t] - cst[t]) if e is not None else 0.0
            PR.append(r)
PR = pd.DataFrame(PR); PR["per"] = per_of(PR.date)
o = ["ENTRY-001 permission vs obligation: 12m sign flips (no other flip in prior 20 sessions); immediate vs wait up to 20 sessions for the first setup; exit at flip+X; vol units; diff = wait minus immediate (month-block 95%)."]
for X in (60, 120):
    q = PR[PR.X == X]
    o.append(f"== exit flip+{X}: flips {len(q)} (long {int((q.d > 0).sum())}, short {int((q.d < 0).sum())}); immediate mean {fm(bmean(q.imm, q.date))}; by period " + " ".join(f"{p} {fm(bmean(q[q.per == p].imm, q[q.per == p].date))}" for p in ("10-16", "17-22", "23-26")))
    for k in TYPES + ("ANY",):
        h = q["has_" + k]; diff = q["w_" + k] - q.imm
        o.append(f"  {k}: setup came {h.mean():.0%}; wait {q['w_' + k].mean():+.2f}; diff {fm(bmean(diff, q.date))}; if came imm {q.imm[h].mean():+.2f} vs wait {q['w_' + k][h].mean():+.2f}; if never came imm earned {q.imm[~h].mean():+.2f} (n{int((~h).sum())})"
                 + " | diff by period " + " ".join(f"{p} {fm(bmean(diff[q.per == p], q.date[q.per == p]))}" for p in ("10-16", "17-22", "23-26"))
                 + f" | long {fm(bmean(diff[q.d > 0], q.date[q.d > 0]))} short {fm(bmean(diff[q.d < 0], q.date[q.d < 0]))}")
E1_PERM_OUT = "\n".join(o)
print(E1_PERM_OUT)
