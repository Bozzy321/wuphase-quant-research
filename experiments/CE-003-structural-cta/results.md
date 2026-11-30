# CE-003 results (native LEAN, QC data, completed 2026-12-01)

Registered in registration.md before any run. Diagnostic on inspected, selection biased history (QC data 2009-06 to
2026-10, statistics from the first held day 2010-07-01, 4,219 sessions, 16.74 years). USD 1,000,000 in every arm.
Not a selection test: all three arms are frozen together for a prospective record. Raw outputs in results/.

## Harness
QC project 40226658 "WuPhase CE-003 structural CTA (research)": main.py ck 183590917 (src/main_c3.py, built by
src/mk_c3.py from CE-002 main ck 183454734 by four exact replacements, derived in the browser, read back and
checksummed); wplib.py ck 173141160, wpra.py ck 46671746, wpce.py ck 34987195 unchanged; wpc3.py reporting only.
QC keeps at most 50 custom runtime statistics and silently drops the rest, so the first R0 and R1 runs (wpc3 ck
39384672) lost their C3 lines; from then on wpc3 (ck 39175186) writes to the backtest log (backtests/read/log). The
logged reruns reproduce the first runs exactly (same final equity, fees and every RA line). cfgs src/c3_cfgs.json:
CE-M1-R0 ck 4336234 (identical to CE-002 CAP M1), CE-M1-R1 4336254, CE-M3-R1 4326214.
Backtests: CE-M1-R0 6acf7bd5 and 313b96f6 (log); CE-M1-R1 71ba983d and 07066909 (log); CE-M3-R1 6c822e19.

## CE-M1-R0 reproduces CE-002 CAP M1 exactly
6acf7bd5c4aeeabc6726b119bfc68349 against 522d33a0e8bfdc14297edefce91b834a: 3,936 orders each, every order identical in
time, contract, quantity, fill price and tag; final equity 2,503,317 in both. The CE-003 hooks have no trading effect.

