# SB-005 horizons, long/short legs, classical benchmarks, sleeves vs blend (EXPLORATORY, research node, 2026-11-30)

Code cell7.py. 20 discovery markets, QC continuous futures (BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY), data read from
2009-06-01 only (2007-01..2009-05 is reserved and was not read), statistics 2011-07-01 to 2026-10-31 (520-session warm-up).
All of this is inspected data, including 2023-2026, which is used here for diagnosis only.
Model: continuous positions in risk units (signal / sigma, sigma = EWMA alpha 1/61), one market at a time, equal-risk
average across markets, no contracts, no covariance or IDM, cost proxy c = 0.02 per unit change in risk units. Fixed
textbook rules, each reported once. Sharpe ratios are for this simplified portfolio and are not LEAN results.

## All variants (Sharpe gross / net; turnover per day; net Sharpe by period; % positive years; worst rolling 3-year
Sharpe; max drawdown in annual-vol units; longest underwater spell in sessions)
| Rule | SR gross / net | TO | 2011-15 | 2016-22 | 2023-26 | yrs + | worst 3y | maxDD | underwater |
|---|---|---|---|---|---|---|---|---|---|
| TS5 | +0.05 / -0.29 | 0.381 | -0.50 | -0.06 | -0.50 | 44% | -1.11 | -5.89 | 3932 |
| TS10 | -0.10 / -0.33 | 0.271 | -0.51 | -0.16 | -0.50 | 44% | -1.58 | -6.61 | 3893 |
| TS20 | +0.19 / +0.02 | 0.191 | +0.16 | +0.20 | -0.47 | 38% | -0.93 | -2.82 | 1525 |
| TS60 | +0.43 / +0.33 | 0.110 | +0.44 | +0.84 | -0.79 | 56% | -1.26 | -4.18 | 1060 |
| TS130 | +0.52 / +0.46 | 0.072 | +0.65 | +0.87 | -0.62 | 62% | -1.31 | -4.19 | 1043 |
| TS260 | +0.62 / +0.58 | 0.044 | +0.96 | +0.60 | +0.16 | 69% | -0.63 | -2.34 | 711 |
| TS520 | +0.43 / +0.40 | 0.031 | +0.75 | +0.40 | +0.04 | 62% | -0.29 | -1.65 | 563 |
| TS 12-month, monthly rebalance | +0.65 / +0.64 | 0.010 | +0.94 | +0.51 | +0.61 | 75% | -0.63 | -2.53 | 728 |
| Donchian 100 | +0.40 / +0.39 | 0.012 | +0.51 | +0.91 | -0.76 | 62% | -1.46 | -4.87 | 1043 |
| MA 50/200 | +0.35 / +0.34 | 0.013 | +0.36 | +0.71 | -0.47 | 69% | -1.01 | -3.36 | 1243 |
| Price vs MA200 | +0.49 / +0.43 | 0.065 | +0.43 | +0.90 | -0.56 | 62% | -1.29 | -3.89 | 1270 |
| Blend of TS20/60/130/260 (A2-D-like speeds) | +0.56 / +0.44 | 0.101 | +0.71 | +0.78 | -0.58 | 50% | -1.17 | -3.41 | 1060 |
| Passive long (risk-scaled) | +0.21 / +0.21 | 0 | -0.30 | +0.38 | +0.41 | 56% | -0.77 | -2.97 | 1421 |

## Long and short legs (net Sharpe, each leg alone; in brackets 2023-26)
TS20 long +0.26 (+0.04), short -0.22 (-0.63) | TS60 long +0.38 (-0.14), short +0.06 (-0.86) | TS260 long +0.53 (+0.41),
short +0.21 (-0.28) | TS520 long +0.38 (+0.34), short +0.09 (-0.31) | TS12m monthly long +0.55 (+0.62), short +0.26
(+0.01) | Donchian 100 long +0.41 (-0.12), short +0.10 (-0.91) | Blend long +0.46 (-0.11), short +0.15 (-0.68).
Drift check: regressions of TS60, TS260, TS12m-monthly and the blend on passive long give betas -0.04 to +0.03 and
correlations below 0.05. The trend P&L is not passive drift in disguise at the portfolio level.
By asset class (net Sharpe TS60 / TS260 / blend / passive long; blend long leg and short leg, gross):
equity +0.29 / +0.37 / +0.35 / +0.67, long +0.58 short -0.29; rates +0.27 / +0.32 / +0.29 / +0.06, long +0.19 short
+0.22; fx +0.40 / +0.33 / +0.35 / -0.58, long -0.21 short +0.53; metals +0.14 / +0.25 / +0.19 / +0.41, long +0.32 short
-0.13; energy +0.19 / +0.19 / +0.35 / -0.15, long +0.20 short +0.29; ags -0.23 / +0.21 / +0.04 / +0.21, long +0.23
short -0.23.

