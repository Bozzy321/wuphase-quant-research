# Why did trend returns weaken after 2010? Own-data part (research node, exploratory; needs wp_load.py globals).
# Only 2009-06 onward is read (2007-2009 reserved), so own data can only compare sub-periods inside 2010-2026; the
# 1985-2009 contrast comes from the AQR factor file (research/history/AQR-TSMOM/results.md).
# Monthly panel per market (month-end, 21-session steps): R12 = sum r over the past 252 sessions / sqrt(252) (trend
# size in vol units), N1 = sum r over the next 21 sessions / sqrt(21). TSMOM month return = sign(R12) x N1.
# Decomposition of its mean: E[sign(R12) N1] = corr-like persistence; reported with mean |R12| (how big the trends
# were), share of months with |R12| >= 1, the slope of N1 on R12, average pairwise correlation of daily r across the 20
# markets (diversification), and the 12-month rule's Sharpe by period (cell7 TS12m-monthly in risk units, net 0.02).
rows = []
for tk, (r, sig) in SIG.items():
    r = r.dropna(); cs = np.concatenate([[0.0], np.cumsum(r.values)]); idx = r.index
    for i in range(252, len(r) - 21, 21):
        R12 = (cs[i + 1] - cs[i + 1 - 252]) / math.sqrt(252); N1 = (cs[i + 22] - cs[i + 1]) / math.sqrt(21)
        rows.append(dict(tk=tk, cls=G[tk], d=idx[i], R12=R12, N1=N1))
M = pd.DataFrame(rows); M["ts"] = np.sign(M.R12) * M.N1
PER = {"2010-15": ("2010-06", "2015-12"), "2016-22": ("2016-01", "2022-12"), "2023-26": ("2023-01", "2026-10")}
RD = pd.DataFrame({tk: SIG[tk][0] for tk in SIG})
out = ["period | TSMOM month mean (vol units, t across markets) | mean |R12| | share |R12|>=1 | slope N1 on R12 | mean pairwise corr of daily r | TS12m-monthly net SR"]
for k, (a, b) in PER.items():
    x = M[(M.d >= a) & (M.d <= b)]; pm = x.groupby("tk").ts.mean()
    sl = np.polyfit(x.R12, x.N1, 1)[0]
    C = RD.loc[a:b].corr().values; pc = C[np.triu_indices_from(C, 1)]; pc = np.nanmean(pc)
    n = 0.0; cnt = 0; acc = []
    for tk, (r, sig) in SIG.items():
        s_ = sig["TS12m-monthly"].fillna(0.0); g = (s_.shift(1) * r).loc[a:b] - 0.02 * s_.diff().abs().loc[a:b]; acc.append(g.rename(tk))
    pn = pd.concat(acc, axis=1).fillna(0.0).mean(axis=1); srv = pn.mean() / pn.std() * math.sqrt(252)
    out.append(f"{k} | {pm.mean():+.3f} (t {pm.mean() / (pm.std() / math.sqrt(len(pm))):+.1f}) | {x.R12.abs().mean():.2f} | {(x.R12.abs() >= 1).mean():.0%} | {sl:+.3f} | {pc:+.3f} | {srv:+.2f}")
out.append("by class, TSMOM month mean 2010-15 / 2016-22 / 2023-26 and mean |R12| per period:")
for c in GROUPS:
    out.append(f"  {c:7s} " + " / ".join(f"{M[(M.cls == c) & (M.d >= a) & (M.d <= b)].ts.mean():+.3f}" for a, b in PER.values())
               + " | |R12| " + " / ".join(f"{M[(M.cls == c) & (M.d >= a) & (M.d <= b)].R12.abs().mean():.2f}" for a, b in PER.values()))
# persistence conditional on trend size: is the problem fewer big trends, or big trends that stop paying?
out.append("TSMOM month mean by |R12| bucket (all markets): <0.5 / 0.5-1 / 1-1.5 / >=1.5, per period (n)")
for k, (a, b) in PER.items():
    x = M[(M.d >= a) & (M.d <= b)]; cells = []
    for lo, hi in ((0, .5), (.5, 1), (1, 1.5), (1.5, 99)):
        y = x[(x.R12.abs() >= lo) & (x.R12.abs() < hi)]; cells.append(f"{y.ts.mean():+.3f} ({len(y)})")
    out.append(f"  {k} " + " / ".join(cells))
TW_OUT = "\n".join(out)
print(TW_OUT)
