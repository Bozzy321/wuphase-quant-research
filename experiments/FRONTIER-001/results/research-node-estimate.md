# FRONTIER-001 research-node ESTIMATE (2026-12-01, project 40208954, notebook fr001.ipynb, src/fr_rn.py at 51a186f)

Vectorised risk-unit frontier on the DI-001 held-contract chains (wp_data.load, fa2908b) from 2009-06-01, statistics
from the first held day 2010-07-01 to 2026-10-30. Same signals, CE-002 eligibility at fixed USD 1M, class weights, R0 IDM
cap 2.5, notional cap 2x equity, whole contracts at USD 1M compounding, fees (2.47 standard, 0.62 micro) plus 1 tick,
rolls charged. Approximations: next-close execution, no LEAN margin model (gross notional/equity shown), so this is an
estimate; the native runs confirm or correct it. At 10% the estimate is about 1.3 points of CAGR above native CE-M1-R0
(+6.96% vs +5.63%; native fills at the next open and pays more in rolls and contracts).
Stress (JS in the browser on the monthly series, mulberry32 seed 1, 10,000 paths, 12-month blocks): B1 = P(max DD >= 50%)
/ P(max DD >= 30%) / P(end below start) over 120 months, CAGR p5 and p50; "full" = P(DD >= 50%) over the sample length
(196 months); B2 = 2x vol shock in a random 24-month window, P(DD>=50%) / P(DD>=30%), CAGR p5; B4 = maximum drawdown
followed by a sign-reversed 2022, combined drawdown. B3 corr-one = mean/max ex-ante daily loss if every position moves
1 sd against the book together, annualised.

