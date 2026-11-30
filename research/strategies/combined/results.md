# XS-001 results: carry, relative value and trend in one USD 1M book (native LEAN, QC data, 2026-12-01)

Registered in registration.md before any code ran (commit cf9820e). Six arms, one run each, no parameter changed.
Statistics 2010-07-01 to 2026-10-30, net of QC fees and modelled 1-tick slippage, no cash yield. In-sample history:
diagnostic, not validation.

## Harness
QC project 40237867 "WuPhase XS-001 independent sources (research)". main.py ck 75965385 (22,747 characters,
src/main.py at commit 806749c, loaded from GitHub raw and read back in QC); xcfg.py per arm from src/xcfgs.json (ck
S-T12 262415, S-CXS 267735, S-CTS 267359, S-RV 271254, B-TC 263483, B-TCR 285102, all read back before compiling).
Smoke run 9b3045f60822a89fe1fc64519af75599 (2009-06 to 2011-06, all four sleeves, code check only, not a result). No
runtime errors in any run. Analysis: src/analyse.js in a quantconnect.com tab; trend reference CE-M1-R0 is QC project
40226658 backtest 6acf7bd5c4aeeabc6726b119bfc68349, chart "Strategy Equity", weekdays only, shifted back one weekday to
match XS-001 decision dates (alignment checked on B-TC: daily correlation 0.566 aligned, 0.047 unaligned). Read this
way CE-M1-R0 gives CAGR +5.85%, vol 10.08%, Sharpe 0.596 over the same window (CE-002 reported 5.63 / 10.10 / 0.593
from its first held day).

## Main table
| arm | backtest | CAGR | vol | Sharpe | max DD (trough) | longest underwater (sessions) | corr. with CE-M1-R0 daily / weekly / monthly | corr. with S-T12 daily / monthly |
|---|---|---|---|---|---|---|---|---|
| S-T12 (trend sleeve) | 38a5720b5bb2c339a9910e8782c80bec | +4.32% | 11.14% | 0.426 | -31.3% (2019-02) | 1,613 | 0.756 / 0.814 / 0.846 | 1 |
| S-CXS (carry, cross-sectional) | b5cb54de448e7a2ed9d45777cd081741 | -3.03% | 11.53% | -0.202 | -64.6% (2025-04) | 3,503 | 0.115 / 0.089 / 0.018 | 0.127 / 0.023 |
| S-CTS (carry, time series) | 703a1800cff8825b540a58cd1b69cfa1 | -0.24% | 10.54% | 0.030 | -51.6% (2026-09) | 2,820 | 0.084 / 0.100 / 0.033 | 0.092 / 0.111 |
| S-RV (relative value pairs) | f43039761ce8c17077eb24ddba21b902 | -5.87% | 9.16% | -0.599 | -64.1% (2026-06) | 4,158 | -0.067 / -0.160 / -0.069 | -0.057 / 0.025 |
| B-TC (trend + carry XS, 7.07% each) | 2629c940eadc81ce0b27a19d7d498006 | +1.77% | 12.06% | 0.203 | -35.6% (2021-08) | 2,267 | 0.566 / 0.566 / 0.597 | 0.717 / 0.705 |
| B-TCR (trend + carry XS + RV, 5.77% each) | 2592d200c52076a94a5e05e17ec3f9b3 | +0.69% | 10.91% | 0.116 | -39.0% (2025-04) | 2,267 | 0.448 / 0.401 / 0.453 | 0.580 / 0.583 |

## By period (CAGR / Sharpe / max DD)
| arm | 2010-12 | 2013-16 | 2017-19 | 2020-22 | 2023-26 |
|---|---|---|---|---|---|
| CE-M1-R0 | +6.50 / 0.69 / -9.3 | +5.55 / 0.58 / -11.5 | -3.09 / -0.23 / -25.2 | +17.76 / 1.47 / -9.4 | +3.96 / 0.46 / -8.2 |
| S-T12 | +0.37 / 0.09 / -21.2 | +5.46 / 0.51 / -19.5 | -3.39 / -0.25 / -23.8 | +13.73 / 1.09 / -11.6 | +4.73 / 0.48 / -12.0 |
| S-CXS | +9.25 / 0.85 / -14.1 | -5.92 / -0.46 / -31.1 | -3.59 / -0.26 / -27.2 | -11.27 / -0.86 / -30.5 | -1.17 / -0.05 / -24.3 |
| S-CTS | +8.94 / 0.86 / -14.2 | +6.83 / 0.65 / -18.3 | -4.66 / -0.43 / -27.3 | -9.02 / -0.69 / -37.4 | -3.19 / -0.29 / -26.0 |
| S-RV | -5.25 / -0.63 / -18.3 | -6.88 / -0.65 / -30.5 | +1.44 / 0.20 / -11.1 | -11.81 / -1.39 / -34.1 | -5.77 / -0.56 / -30.8 |
| B-TC | +6.54 / 0.58 / -21.0 | +0.62 / 0.11 / -15.0 | -6.17 / -0.44 / -34.8 | +2.45 / 0.24 / -13.5 | +5.17 / 0.47 / -19.6 |
| B-TCR | +5.32 / 0.53 / -18.6 | +1.68 / 0.21 / -13.7 | -3.41 / -0.23 / -31.5 | -4.22 / -0.33 / -22.4 | +3.25 / 0.33 / -21.3 |

