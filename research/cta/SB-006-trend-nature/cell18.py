# SB-006b cell 18 (H-EFFICIENCY-001 step 1): are A2-D's failed entries concentrated in inefficient moves, beyond size?
# EPS: A2-D (BD2, 2009-2026, all 20 markets) position episodes from the QC order list: [market, decision date UTC of the
# entry order, decision date of the exit, side]. Uses SIG (cell7): r = price change / lagged EWMA sigma (risk units).
# At each entry, using data up to the decision day only: z_L = sum r over L / sqrt(L), ERr_L = |sum r| / sum |r| over L
# (risk-normalised efficiency). Identity to keep in mind: with r normalised by sigma, sum|r| is about 0.8 L, so ERr is
# close to |z| / (0.8 sqrt(L)); the part of ERr NOT explained by |z| is mostly "volatility inside the window versus
# the sigma used to normalise it". So the test is on ER residuals within |z| bins, not on raw ER.
# Outcome per episode: sessions alive; failed = alive <= 20 sessions; survived = alive >= 60 sessions.
# Inference: differences computed per market, then mean and t across the 20 markets (market-clustered).
import math
R_ = {tk: SIG[tk][0].dropna() for tk in SIG}
rows = []
for mk, d0, d1, s in EPS:
    r = R_.get(mk)
    if r is None:
        continue
    dd = (pd.Timestamp(d0) - pd.Timedelta(hours=5)).normalize()
    i = r.index.searchsorted(dd, side="right") - 1
    if i < 60:
        continue
    j = len(r) - 1 if d1 is None else r.index.searchsorted((pd.Timestamp(d1) - pd.Timedelta(hours=5)).normalize(), side="right") - 1
    alive = max(j - i, 1)
    row = dict(mk=mk, d=r.index[i], s=s, alive=alive, open=d1 is None)
    for L in (20, 60):
        w = r.iloc[i - L + 1:i + 1]
        row[f"z{L}"] = w.sum() / math.sqrt(L)
        row[f"er{L}"] = abs(w.sum()) / w.abs().sum() if w.abs().sum() > 0 else np.nan
        row[f"al{L}"] = np.sign(w.sum()) == s            # entry in the direction of the past move?
    rows.append(row)
A = pd.DataFrame(rows)
A["failed"] = (A.alive <= 20) & ~A.open
A["surv60"] = A.alive >= 60
for L in (20, 60):
    A[f"zb{L}"] = pd.cut(A[f"z{L}"].abs(), [0, 0.5, 1, 1.5, 2, 99])
    A[f"res{L}"] = A[f"er{L}"] - A.groupby(f"zb{L}")[f"er{L}"].transform("median")   # ER beyond what size implies
out = [f"episodes {len(A)} (open at end {int(A.open.sum())}); failed (<=20 sessions) {A.failed.mean():.2f}; survived 60+ {A.surv60.mean():.2f}"]
def clus(x):
    x = x.dropna()
    return f"{x.mean():+.3f} (t {x.mean() / (x.std() / math.sqrt(len(x))):+.1f}, markets {len(x)})" if len(x) > 2 and x.std() > 0 else "n/a"
for L in (20, 60):
    out.append(f"== window {L} ==")
    out.append(f"entries aligned with the past move: {A[f'al{L}'].mean():.2f}")
    out.append(f"corr(ER, |z|) {A[f'er{L}'].corr(A[f'z{L}'].abs()):.2f}")
    g = A.groupby("mk")
    d_raw = g.apply(lambda x: x[x.failed][f"er{L}"].mean() - x[x.surv60][f"er{L}"].mean())
    d_res = g.apply(lambda x: x[x.failed][f"res{L}"].mean() - x[x.surv60][f"res{L}"].mean())
    d_z = g.apply(lambda x: x[x.failed][f"z{L}"].abs().mean() - x[x.surv60][f"z{L}"].abs().mean())
    out.append(f"failed minus survived, per market: raw ER {clus(d_raw)} | ER residual given |z| {clus(d_res)} | |z| {clus(d_z)}")
    A[f"rq{L}"] = A.groupby(f"zb{L}")[f"res{L}"].transform(lambda x: pd.qcut(x.rank(method='first'), 3, labels=False))
    for q, nm in enumerate(["low-res", "mid-res", "high-res"]):
        sub = A[A[f"rq{L}"] == q]
        out.append(f"  {nm}: failed {sub.failed.mean():.2f} survived60 {sub.surv60.mean():.2f} n {len(sub)}")
    for era, E in (("2010-22", A[A.d < "2023-01-01"]), ("2023-26", A[A.d >= "2023-01-01"])):
        out.append(f"  {era}: failed share low-res {E[E[f'rq{L}'] == 0].failed.mean():.2f} vs high-res {E[E[f'rq{L}'] == 2].failed.mean():.2f} (n {len(E)})")
SB006B_OUT = "\n".join(out)
print(SB006B_OUT)