## Horizon sleeves
Correlation of sleeve returns: adjacent horizons 0.53-0.68 (60-130 0.65, 130-260 0.68, 260-520 0.59); 5 vs 260 0.06,
5 vs 520 0.00. Equal-risk mix of the 20/60/130/260 sleeves: Sharpe +0.56, identical to the netted blend (+0.56). Adding
the 5, 10 and 520 sleeves lowers it to +0.46.

## Reading (exploratory; decisions per mandate s10)
1. Horizon. Before costs, value rises with lookback up to about one year, then flattens (TS520 below TS260). Horizons of
   5-10 sessions lose after costs throughout, and 20 sessions is near zero. CONTINUE: slow signals carry the value in
   this universe. ARCHIVE fast standalone sleeves (5-20) as directional strategies at this cost level.
2. Decision frequency is a first-order effect. Twelve-month momentum rebalanced monthly (turnover 0.010) has the best
   net Sharpe (+0.64), the most positive years (75%) and the only clearly positive 2023-26 result (+0.61). The daily
   TS260 is +0.16 in the same period with four times the turnover. This is one variant among thirteen, so it is a
   hypothesis, not a finding: H-SLOWFREQ-001, slow signals with infrequent decisions.
3. Recent failure. In 2023-26 almost every rule with a horizon of 130 sessions or less lost (-0.47 to -0.79), and so did
   the A2-D-like blend (-0.58), while the passive long (+0.41), the slowest signals (TS260 +0.16, TS520 +0.04) and the
   monthly 12-month rule (+0.61) did not. That matches the external picture: SG Trend Index fell about 20% from May 2024
   to May 2025 and lost 10.5% in the first half of 2025 (see sources). The diagnosis points to the environment (many
   failed medium-term moves, few long ones) combined with A2-D's medium-horizon content and daily decisions, not a
   collapse of trend following at every horizon.
4. Long/short. Long legs beat short legs in most rules, but the asymmetry follows each class's drift (FX short legs
   +0.53 and long legs -0.21 in a dollar-strength era; equity the reverse). This does not support a universal "longs are
   better" rule. Short legs failed broadly in 2023-26. RETHINK: study direction by class and environment (SB-006, trend
   nature) before any asymmetric architecture.
5. Independent sleeves add nothing over the netted blend in risk units (identical Sharpe). Sleeve independence could
   only matter through allocation (giving each sleeve its own risk budget by realised quality) or execution
   (netting). ARCHIVE "sleeves as such"; keep "risk allocation across horizons" as an idea for Stream C.
6. Investor outcomes. Even the best simple rule had a worst 3-year Sharpe of -0.63 and a 728-session (2.9-year)
   underwater spell. The blend had 4.2 years underwater and only 50% positive years. Multi-year losing spells are
   normal for these rules in 2011-2026. That neither excuses A2-D nor condemns trend following: A2-D's 2023-26 loss sits
   inside the range of the medium-speed rules, while slow, low-turnover rules did not lose.
Next: H-SLOWFREQ-001 as a pre-specified native LEAN comparison (12-month momentum, monthly decisions, the same 20
markets, A2-D's sizing and a standalone equal-risk version) against A2-D, with validation on the untouched 2008-2009 window
and prospectively, never on 2023-26.

Sources (external CTA benchmark): Cambridge Associates, "Does Trend-Following's Recent Struggle Signal That the Strategy Is
Structurally Broken?" (SG Trend Index -20.4% May 2024 to May 2025); Alternatives Watch, 1 July 2025 (SG Trend Index
-10.48% in H1 2025, after +2.6% in 2024).