## Results (net of fees and modelled 1 tick slippage unless stated; CAGR% / vol% / Sharpe, no risk free rate)
| measure | CE-M1-R0 | CE-M1-R1 | CE-M3-R1 |
|---|---|---|---|
| full net | +5.63 / 10.10 / 0.59 | +6.62 / 10.98 / 0.64 | +6.22 / 10.77 / 0.61 |
| full gross (before fees and slippage) | +6.69 / 10.10 / 0.69 | +7.80 / 10.98 / 0.74 | +7.43 / 10.77 / 0.72 |
| 2010-12 net (gross Sharpe) | +6.94 / 9.70 / 0.74 (0.84) | +8.42 / 10.13 / 0.85 (0.94) | +7.92 / 9.94 / 0.82 (0.92) |
| 2013-16 | +5.31 / 9.74 / 0.58 (0.69) | +5.53 / 11.13 / 0.54 (0.65) | +5.07 / 10.93 / 0.51 (0.63) |
| 2017-19 | -3.00 / 10.84 / -0.23 (-0.11) | -2.43 / 11.26 / -0.16 (-0.04) | -2.25 / 10.97 / -0.15 (-0.03) |
| 2020-22 | +17.23 / 11.30 / 1.46 (1.54) | +18.96 / 11.94 / 1.51 (1.59) | +18.76 / 11.80 / 1.52 (1.60) |
| 2023-26 (to Oct) | +3.55 / 9.06 / 0.43 (0.52) | +4.82 / 10.31 / 0.51 (0.60) | +3.94 / 10.07 / 0.43 (0.53) |
| costs per year, % of mean equity (1 tick + fees) | 0.97 (0.74 + 0.23) | 1.08 (0.82 + 0.25) | 1.10 (0.84 + 0.26) |
| contracts per year; trades | 3,732; 2,376 | 4,606; 2,564 | 4,515; 3,362 |
| cost stress, CAGR / Sharpe at 2x and 3x slippage | +4.83 / 0.52; +4.03 / 0.44 | +5.71 / 0.56; +4.81 / 0.48 | +5.30 / 0.53; +4.38 / 0.45 |
| max drawdown (peak to trough) | -25.19% (2018-01-24 to 2019-06-27) | -24.87% (2016-02-25 to 2019-01-31) | -24.99% (2016-02-25 to 2019-01-31) |
| recovery after trough | 389 sessions (2020-12-29) | 486 sessions (2020-12-17) | 490 sessions (2020-12-23) |
| longest underwater | 754 sessions (2018-01 to 2020-12) | 1,240 sessions (2016-02 to 2020-12) | 1,244 sessions (2016-02 to 2020-12) |
| share of sessions below a prior peak | 94.5% | 94.2% | 94.5% |
| worst day / 5 / 21 / 63 sessions | -3.85 / -7.06 / -9.58 / -15.52 | -3.96 / -7.85 / -10.89 / -14.09 | -3.76 / -7.11 / -10.23 / -14.29 |
| CVaR 1% (daily) | -2.16% | -2.31% | -2.23% |
| 63-session vol outside 7-13% (below, above) | 9.8% (3.7, 6.1) | 11.8% (0.4, 11.4) | 8.9% (0.5, 8.3) |
| ex-ante held risk mean / p95 / max | 9.05 / 10.43 / 11.76% | 9.84 / 10.72 / 12.37% | 9.78 / 10.28 / 10.64% |
| margin/equity mean / p95 / max | 6.1 / 8.1 / 13.2% | 6.7 / 9.7 / 15.7% | 6.7 / 9.6 / 14.8% |
| largest market share mean / max | 0.291 / 0.877 | 0.290 / 0.875 | 0.288 / 0.877 |
| largest driver share mean / max | 0.316 / 0.877 | 0.314 / 0.875 | 0.310 / 0.877 |
| days largest driver above 50% (mean excess; longest run) | 5.5% (0.080; 17 days) | 5.7% (0.082; 21) | 5.7% (0.078; 21) |
| days largest driver above 60% (mean excess) | 1.7% (0.067) | 1.9% (0.063) | 1.6% (0.074) |
| days with fewer than 3 effective drivers (mean shortfall; worst) | 8.3% (0.40; 1.28) | 8.2% (0.43; 1.29) | 7.9% (0.41; 1.28) |
| days a single market above 50% | 4.9% | 4.9% | 5.0% |
| effective drivers mean (p5) | 4.39 (2.79) | 4.40 (2.78) | 4.42 (2.83) |
| share of daily held risk variance from whole contract rounding | 0.055 (drift and monthly hold 0.400, correlation 0.778) | 0.049 (drift 0.903) | 0.515 (drift/buffer 0.414) |
| P&L long / short ($k) | +1,199 / +305 | +1,541 / +384 | +1,424 / +323 |
| P&L by class ($k): ags, energy, equity, fx, metals, rates | +308 +189 +616 -101 -1 +492 | +383 +289 +745 -107 +32 +582 | +336 +214 +703 -122 +33 +584 |
| final equity | 2,503,317 | 2,922,929 | 2,745,820 |

Notes. Gross adds back fees and modelled slippage day by day; the move from decision close to fill stays in P&L (it is
not a cost). Cost stress is recomputed from the daily modelled slippage series (first order: the sizing path is not
re simulated, so equity feedback on sizing is ignored). Concentration breaches are measured daily on the held book
(continuous limits), alongside the CE-002 means. Rounding share uses RA-001's exact attribution; in the monthly hold
arms most day to day variation in held risk is drift between monthly decisions, so rounding is small there; with
daily resizing (M3) rounding becomes the largest source (0.52), as in RA-001.

