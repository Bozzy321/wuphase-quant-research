# CE-002 results (native LEAN, QC data, 2026-11-30)

Diagnostic on inspected data (2009-06 to 2026-10; statistics from the first held day, 2010-06/07, to 2026-10-30).
Primary case USD 1,000,000; 100k, 250k and 500k are a separate secondary series. Implementation finding, not a
performance claim. Raw statistics per run: results/.

## Harness
* QC project 40220870 "WuPhase CE-002 capital portfolios (research)": main.py ck 183454734 (src/main_ce.py, built by
  src/mk_ce.py from main_ra ck 181763020 by exact replacements, derived in the browser and read back), wplib.py ck
  173141160, wpra.py ck 46671746 (RA module, arm R0 sizing and the common measurements), wpce.py ck 34987195
  (src/wpce.py). cfgs: src/mkcfg_ce.py, src/ce_cfgs.json.
* Micro contracts are added as their own QC futures (MES MNQ M2K M6E MJY M6B M6A MGC SIL MCL, same contract cycles and
  roll rules as the parent). A micro trades its parent's forecast (same underlying) and the parent's risk estimate
  scaled by the notional ratio (micro price x multiplier / parent price x multiplier, from the two target contracts);
  correlations use the parent's return series. No micro is used before it is a candidate.
* Candidate rule (amendment 1 item 1), point in time: at least 63 own daily bars, date at least 63 business days after
  the listed micro start date, and median daily volume of the traded contract over the prior 63 sessions at least 1,000.
  Each market is represented by its finest candidate. MJY never qualified in any month (volume rule); MNQ qualified
  but the driver cap never kept it in the capital-level arms.