## Correlation stability and behaviour when trend loses
| arm | monthly corr. with CE by period (2010-12, 13-16, 17-19, 20-22, 23-26) | rolling 252-session daily corr. min / median / max | CE losing months (n 84): arm mean, share positive, corr. | CE winning or flat months (n 111): arm mean |
|---|---|---|---|---|
| S-T12 | 0.88, 0.79, 0.90, 0.93, 0.72 | 0.53 / 0.76 / 0.91 | -2.21%, 12%, 0.72 | +2.41% |
| S-CXS | -0.02, -0.05, 0.38, -0.06, -0.15 | -0.23 / 0.11 / 0.50 | -0.27%, 46%, 0.26 | -0.15% |
| S-CTS | 0.09, 0.48, -0.11, -0.11, -0.47 | -0.49 / 0.21 / 0.54 | -0.10%, 45%, 0.08 | +0.12% |
| S-RV | -0.21, 0.13, -0.25, -0.02, -0.05 | -0.57 / -0.06 / 0.23 | -0.36%, 51%, -0.01 | -0.56% |
| B-TC | 0.55, 0.62, 0.71, 0.66, 0.41 | 0.30 / 0.57 / 0.78 | -1.72%, 25%, 0.60 | +1.68% |
| B-TCR | 0.38, 0.53, 0.60, 0.53, 0.21 | 0.10 / 0.44 / 0.67 | -1.34%, 31%, 0.46 | +1.22% |
CE-M1-R0's own mean in its losing months: -2.15%. 195 months matched (2010-08 to 2026-10).

## Crisis windows (cumulative %, arm / CE-M1-R0)
| window | S-T12 | S-CXS | S-CTS | S-RV | B-TC | B-TCR | CE |
|---|---|---|---|---|---|---|---|
| Aug 2011 | -0.4 | -3.9 | +0.2 | +1.3 | -2.4 | -0.6 | +1.0 |
| Jul-Dec 2014 | +14.3 | -13.7 | +4.6 | -5.3 | -2.0 | -1.1 | +0.5 |
| Aug 2015 | -3.2 | -1.4 | -5.6 | -1.3 | -3.3 | -3.0 | -2.2 |
| Oct-Dec 2018 | -10.6 | -9.7 | +5.9 | +6.7 | -13.5 | -7.6 | -10.4 |
| Feb-Apr 2020 | +10.1 | -7.0 | +9.8 | -4.8 | +1.3 | -2.1 | +9.6 |
| 2022 | +22.2 | -10.5 | -18.2 | -0.9 | +9.2 | +6.2 | +24.0 |
| Apr 2025 | -1.1 | -4.9 | -1.9 | -7.8 | -4.8 | -11.3 | +5.8 |