Crisis windows (return; P&L $k ag en eq fx me ra; long L, short S):
| window | CE-M1-R0 | CE-M1-R1 | CE-M3-R1 |
|---|---|---|---|
| Aug 2011 | +1.0% [+18 -2 -17 -3 +0 +17; L+15 S-2] | +1.1% [+20 -2 -18 -3 +0 +17; L+16 S-2] | +0.7% [+19 -2 -23 -3 +0 +17; L+11 S-2] |
| Jul-Dec 2014 | +0.5% [+9 -61 +31 -35 +50 +12; L-88 S+94] | +1.1% [+2 -68 +38 -38 +66 +15; L-98 S+113] | +0.3% [-1 -66 +31 -41 +66 +17; L-102 S+106] |
| Aug 2015 | -2.2% [+7 +8 -34 +1 -6 -8; L-42 S+9] | -2.4% [+8 +7 -38 +0 -7 -9; L-47 S+9] | -2.8% [+8 +7 -41 -2 -7 -9; L-50 S+6] |
| Oct-Dec 2018 | -10.4% [-4 +15 -92 +14 -38 -48; L-68 S-84] | -7.9% [-4 +55 -92 +15 -44 -51; L-29 S-92] | -9.1% [-2 +33 -93 +15 -41 -49; L-51 S-86] |
| Feb-Apr 2020 | +9.6% [+14 +6 -29 +47 +13 +86; L+21 S+115] | +10.5% [+14 +14 -42 +56 +12 +106; L+19 S+141] | +9.7% [+18 +12 -41 +46 +9 +100; L+23 S+122] |
| 2022 | +24.0% [+114 +44 -14 +89 -49 +239; L+68 S+354] | +26.2% [+120 +65 -12 +111 -53 +273; L+78 S+426] | +26.9% [+122 +64 -15 +112 -56 +271; L+80 S+419] |
| Apr 2025 | +5.8% [-2 +58 +2 +14 +31 +23; L+71 S+55] | +6.9% [-3 +80 +3 +19 +43 +31; L+95 S+76] | +6.0% [-3 +75 +0 +16 +29 +25; L+64 S+78] |
The short book carries the 2014 oil, 2020 and 2022 episodes; 2018 Q4 is the worst window in every arm (equity long,
metals and rates losing together); August 2015 costs 2 to 3% with the equity long. The 12-month sign participates
late: it is flat to slightly positive in sharp one-month shocks (August 2011, August 2015) and earns in long ones.

