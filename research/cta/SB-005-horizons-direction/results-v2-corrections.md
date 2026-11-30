# SB-005 v2: versioned corrections (2026-11-30). Code cell7b.py plus a short part 2 (tail columns; inf guard).
Same data, same rules, same c = 0.02 cost proxy. The original results.md stays as written; this file supersedes the
three items below. Limitation that remains in both versions: turnover is charged only on changes of the signal in
risk units, not on contract resizing for volatility (the H-SLOWFREQ-001 native runs measure the real burden).

## (1) Asset-class table: the original printed GROSS Sharpe under a "net" label. Gross / net (net 2023-26):
| Rule | equity | rates | fx | metals | energy | ags |
|---|---|---|---|---|---|---|
| TS60 | +0.29/+0.25 (+0.19) | +0.27/+0.23 (-0.23) | +0.40/+0.36 (-0.72) | +0.14/+0.09 (-0.05) | +0.19/+0.14 (-0.70) | -0.23/-0.28 (-1.25) |
| TS260 | +0.37/+0.35 (+0.45) | +0.32/+0.30 (-0.30) | +0.33/+0.31 (-0.14) | +0.25/+0.22 (+0.73) | +0.19/+0.17 (-0.78) | +0.21/+0.19 (+0.04) |
| TS12m monthly | +0.43/+0.43 (+0.69) | +0.28/+0.27 (-0.25) | +0.33/+0.32 (+0.00) | +0.24/+0.23 (+0.87) | +0.38/+0.38 (-0.08) | +0.13/+0.12 (+0.19) |
| BLEND20-260 | +0.35/+0.30 (+0.21) | +0.29/+0.24 (-0.70) | +0.35/+0.30 (-0.78) | +0.19/+0.13 (+0.35) | +0.35/+0.29 (-0.67) | +0.04/-0.03 (-0.47) |
| LONG | +0.67 (+0.88) | +0.06 (-0.29) | -0.58 (-0.24) | +0.41 (+1.11) | -0.15 (+0.26) | +0.21 (-0.40) |
Reading: costs take 0.01 to 0.06 of Sharpe per class at this cost level; the class ranking is unchanged. In 2023-26 the
slow monthly rule was positive or flat in four classes and lost in rates; the blend lost in rates, FX, energy and ags.

## (2) Sleeves: the original normalised each sleeve by its full-sample volatility (look-ahead in the weights)
With trailing 252-session volatility (lagged one day), net: sleeve mix 20-260 Sharpe +0.51 (2023-26 -0.51) against the
netted blend +0.44 (-0.58). The original "identical" becomes "sleeves slightly ahead, +0.07, within noise". H-SLEEVES-001
stays archived as a standalone idea; allocation across horizons stays a Stream C idea.

## (3) Long and short legs at matched portfolio risk (each leg's portfolio return scaled by its trailing 63-session
realised volatility, lagged), net
| Rule | long (2023-26) | short (2023-26) |
|---|---|---|
| TS60 | +0.43 (-0.09) | +0.05 (-0.77) |
| TS260 | +0.58 (+0.39) | +0.25 (-0.16) |
| TS12m monthly | +0.62 (+0.61) | +0.27 (+0.16) |
| BLEND20-260 | +0.49 (-0.07) | +0.20 (-0.62) |
Long legs remain stronger at matched portfolio risk, and the gap is largest at medium speed. Class-level matched-risk
legs (BLEND): equity long +0.60 / short -0.30, rates -0.31 / -0.11, fx +0.05 / +0.42, metals +0.29 / +0.02, energy
+0.11 / +0.04, ags +0.23 / -0.04. Caveat: class legs are often flat for long spells, so trailing-volatility scaling
gives very large weights at re-entry; the class-level leg figures are unreliable (rates shows both legs negative
while the symmetric rates rule is positive, a sign of that artefact). Use the portfolio-level rows.
Reading for direction (mandate s6): the long advantage follows class drift (equity, metals long; FX short in a strong
dollar era). No universal long bias is justified; any asymmetric policy must be conditioned on something known at the
time (carry, structural drift estimate), not on the class label from hindsight.