* Eligibility (amendment 1 item 2), at the first decision of every month: start with all represented markets; class
  equal weights; IDM = min(2.5, 1 / sqrt(a'Ca)) on all-positive unit exposures (|F| = 1 for every market, so the IDM is
  computed without forecast signs: this is the stated choice); desired contracts = a x IDM x 10% x capital / sqrt(252) /
  trailing 252-session median dollar volatility per contract (micro: parent median x notional ratio); remove the ONE
  smallest market below 2 contracts (ties: higher dollar volatility, then alphabetical) and repeat; then the driver cap
  (at most two per driver: equity, rates, FX, precious, industrial, energy, grains; keep lowest dollar volatility, then
  earliest data start, then alphabetical); then recompute weights and RE-CHECK the minimum size, repeating removal and
  cap until both hold. The set is frozen until the next review.
* Capital used in eligibility: the arm's fixed registered capital, not current equity. The first two CAP runs used
  current equity, which lets P&L into eligibility (amendment 1 item 2 forbids any P&L input) and made BASE and M1 hold
  different sets at the same capital; they are superseded (results/v1-*) and were rerun. After the fix the monthly sets
  are identical for BASE and M1 at the same capital (checked on the January snapshots and the active-count mean).
* Positions are then sized daily by the harness (R0 sizing, current equity) over the frozen set only.
* Reference: the full 20-market design at 1M with micros allowed (finest candidate) and no eligibility filter.

## Primary case, USD 1,000,000
| measure | CAP BASE | REF BASE | CAP M1 | REF M1 |
|---|---|---|---|---|
| backtest | 97c1268539613ba54c747b34418e5672 | f8b66b0c260d9d2d9d74b2dd75fb6aee | 522d33a0e8bfdc14297edefce91b834a | f8a2992baf2718f5a41dcdd7f540e157 |
| markets in set (mean) / held | 8.96 / 8.47 | 19.24 / 15.11 | 8.96 / 9.01 | 19.24 / 18.41 |
| median rounding error (abs(round(n)-n) / n at abs(F)=1) | 0.034 | 0.107 | 0.021 | 0.100 |
| margin/equity mean / max | 5.8 / 14.4% | 5.8 / 13.7% | 6.1 / 13.2% | 6.4 / 13.0% |
| 63-session realised vol inside 7-13% | 55.9% | 57.9% | 90.2% | 79.6% |
| costs per year (fees + 1 tick) / equity | 2.22% | 2.16% | 0.97% | 0.92% |
| contracts per year | 4,883 | 4,078 | 3,732 | 1,835 |
| drivers held mean (min) | 5.46 (1) | 6.20 (2) | 5.66 (2) | 6.79 (3) |
| effective drivers mean (p5) | 2.93 (1.58) | 3.45 (1.92) | 4.39 (2.79) | 4.70 (3.00) |
| effective markets | 3.93 | 7.99 | 5.68 | 10.87 |
| largest market risk share mean / p95 | 0.421 / 0.738 | 0.222 / 0.381 | 0.291 / 0.497 | 0.160 / 0.276 |
| largest driver risk share mean / p95; days above 50% | 0.493 / 0.772; 40.6% | 0.443 / 0.683; 29.4% | 0.316 / 0.509; 5.5% | 0.318 / 0.466; 2.7% |
| ex-ante held mean / p95 | 10.50 / 14.78% | 9.65 / 14.59% | 9.05 / 10.43% | 8.23 / 10.55% |
| net CAGR / vol / Sharpe (information) | +0.80% / 13.26% / 0.127 | +1.13% / 12.34% / 0.153 | +5.63% / 10.10% / 0.593 | +2.73% / 9.26% / 0.337 |
| max drawdown; worst 21 sessions | -34.7%; -13.85% | -34.2%; -10.55% | -25.2%; -9.58% | -29.2%; -10.81% |

Verdicts (registered thresholds; "no driver above 50%" is read as the mean daily largest-driver share below 50%, with the
share of days above 50% shown):
* CAP BASE 1M. Implementation: NOT viable (rounding pass, margin pass, realised vol band 55.9% < 80% fail, costs 2.22% >
  1.5% fail). Diversification: FAIL (drivers 5.46 pass, effective drivers 2.93 not above 3, largest driver 0.493 just
  under 0.5 but above 50% on 41% of days). Profitability: weak (Sharpe 0.13, below the reference's 0.15).
* REF BASE 1M. Implementation: NOT viable (band 57.9%, costs 2.16%). Diversification: PASS (6.20, 3.45, 0.443).
  Profitability: weak (Sharpe 0.15).
* CAP M1 1M. Implementation: VIABLE (0.021, 13.2%, 90.2%, 0.97%). Diversification: PASS (5.66, 4.39, 0.316).
  Profitability: positive (CAGR +5.6%, Sharpe 0.59, max drawdown -25%).
* REF M1 1M. Implementation: NOT viable, narrowly (band 79.6% < 80%, mostly BELOW 7%: 17.7% of windows; other criteria
  pass). Diversification: PASS (6.79, 4.70, 0.318). Profitability: positive (Sharpe 0.34).

## Secondary series (capital-level arms, eligibility rule)
| capital, forecast | in set / held | rounding median | margin max | vol inside 7-13% | costs/yr | drivers held | eff. drivers | largest driver (days >50%) | CAGR / Sharpe / maxDD | implementation | diversification |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 100k BASE (9a0f3762) | 2.97 / 2.73 | 0.092 | 14.4% | 43.0% | 1.14% | 2.24 | 1.55 | 0.786 (94.0%) | -2.34% / -0.154 / -45.4% | NOT viable (band) | FAIL |
| 250k BASE (c4696e7e) | 4.54 / 4.20 | 0.058 | 12.5% | 52.8% | 1.82% | 3.41 | 2.05 | 0.657 (75.2%) | -2.32% / -0.131 / -45.2% | NOT viable (band, costs) | FAIL |
| 500k BASE (9347ee68) | 6.42 / 6.12 | 0.031 | 14.7% | 52.5% | 2.21% | 4.43 | 2.50 | 0.552 (56.1%) | +1.67% / 0.191 / -43.0% | NOT viable (band, costs) | FAIL |
| 1M BASE (primary) | 8.96 / 8.47 | 0.034 | 14.4% | 55.9% | 2.22% | 5.46 | 2.93 | 0.493 (40.6%) | +0.80% / 0.127 / -34.7% | NOT viable | FAIL |
| 100k M1 (a79edb58) | 2.97 / 3.04 | 0.064 | 11.7% | 72.0% | 0.49% | 2.45 | 1.73 | 0.723 (83.3%) | +0.99% / 0.151 / -20.2% | NOT viable (band) | FAIL |
| 250k M1 (790971ae) | 4.54 / 4.61 | 0.042 | 11.2% | 82.5% | 0.80% | 3.68 | 2.78 | 0.493 (41.5%) | +1.22% / 0.171 / -22.5% | VIABLE | FAIL |
| 500k M1 (1441ea3d) | 6.42 / 6.45 | 0.024 | 12.7% | 84.5% | 0.97% | 4.62 | 3.65 | 0.364 (8.2%) | +4.63% / 0.476 / -26.5% | VIABLE | PASS |
| 1M M1 (primary) | 8.96 / 9.01 | 0.021 | 13.2% | 90.2% | 0.97% | 5.66 | 4.39 | 0.316 (5.5%) | +5.63% / 0.593 / -25.2% | VIABLE | PASS |

The eligible sets at each capital are the same for BASE and M1 (fixed-capital eligibility). Profitability (information,
inspected data): BASE is negative at 100k and 250k and weak at 500k and 1M; M1 is positive at every level, rising with
capital as more markets become eligible (Sharpe 0.15, 0.17, 0.48, 0.59).

## What this shows, and limits
* With the BASE forecast, no portfolio at any capital level meets the implementation criteria: realised volatility sits
  outside 7-13% 42-57% of the time (mostly above 13%) and costs run 1.1-2.2% of equity a year. The 2-contract
  eligibility floor does what it was built for (median rounding error 0.02-0.09, all below 0.25) but it buys that by
  concentrating risk: at 1M the eligible BASE book has about 9 markets but only about 4 effective markets and 2.9
  effective drivers; at 100k-250k it is one or two effective markets.
* M1 (monthly 12-month sign with monthly holds) is cheaper (under 1% a year at 1M), keeps realised volatility in the
  band, and diversifies better on the same eligible set, because its positions are steadier and its risk is spread
  more evenly. M1 is a rule chosen from 13 variants on this same inspected data (SB-005), so its level here is
  selection-biased; what CE-002 adds is that its implementation holds up natively at 1M with whole contracts.
* CAP beats REF for M1 at 1M (Sharpe 0.59 vs 0.34) on one path; this is not a selection input and not evidence that
  the filter adds return.
* Micro coverage depends on QC data and the volume rule: MJY never qualified; M6B and M6A qualified only part of the
  time; MES/MNQ/M2K from about 2019-08 and MCL from about 2021-10 (first eligible months implied by the decision counts). Before 2019 the equity markets could only be held in standard
  contracts.
* Costs are fees plus a modelled 1 tick per side (rolls 2 sides); the move from the decision close to the next fill is
  in P&L and reported separately, not as a cost.