## R0 versus R1 at unit forecasts (analysis-R0-R1-unit-forecasts.md, then measured)
Prediction: identical targets except when the uncapped IDM 1/sqrt(x'Cx) exceeds R0's 2.5 cap. Measured each day on
the same state (both targets from the same book, forecasts, C, sd and equity), 4,220 decision days, all three runs
agree: the cap binds on 62.2% of days (uncapped IDM mean 2.89 on those days, max 3.73); rounded targets differ on
60.5 to 60.8% of days, by about 26 to 29 contracts summed across markets on such days (book about 160 to 175
contracts), at most 33 to 39 in one market; R1/R0 scale mean 1.095, max 1.493. Every day with a difference had the cap
binding; no unexplained difference. On about 1,700 of those days at least one market was at the 2x equity notional cap
in one of the sizings, which limits how much of R1's extra scale reaches the book; zero forecasts occurred on 23 days,
always together with the cap. Conclusion: at unit forecasts R1 is R0 without the IDM cap. It holds about 9% more risk
(ex-ante held 9.84% vs 9.05%, realised vol 10.98% vs 10.10%), concentrated on the days when the signed book is most
diversified. RA-001's R1 benefit came from forecasts of varying strength, which M1 does not have.

## Exposure-matched comparison (mandate 2026-12-01 s1)
src/exposure_match.py, results/exposure-matched.txt. Monthly net returns of each arm scaled by one constant to 10%
realised volatility over the whole period (hindsight scaling, a reporting device, not a tradable rule):
| arm at 10% vol | CAGR | Sharpe | max DD (monthly) | worst month | worst 3 months |
|---|---|---|---|---|---|
| CE-M1-R0 (x0.947) | +5.49% | 0.59 | -23.3% | -8.62% | -12.08% |
| CE-M1-R1 (x0.873) | +5.98% | 0.63 | -21.8% | -7.73% | -10.96% |
| CE-M3-R1 (x0.881) | +5.67% | 0.60 | -22.0% | -8.04% | -11.05% |
Regression of monthly returns on CE-M1-R0: CE-M1-R1 beta 1.078, intercept +0.57% a year (t 1.81), correlation 0.994,
tracking volatility 1.27%; CE-M3-R1 beta 1.068, intercept +0.24% a year (t 0.74).
Reading: of CE-M1-R1's +1.0% a year over R0 (monthly basis +6.79% vs +5.78%), roughly half is simply more exposure
(beta 1.08); the other half (+0.57% a year, t 1.8 on inspected, overlapping data) comes from taking that extra
exposure on the days the cap binds, i.e. when the signed book is most diversified. That is a timing of exposure, not a
new signal, and it is not established at conventional significance. CE-M3-R1 shows no exposure-adjusted gain over R0.
R1 is not shown to create alpha in this architecture.

## Section 6: lower max drawdown versus lower worst-day and worst-period losses
Max drawdown is essentially equal across arms (-24.9% to -25.2%). R1 does not lower the short window tails: worst 21
sessions -10.89% (M1-R1) and -10.23% (M3-R1) against -9.58% (R0), worst day -3.96% and -3.76% against -3.85%, worst 5
sessions -7.85% against -7.06%; only the 63-session tail is smaller (-14.1% against -15.5%). At equal volatility R1's
monthly tails are slightly smaller, so the larger raw tails are the extra exposure. The longest underwater spell is
longer under R1 (1,240 sessions from the 2016 peak) than under R0 (754 sessions from the 2018 peak) because R1's
February 2016 peak was not regained until December 2020 (R0 regained its 2016 level before setting a new peak in January 2018). A lower max drawdown, where it appears, is path detail and does
not come with lower worst day or worst period losses.

## Collateral yield versus trading return
The harness earns nothing on idle cash: equity moves only with futures P&L and fees, no interest model is set, and the
internal fill ledger tracks LEAN equity within a maximum absolute gap of 20k to 23k over 16 years (interest would have
created a drift of hundreds of thousands). Trading return is reported as is. Illustrative collateral line
(src/collateral.py; FRED TB3MS monthly averages, data/tb3ms_2010_2026.txt; whole equity assumed in bills, month start
equity; monthly basis 2010-07 to 2026-10):
| arm | trading only CAGR / Sharpe | bills | trading plus bills CAGR |
|---|---|---|---|
| CE-M1-R0 | +5.78% / 0.59 | +1.54% a year (near zero until 2016, 4 to 5% in 2023-24) | +7.42% |
| CE-M1-R1 | +6.79% / 0.63 | +1.54% | +8.45% |
| CE-M3-R1 | +6.38% / 0.60 | +1.54% | +8.03% |
The Sharpe of the combined line in excess of bills equals the trading Sharpe; a combined Sharpe without subtracting
bills (0.73 to 0.77) would mix collateral income into risk adjusted trading performance and is not used.

## Context (CE-002, same capital and data)
Multi-speed BASE on the same eligible set at 1M (CE-002 CAP BASE): CAGR +0.80%, vol 13.26%, Sharpe 0.13, max drawdown
-34.7%, costs 2.22% a year, largest driver above 50% on 40.6% of days. The monthly 12-month sign is cheaper, steadier
and more diversified on the same set; its level is selection biased (chosen from 13 variants on this history).

## Status
Diagnostic. The three arms are registered together for a prospective shadow record
(holdouts/prospective-shadow/registration-CE-2026-11-30.md). No arm is preferred on this history.
