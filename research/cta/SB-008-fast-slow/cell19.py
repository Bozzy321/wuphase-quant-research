# SB-008 cell 19 (H-FASTSLOW-001, exploratory): fast versus slow direction, agreement and disagreement.
# Uses SIG (cell7): r = daily price change / lagged EWMA sigma, 20 markets, 2010 to 2026-10. All point in time.
# Slow direction S = sign(sum r over 250 sessions); fast direction Fd = sign(sum r over 20); depth z20 = sum r over 20 /
# sqrt(20). States: bull aligned (S+, F+), bear aligned (S-, F-), fast-up in slow-down (S-, F+), fast-down in slow-up (S+, F-).
# Outcomes from t+1 (vol units, sum r / sqrt(h)): R_h in the SLOW direction for h = 5, 20, 60, 120; MAE20 = worst
# cumulative return in the slow direction over the next 20 sessions; flip60 = slow direction changes within 60 sessions.
# Sampling every 5 sessions. Inference: mean per market, then mean and t across the 20 markets (cluster by market).
# Fixed splits (not fitted): disagreement depth |z20| < 1 versus >= 1.5; 60-session direction agreeing with fast or slow.
import math
H = (5, 20, 60, 120)
rows = []
for tk, (r, sig) in SIG.items():
    r = r.dropna(); n = len(r); v = r.values; cs = np.concatenate([[0.0], np.cumsum(v)])
    for i in range(250, n - 121, 5):
        s250 = cs[i + 1] - cs[i + 1 - 250]; s20 = cs[i + 1] - cs[i + 1 - 20]; s60 = cs[i + 1] - cs[i + 1 - 60]
        S, F = np.sign(s250), np.sign(s20)
        if S == 0 or F == 0:
            continue
        row = dict(tk=tk, cls=G[tk], d=r.index[i], S=S, F=F, z20=s20 / math.sqrt(20), a60=np.sign(s60))
        for h in H:
            row[f"R{h}"] = S * (cs[i + 1 + h] - cs[i + 1]) / math.sqrt(h)
        path = S * (cs[i + 2:i + 22] - cs[i + 1])
        row["MAE20"] = min(0.0, path.min()) / math.sqrt(20)
        fut = cs[i + 2:i + 62] - np.array([cs[j + 1 - 250] for j in range(i + 1, i + 61)])
        row["flip60"] = bool((np.sign(fut) != S).any())
        rows.append(row)
X = pd.DataFrame(rows)
X["state"] = np.select([(X.S > 0) & (X.F > 0), (X.S < 0) & (X.F < 0), (X.S < 0) & (X.F > 0), (X.S > 0) & (X.F < 0)],
                       ["bull aligned", "bear aligned", "fast-up in slow-down", "fast-down in slow-up"])
X["era"] = np.where(X.d >= "2023-01-01", "23-26", "10-22")
def cl(x, col):
    m = x.groupby("tk")[col].mean().dropna()
    return f"{m.mean():+.3f}({m.mean() / (m.std() / math.sqrt(len(m))):+.1f})" if len(m) > 3 and m.std() > 0 else "n/a"
out = ["== slow-direction outcome by state: mean (t across markets); R in vol units; share of samples =="]
for st in ["bull aligned", "bear aligned", "fast-up in slow-down", "fast-down in slow-up"]:
    D = X[X.state == st]
    out.append(f"{st:22s} share {len(D) / len(X):.2f} | " + " ".join(f"R{h} {cl(D, f'R{h}')}" for h in H)
               + f" | MAE20 {D.MAE20.mean():+.2f} flip60 {D.flip60.mean():.2f}")
out.append("== disagreement states split by depth and by the 60-session direction (slow-direction outcomes) ==")
for st in ["fast-up in slow-down", "fast-down in slow-up"]:
    D = X[X.state == st]
    for nm, sub in (("shallow |z20|<1", D[D.z20.abs() < 1]), ("deep |z20|>=1.5", D[D.z20.abs() >= 1.5]),
                    ("60d sides with fast", D[D.a60 == D.F]), ("60d sides with slow", D[D.a60 == D.S])):
        out.append(f"  {st:22s} {nm:20s} n {len(sub):5d} R20 {cl(sub, 'R20')} R60 {cl(sub, 'R60')} R120 {cl(sub, 'R120')} flip60 {sub.flip60.mean():.2f}")
out.append("== by era, R60 in slow direction ==")
for st in ["bull aligned", "bear aligned", "fast-up in slow-down", "fast-down in slow-up"]:
    out.append(f"  {st:22s} " + " | ".join(f"{e} {cl(X[(X.state == st) & (X.era == e)], 'R60')}" for e in ["10-22", "23-26"]))
out.append("== by class, R60 in slow direction (aligned bull / aligned bear / fast-up in down / fast-down in up) ==")
for c in sorted(X.cls.unique()):
    C = X[X.cls == c]
    out.append(f"  {c:7s} " + " / ".join(f"{C[C.state == st].R60.mean():+.2f}" for st in ["bull aligned", "bear aligned", "fast-up in slow-down", "fast-down in slow-up"]))
SB008_OUT = "\n".join(out)
print(SB008_OUT)