| arm | CAGR | vol | Sharpe | maxDD (trough) | Calmar | longest uw (sess) | skew (m) | worst 12m / 36m | costs/yr | B3 corr-one mean/max | gross notional/eq mean/max | B1 50% / 30% / below | B1 CAGR p5 / p50 | full 50% | B2 50% / 30% | B4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 5% | +3.43 | 4.93 | 0.71 | -12.4 (2019-01) | 0.28 | 558 | -0.05 | -12.0 / -9.1 | 0.31 | 11.9 / 15.3 | 2.1 / 3.6 | 0.0 / 0.0 / 1.5 | +1.0 / +3.5 | 0.0 | 0.0 / 1.5 | -23.1 |
| M1 10% | +6.96 | 9.76 | 0.74 | -21.3 (2019-06) | 0.33 | 562 | +0.11 | -20.2 / -16.7 | 0.56 | 23.5 / 30.1 | 3.6 / 5.3 | 0.0 / 2.3 / 1.1 | +2.3 / +7.2 | 0.0 | 1.1 / 20.8 | -39.8 |
| M1 15% | +9.56 | 14.40 | 0.71 | -31.8 (2019-06) | 0.30 | 749 | +0.11 | -30.2 / -26.6 | 0.80 | 34.6 / 44.3 | 4.8 / 7.1 | 0.7 / 18.8 / 1.7 | +2.5 / +9.9 | 1.2 | 10.1 / 54.3 | -54.1 |
| M1 20% | +12.14 | 19.03 | 0.70 | -41.7 (2019-06) | 0.29 | 756 | +0.06 | -39.2 / -35.3 | 1.04 | 45.6 / 56.7 | 5.8 / 8.6 | 4.3 / 42.9 / 2.0 | +2.8 / +12.7 | 7.7 | 27.5 / 76.0 | -65.3 |
| M1 25% | +14.74 | 23.67 | 0.70 | -49.3 (2019-06) | 0.30 | 761 | +0.07 | -46.3 / -42.2 | 1.27 | 56.4 / 70.9 | 6.7 / 10.0 | 11.3 / 67.5 / 2.2 | +3.2 / +15.5 | 19.7 | 44.6 / 92.8 | -73.2 |
| M1 30% | +16.77 | 28.13 | 0.69 | -57.2 (2019-06) | 0.29 | 780 | +0.06 | -53.4 / -50.2 | 1.48 | 66.8 / 86.3 | 7.5 / 11.3 | 23.4 / 83.2 / 2.6 | +3.0 / +17.9 | 38.1 | 60.0 / 97.7 | -79.8 |
| BASE 5% | +0.94 | 6.53 | 0.18 | -15.8 (2025-08) | 0.06 | 2,174 | +0.52 | -8.3 / -12.3 | 1.05 | 11.2 / 20.6 | 2.0 / 5.0 | 0.0 / 0.8 / 31.5 | -1.7 / +0.8 | 0.0 | 0.0 / 8.1 | -28.4 |
| BASE 10% | +1.52 | 12.77 | 0.18 | -29.7 (2025-08) | 0.05 | 1,532 | +0.62 | -16.5 / -24.1 | 1.88 | 21.9 / 40.9 | 3.4 / 7.7 | 0.9 / 32.8 / 35.4 | -3.5 / +1.1 | 5.1 | 9.8 / 67.8 | -48.1 |
| BASE 15% | +1.81 | 18.80 | 0.19 | -42.0 (2025-08) | 0.04 | 1,532 | +0.61 | -23.7 / -34.9 | 2.63 | 32.3 / 58.6 | 4.4 / 9.5 | 12.2 / 73.7 / 37.9 | -5.3 / +1.3 | 27.4 | 42.6 / 93.4 | -62.4 |
| BASE 20% | +1.24 | 24.55 | 0.17 | -51.2 (2025-08) | 0.02 | 1,614 | +0.59 | -30.2 / -43.1 | 3.33 | 42.1 / 77.2 | 5.3 / 10.7 | 36.4 / 94.2 / 44.7 | -7.5 / +0.8 | 59.4 | 72.0 / 99.4 | -72.0 |
| BASE 25% | -0.19 | 30.09 | 0.15 | -60.0 (2025-08) | -0.00 | 1,826 | +0.62 | -36.5 / -51.5 | 4.01 | 51.6 / 95.6 | 6.1 / 11.6 | 65.3 / 99.2 / 54.8 | -10.6 / -0.8 | 85.7 | 89.2 / 100 | -79.0 |
| BASE 30% | -1.79 | 35.53 | 0.13 | -66.5 (2025-08) | -0.03 | 2,838 | +0.69 | -42.6 / -57.9 | 4.69 | 60.7 / 111.5 | 6.8 / 12.5 | 83.1 / 99.9 / 62.8 | -13.5 / -2.5 | 95.8 | 97.0 / 100 | -83.9 |

Worst day / 21 / 63 sessions (%): M1 5% -2.3/-5.4/-7.7; 10% -4.2/-8.9/-11.4; 15% -6.1/-13.1/-17.3; 20% -7.9/-16.7/-23.2;
25% -9.6/-20.2/-26.8; 30% -11.1/-23.2/-30.8. BASE 5% -4.0/-7.5/-9.4; 10% -7.1/-13.9/-18.3; 15% -9.4/-19.7/-25.8;
20% -12.1/-24.1/-31.8; 25% -15.4/-26.7/-36.0; 30% -18.6/-28.1/-39.0. Every M1 maximum drawdown has the same trough
(2019-06-27); every BASE drawdown is still open (trough 2025-08-21). Final wealth from USD 1M: M1 1.76M, 3.08M, 4.61M,
6.80M, 9.99M, 13.38M; BASE 1.17M, 1.29M, 1.35M, 1.23M, 0.97M, 0.74M.

Reading (estimate): M1's risk-adjusted return is flat across the range (Sharpe 0.69 to 0.74, Calmar 0.28 to 0.33), so
more exposure raises geometric CAGR almost in proportion while costs stay small (0.3 to 1.5% a year). BASE is an
inefficient stream: Sharpe 0.18, costs 1 to 4.7% a year, and volatility drag plus costs make its CAGR peak near 15% vol
(+1.8%) and turn negative at 25%. Leverage magnifies BASE's inefficiency and compounds M1's efficiency. Survival is the
binding limit for M1: the 2x vol shock gives a 10% chance of a 50% drawdown within ten years at 15%, 27.5% at 20%.
