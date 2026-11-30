# SB-009 cell 22 (H-PAYOFF-001, exploratory, research node). Probe and scale versus full-size entry, same direction rule.
# Direction d = sign of BLEND20-260 (cell7 SIG; risk units). Episode starts when d changes. Progress p = cumulative
# d x r since the episode start (vol units, point in time, known at the close). Sizes fixed in advance:
# FULL: |x| = 1 throughout. PROBE: |x| = 1/3 while p < 1, 2/3 while 1 <= p < 2, 1 once p >= 2 (never reduced again
# within the episode: uncapped participation). Positions apply from the next session. Cost 0.02 per unit of |change|.
# Portfolio = equal-risk average over 20 markets. Controls FIX13 and FIX23 hold 1/3 and 2/3 of full size throughout, to
# separate conditional scaling from simply carrying less risk. Full-sample volatility matching below is DESCRIPTIVE only;
# executable conclusions need point-in-time risk scaling (next step). Simplified: sign of the blend, not the A2-D lifecycle.
import math
def sim(rule):
    P, T = [], []
    for tk, (r, sig) in SIG.items():
        d = np.sign(sig["BLEND20-260"].fillna(0.0)).values; rv = r.fillna(0.0).values
        x = np.zeros(len(rv)); prog = 0.0; lvl = 0.0
        for i in range(1, len(rv)):
            if d[i] != d[i - 1]:
                prog, lvl = 0.0, 0.0
            else:
                prog += d[i] * rv[i]
            if rule == "FULL":
                lvl = 1.0
            elif rule == "FIX13":
                lvl = 1 / 3
            elif rule == "FIX23":
                lvl = 2 / 3
            else:
                lvl = max(lvl, 1 / 3 if prog < 1 else (2 / 3 if prog < 2 else 1.0))
            x[i] = d[i] * lvl
        xs = pd.Series(x, index=r.index)
        P.append((xs.shift(1) * r).loc[S0:].rename(tk)); T.append(xs.diff().abs().loc[S0:].rename(tk))
    return pd.concat(P, axis=1).fillna(0.0).mean(axis=1), pd.concat(T, axis=1).fillna(0.0).mean(axis=1), pd.concat(P, axis=1).fillna(0.0)
out = []
for rule in ("FULL", "FIX13", "FIX23", "PROBE"):
    g, t, Pn = sim(rule); n = g - 0.02 * t
    sr_ = lambda x: x.mean() / x.std() * math.sqrt(252)
    yr = n.groupby(n.index.year).sum()
    out.append(f"{rule:5s} net SR {sr_(n):+.2f} | 2011-22 {sr_(n.loc[:'2022']):+.2f} | 2023-26 {sr_(n.loc['2023':]):+.2f} | "
               f"turnover {t.mean():.4f} | mean |exposure| proxy {g.std() * math.sqrt(252):.3f} | worst year {yr.min():+.2f} | yrs+ {(yr > 0).mean():.0%}")
    if rule == "FULL":
        nF = n
    else:
        dlt = (n / n.std()) - (nF / nF.std())
        out.append(f"PROBE minus FULL at equal volatility: {dlt.mean() * 252:+.3f} risk units a year, t {dlt.mean() / dlt.std() * math.sqrt(len(dlt)):+.2f} (daily, not clustered)")
SB009_OUT = "\n".join(out)
print(SB009_OUT)
