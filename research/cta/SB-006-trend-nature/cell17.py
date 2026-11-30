# SB-006 cell 17: does the CHARACTER of a move, known at the time, change whether it continues?
# Uses SIG from cell7 (r = daily return in risk units, i.e. price change / lagged EWMA sigma), 20 markets, 2010-2026.
# For lookbacks L in (20, 60): z = sum r over L / sqrt(L) (move size in vol units); ER = |sum r| / sum |r| over L
# (efficiency: 1 = straight line, 0 = pure chop). Forward outcome: sign(z) x sum r over the next H = L sessions,
# divided by sqrt(H) (continuation in vol units; > 0 = the move kept going). Sampled every L/2 sessions per market.
# Buckets fixed in advance: |z| < 1, 1-2, > 2; ER terciles computed over the full sample (descriptive). Direction: up
# moves vs down moves (down = liquidation-type for long-biased assets). Also split by 2010-22 vs 2023-26.
rows = []
for tk, (r, sig) in SIG.items():
    r = r.dropna()
    a = r.abs()
    for L in (20, 60):
        s = r.rolling(L).sum(); sa = a.rolling(L).sum()
        fwd = r[::-1].rolling(L).sum()[::-1].shift(-1)
        idx = range(L, len(r) - L - 1, L // 2)
        for i in idx:
            z = s.iloc[i] / math.sqrt(L)
            if not np.isfinite(z) or sa.iloc[i] <= 0 or not np.isfinite(fwd.iloc[i]):
                continue
            rows.append(dict(tk=tk, cls=G[tk], L=L, d=r.index[i], z=z, er=abs(s.iloc[i]) / sa.iloc[i],
                             cont=np.sign(z) * fwd.iloc[i] / math.sqrt(L)))
T = pd.DataFrame(rows)
T["size"] = pd.cut(T.z.abs(), [0, 1, 2, 99], labels=["small<1", "mid1-2", "big>2"])
T["dir"] = np.where(T.z > 0, "up", "down")
T["era"] = np.where(T.d >= "2023-01-01", "23-26", "10-22")
out = []
def cell(d):
    if len(d) < 5 or d.cont.std() == 0:
        return "n/a"
    return f"{d.cont.mean():+.3f} (t {d.cont.mean() / (d.cont.std() / math.sqrt(len(d))):+.1f}, n {len(d)})"
for L in (20, 60):
    D = T[T.L == L].copy()
    D["erq"] = pd.qcut(D.er, 3, labels=["choppy", "mixed", "smooth"])
    out.append(f"== lookback = horizon = {L}: mean continuation in vol units (t ignores overlap across markets) ==")
    out.append("all " + cell(D))
    for sz in ["small<1", "mid1-2", "big>2"]:
        out.append(f"  size {sz:8s} " + " | ".join(f"{q} {cell(D[(D['size'] == sz) & (D.erq == q)])}" for q in ["choppy", "mixed", "smooth"]))
    for dr in ["up", "down"]:
        out.append(f"  dir {dr:4s} " + " | ".join(f"{c} {D[(D.dir == dr) & (D.cls == c)].cont.mean():+.2f}" for c in sorted(D.cls.unique())))
    for era in ["10-22", "23-26"]:
        E = D[D.era == era]
        out.append(f"  era {era} big&smooth {cell(E[(E['size'] == 'big>2') & (E.erq == 'smooth')])} | small&choppy {cell(E[(E['size'] == 'small<1') & (E.erq == 'choppy')])}")
SB006_OUT = "\n".join(out)
print(SB006_OUT)
