# CE-003 results (native LEAN, QC data, 2026-11-30): INCOMPLETE

Registered in registration.md before any run. Diagnostic on inspected, selection biased history (2009-06 to 2026-10,
statistics from the first held day 2010-07-01). USD 1,000,000. Not a selection test. Raw outputs in results/.
The browser connection to QC was lost during the run queue (three reconnection attempts over about 12 minutes failed),
so the logged rerun of CE-M1-R0 and CE-M1-R1, the shadow verification runs and the order kind runs could not be read.
What is below is everything that was read before the connection was lost.

## Harness
QC project 40226658 "WuPhase CE-003 structural CTA (research)": main.py ck 183590917 (src/main_c3.py, built by
src/mk_c3.py from CE-002 main ck 183454734 by four exact replacements, derived in the browser, read back and
checksummed), wplib.py ck 173141160, wpra.py ck 46671746, wpce.py ck 34987195 (all unchanged), wpc3.py (reporting only):
ck 39384672 in the first two runs (runtime statistics), ck 39175186 from the CE-M3-R1 run on (backtest log output,
because QC keeps at most 50 custom runtime statistics and silently dropped C3 lines and CE mode/CE sets in the first
runs). cfgs src/c3_cfgs.json: CE-M1-R0 ck 4336234 (identical to CE-002 CAP M1), CE-M1-R1 4336254, CE-M3-R1 4326214.

## CE-M1-R0 reproduces CE-002 CAP M1 exactly
Backtest 6acf7bd5c4aeeabc6726b119bfc68349 against 522d33a0e8bfdc14297edefce91b834a: 3,936 orders each, every order
identical in time, contract, quantity, fill price and tag; final equity 2,503,317 in both. The CE-003 hooks have no
trading effect. Its C3 lines were lost to the statistic cap; the logged rerun (313b96f6c84c5dfc844298eec72cd7d5) was
not read. For R0 the CE-002 figures stand: CAGR +5.63%, vol 10.10%, Sharpe 0.593, max drawdown -25.2%, worst 21
sessions -9.58%, costs 0.97% a year, largest driver share mean 0.316 and above 50% on 5.5% of days, effective
drivers 4.39.

## Arms (net of fees and modelled 1 tick slippage; information only)
| measure | CE-M1-R0 (= CE-002 CAP M1) | CE-M1-R1 | CE-M3-R1 |
|---|---|---|---|
| backtest | 6acf7bd5 (= 522d33a0) | 71ba983d119089f209f74994c69e3d16 | 6c822e19e4226466cada5cfaa68792a5 |
| full net CAGR / vol / Sharpe | +5.63 / 10.10 / 0.593 | +6.62 / 10.98 / 0.638 | +6.22 / 10.77 / 0.614 |
| full gross CAGR / vol / Sharpe | not read | not read | +7.43 / 10.77 / 0.72 |
| 2010-12 net (gross) | not read | not read | +7.92/9.94/0.82 (+8.99/0.92) |
| 2013-16 | not read | not read | +5.07/10.93/0.51 (+6.43/0.63) |
| 2017-19 | not read | not read | -2.25/10.97/-0.15 (-0.91/-0.03) |
| 2020-22 | not read | not read | +18.76/11.80/1.52 (+19.93/1.60) |
| 2023-26 | not read | not read | +3.94/10.07/0.43 (+5.00/0.53) |
| costs per year (fees + 1 tick) | 0.97% | 1.08% | 1.10% (tick 0.84, fees 0.26) |
| contracts per year | 3,732 | 4,606 | 4,515 |
| cost stress 2x / 3x slippage (recomputed, first order) | not read | not read | CAGR +5.30 / +4.38; Sharpe 0.53 / 0.45 |
| max drawdown | -25.2% | -24.9% | -25.0% (2016-02-25 to 2019-01-31, recovered 2020-12-23) |
| worst day / 5 / 21 / 63 sessions | n.r. / n.r. / -9.58 / n.r. | -3.96 / n.r. / -10.89 / n.r. | -3.76 / -7.11 / -10.23 / -14.29 |
| longest underwater | not read | not read | 1,244 sessions (2016-02-25 to 2020-12-22); 94.5% of sessions below a prior peak |
| 63-session vol outside 7-13% | 9.8% | 11.8% | 8.9% |
| ex-ante held mean / p95 / max | 9.05 / 10.43 / n.r. | 9.84 / 10.72 / 12.37 | 9.78 / 10.28 / 10.64 |
| margin/equity mean / max | 6.1 / 13.2% | 6.7 / 15.7% | 6.7 / 14.8% |
| largest driver share mean; days above 50% / 60% | 0.316; 5.5% / n.r. | n.r. | 0.310; 5.7% / 1.6% |
| breach severity | n.r. | n.r. | mean excess over 50% 0.078 (longest run 21 days); over 60% 0.074; worst 0.877 |
| days with fewer than 3 effective drivers | n.r. (p5 2.79) | n.r. | 7.9% (mean shortfall 0.41, worst 1.28) |
| largest market share mean / max | 0.291 / n.r. | 0.266 / 0.616 (RA measure) | 0.288 / 0.877 |
| rounding share of daily held risk variance | n.r. | 0.049 (drift and monthly hold 0.903) | 0.515 (drift/buffer 0.414) |
| long / short P&L | n.r. | n.r. | +1,424k / +323k |
| P&L by class $k | n.r. | n.r. | ags +336, energy +214, equity +703, fx -122, metals +33, rates +584 |
"n.r." = not read before the connection was lost.