## Implementation measures
| arm | contracts | fees | modelled 1-tick slippage | margin/equity mean / max | cash reserve mean / min | rounding median; share of nonzero targets rounding to 0 | notional-cap events | margin-scale events |
|---|---|---|---|---|---|---|---|---|
| S-T12 | 46,280 | 57,244 | 230,833 | 8.1% / 18.0% | 91.9% / 82.1% | 0.068; 1.5% | 1,116 | 0 |
| S-CXS | 40,042 | 54,033 | 249,122 | 14.1% / 27.4% | 85.9% / 72.6% | 0.086; 14.3% | 5,274 | 36 |
| S-CTS | 41,634 | 53,552 | 220,512 | 8.9% / 18.3% | 91.1% / 81.7% | 0.074; 6.5% | 2,531 | 0 |
| S-RV | 22,011 | 31,390 | 151,496 | 8.1% / 24.8% | 91.9% / 75.2% | 0.040; 1.3% | 5,136 | 37 |
| B-TC | 48,666 | 64,642 | 286,955 | 12.2% / 21.0% | 87.8% / 79.0% | 0.082; 13.4% | 4,416 | 21 |
| B-TCR | 52,812 | 74,400 | 334,098 | 12.2% / 21.5% | 87.8% / 78.5% | 0.079; 13.8% | 5,630 | 49 |
Costs are USD totals over 16.3 years (fees plus modelled slippage about 1.1% to 2.5% of starting capital a year).
The ex-ante 1.5x risk check never fired. Micro contracts were used in 920 of 2,090 micro-eligible market-months (10 markets x 209 months). RV: 157 pair
openings in 16 years (ZT/ZF 21, ZF/ZN 22, ZN/ZB 24, ZC/ZW 23, ZS/ZC 21, GC/SI 21, 6E/6B 21); 75 closed at the 126
session limit without reverting, 74 at the zero crossing. The logged "decision to fill" figure (fill price minus the
price at the 19:00 decision, USD 0.4M to 1.0M per arm) includes the next-session open gap and stale prices of
roll-in contracts; it is already inside equity and is not a separate cost.

## Implementation finding that limits the RV and carry tests
The per-market notional cap (2 x equity, harness MAX_NOTIONAL) binds thousands of market-days in S-RV, S-CXS and
B-TCR, almost entirely in ZT (and at times ZF). Equal-volatility legs in a curve pair with correlation near 0.9 need
roughly 10 to 20 times equity in 2-year notes at USD 1M. With ZT capped, ZT/ZF and ZF/ZN are not duration neutral; they
become mostly outright ZF and ZN positions. The rates part of S-RV and the rates class of S-CXS are therefore not clean
tests of curve convergence or curve carry. The other pairs and classes are unaffected by the cap. This is reported, not
fixed: changing the cap or sizing after seeing results would be a new registration.

## Reading (registered reading rules)
1. Neither carry version nor relative value meets the registered bar (positive net over the full window, correlation
   with CE-M1-R0 below 0.3 in every period, combination improves Sharpe over S-T12 without a deeper drawdown). Carry XS
   and RV lose money net; carry TS is flat. None is "worth a prospective record" on this evidence.
2. They are genuinely different from trend: full-sample correlations with CE-M1-R0 are near zero (monthly 0.02, 0.03,
   -0.07). But the correlation is not stable: rolling one-year correlations swing from about -0.5 to +0.5, and
   monthly correlation by period reached 0.38 (CXS, 2017-19), 0.48 and -0.47 (CTS). Low average correlation was not
   a reliable hedge: in CE-M1-R0's 84 losing months every new source also lost on average (-0.10% to -0.36%).
3. Combination hurts. Adding carry XS to trend in one book halves CAGR (+1.77% versus +4.32% for S-T12) and Sharpe
   (0.20 versus 0.43) and deepens the drawdown (-35.6% versus -31.3%); adding RV as well is worse (Sharpe 0.12,
   -39.0%). Equal risk budgets mean each weak sleeve takes trend's risk; diversification cannot rescue a sleeve with a
   negative premium.
4. Carry worked in 2010-12 (both versions near Sharpe 0.85) and time-series carry also in 2013-16, then failed from 2017.
   This matches the literature's out-of-sample decay and the post-2013 FX and commodity carry losses, but our
   universe is much thinner than Koijen et al.'s (four classes of two to eight markets; rates are one curve). The
   result says carry on these 20 US-listed markets did not pay after 2016; it does not refute carry as a premium.
5. Crisis behaviour matched the economics: carry XS lost in Covid, 2022 and April 2025 while trend gained; relative
   value lost in 2014, Covid and April 2025. Carry TS gained in Q4 2018 and Covid (long bonds) but lost 18% in 2022.
6. S-T12 is a usable proxy for the structural CTA in this harness (daily correlation 0.76, monthly 0.85 with
   CE-M1-R0) but weaker (Sharpe 0.43 versus 0.60): it has no CE eligibility filter and trades all 20 markets with
   daily resizing, so costs are higher (about 1.8% a year of starting capital versus 0.97% for CE-M1-R0).

## What this does not settle
Breadth (a carry test needs cross-country bonds, more currencies and more commodities, which QC lists but are not in
our registered universe), the curve legs (notional cap), and anything about the future. Proposed next steps are in the
report to the coordinator; nothing here is adopted.