Crisis windows, CE-M3-R1 (return; P&L $k by class ag en eq fx me ra; long L, short S): August 2011 +0.7% [+19 -2 -23 -3
+0 +17; L +11 S -2]; July to December 2014 +0.3% [-1 -66 +31 -41 +66 +17; L -102 S +106]; August 2015 -2.8% [+8 +7 -41
-2 -7 -9; L -50 S +6]; October to December 2018 -9.1% [-2 +33 -93 +15 -41 -49; L -51 S -86]; February to April 2020
+9.7% [+18 +12 -41 +46 +9 +100; L +23 S +122]; 2022 +26.9% [+122 +64 -15 +112 -56 +271; L +80 S +419]; April 2025
+6.0% [-3 +75 +0 +16 +29 +25; L +64 S +78]. The short side carries the 2014 oil, 2020 and 2022 episodes; 2018 Q4 is the
worst window (equity, metals and rates all lost).

## R0 versus R1 at unit forecasts (analysis-R0-R1-unit-forecasts.md, then measured)
Prediction: identical targets except when the uncapped IDM 1/sqrt(x'Cx) exceeds R0's 2.5 cap. Measured on the same
state every day (CE-M3-R1 run, 4,220 decision days): the IDM cap binds on 62.2% of days (uncapped IDM mean 2.89, max
3.73 on those days); rounded R0 and R1 targets differ on 60.7% of days, by 27.7 contracts summed across markets on
such days (R0 book about 168 contracts), at most 37 in one market; R1/R0 scale mean 1.095, max 1.493. Every day with a
difference had the cap binding (100%); no unexplained difference. Notional caps were also active on 1,719 of those
days (at least one market at the 2x equity notional cap in either sizing; which markets was not read), which limits how much of R1's extra scale
reaches the book. Zero forecasts occurred on 23 days, always together with the cap. So at unit forecasts R1 is R0
without the IDM cap: about 10% more gross risk on average, not a different allocation. RA-001's R1 benefit came from
varying forecast strength, which M1 does not have.

## Section 6: max drawdown versus worst day and worst period
R1 does not lower the worst losses. Against R0 (CE-002 CAP M1), CE-M1-R1 has essentially the same max drawdown (-24.9%
vs -25.2%) but a worse worst 21 sessions (-10.89% vs -9.58%), and CE-M3-R1 likewise (-25.0%; -10.23%). The extra
gross exposure from the uncapped IDM shows up in the short window tails. Lower max drawdown, where it appears, is path
detail, not evidence of better loss control.

## Collateral yield versus trading return
The harness earns nothing on idle cash: equity changes only by futures P&L and fees, the internal fill ledger tracks
LEAN equity within a maximum absolute gap of 22k (no drift of the size interest would create, about 1.5% a year on
1.7M), and no interest model is set. Trading return is reported as is. Illustrative collateral line for CE-M3-R1
(src/collateral.py, FRED TB3MS monthly averages, data/tb3ms_2010_2026.txt, applied to month start equity): bills would
have added 1.54% a year on average over 2010-07 to 2026-10 (near zero until 2016, 4 to 5% in 2023-24); trading only
CAGR +6.38% (monthly basis), trading plus bills +8.03%. The Sharpe of the combined line in excess of bills equals the
trading Sharpe; quoting 0.74 (combined, no risk free subtraction) beside 0.60 would mix the two.

## Not done (browser connection lost)
Logged C3 output for CE-M1-R0 and CE-M1-R1 (periods, gross, stress, tails, concentration breaches, crises, long/short);
the R1 versus R0 trade level comparison of the realised runs; collateral line for M1 arms.
