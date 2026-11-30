# RA-001 results (native LEAN, QC data, 2026-11-30)

Design comparison on inspected data (2009-06 to 2026-10, statistics from the first day with a held position,
2010-06-03, to 2026-10-30: 4,239 sessions). Starting capital USD 1,000,000 in every arm, BASE forecasts, the 20
discovery markets in standard contracts, harness execution and costs. Not validation; nothing is adopted for A2-D.

## Harness and faithfulness
* QC project 40220706 "WuPhase RA-001 risk architecture (research)". main.py ck 181763020 (src/main_ra.py),
  wplib.py ck 173141160 (src/wplib_ra.py), wpra.py ck 46671746 (src/wpra.py). Built by src/mk_ra.py: exact
  replacements on SF1 main (ck 179420756, project 40215805, read only) and wplib (ck 173536243), derived in the browser
  from the QC copies and read back with equal checksums. cfgs: src/mkcfg_ra.py, src/ra_cfgs.json (R0 3446479,
  R1 3446572, R2 3446665, R3 3446758).
* Capital switch: RA_CAPITAL in wpcfg overrides CAPITAL in main and wplib (default 10,000,000 when absent).
* Faithfulness: R0 with the shadow BASE cfg at 10M (end 2026-11-30, backtest 77162ec67545d638363ff02e52ddc570) ended at
  equity 12,673,362, identical to the 2026-11-30 shadow BASE record's 2026-11-27 equity. R0 hooks do not change trades.
* One report correction before the final comparison: the first wpra version (ck 46344556) counted the price move from
  the decision close to the fill as "slippage". wpra ck 46671746 reports costs as fees plus the modelled 1-tick
  slippage and shows the decision-to-fill move separately (it is in the P&L, not a cost). R0 was rerun with it (R0b);
  every statistic other than the cost line is identical between the two R0 runs. R1, R2, R3 ran with ck 46671746.

## Implementation notes (as registered, with stated choices)
* Units per amendment 1: n_k = dollar risk wanted / sd_k, sd_k = EWMA dollar volatility per contract; C = 252-session
  correlation of z returns; portfolio dollar vol sqrt(v'Cv), v_k = n_k sd_k.
* Intended risk (all arms, for reporting): 0.10 x min(mean |F|, 2), mean over the markets with a live forecast and a
  priced contract that day (the registration's "held markets").
* R1: K chosen daily so that K sqrt(d'Cd) = 0.10 x equity / sqrt(252) x min(mean |F|, 2), d_k = a_k F_k.
* R2: ERC across asset-class blocks by cyclical coordinate descent on min 0.5 s'Ms minus sum log s (M = B C B'), start at
  inverse class volatility, 100 sweeps, tolerance 1e-6 on the relative spread of class risk contributions. A positive
  ERC solution exists and is unique whenever M is positive definite, so a negative class contribution at the starting
  allocation is logged (neg_start) but is NOT infeasibility. Fallback to inverse-volatility class scaling only on true
  infeasibility (M not positive definite) or no convergence. Result: converged on all 4,240 days (mean 7.0 sweeps, max
  17); 500 days had a negative contribution at the starting allocation; 0 infeasible, 0 failures, 0 fallbacks, 0 empty
  classes.
* R3: R0 targets; the book that would be held after the buffer rule is projected, and if its ex-ante risk exceeds 15%
  all positions are scaled to 15% and those orders bypass the buffer that day.
* Held risk is measured on the post-decision book (quantities after that decision's orders) with that day's C and sd.
* Attribution: exact daily identity log H = log|d| (forecast) + log(sqrt(d'Cd)/|d|) (correlation) + log(T_unc /
  sqrt(d'Cd)) (architecture scale, e.g. IDM or the R1/R2 normaliser) + log(T/T_unc) (volatility via notional caps, and the
  R3 cap) + log(R/T) (rounding) + log(H/R) (buffer and drift). Shares = cov(component change, dlog H) / var(dlog H).
  Because sizing divides by current sd, volatility moves ex-ante risk only through the caps and through positions not
  being resized (drift).

## Results at USD 1,000,000 (backtests: R0 759f6f158994cb411a1f8ddc4c8a2fab, R1 94821e56bd1a8405a947cfdf965ffd4f,
## R2 35ebf3f95f0e2096710dfbac884617b3, R3 6bc91c04fd642addbf0ad54a4e6191f4; raw statistics in results/)

| measure | R0 current | R1 exposure target | R2 class ERC | R3 R0 + 15% cap |
|---|---|---|---|---|
| 63-session realised vol outside 7-13% | 40.9% (below 8.2, above 32.7) | 34.1% (8.3, 25.8) | 32.0% (5.6, 26.4) | 40.7% (8.2, 32.6) |
| ex-ante held risk mean / p95 / max | 9.55 / 14.37 / 20.96% | 9.27 / 13.34 / 17.18% | 9.30 / 13.39 / 16.97% | 9.54 / 14.36 / 17.21% |
| intended mean; corr(intended, held) | 9.41%; +0.802 | 9.41%; +0.906 | 9.41%; +0.926 | 9.41%; +0.802 |
| held/intended mean (p5, p95) | 1.012 (0.731, 1.330) | 0.984 (0.794, 1.136) | 0.988 (0.809, 1.142) | 1.011 (0.731, 1.326) |
| realised vol | 12.12% | 11.79% | 11.84% | 12.10% |
| net CAGR / Sharpe (information) | +1.18% / 0.158 | +1.76% / 0.207 | -0.43% / 0.023 | +1.18% / 0.158 |
| max drawdown | -36.6% | -27.9% | -41.6% | -36.5% |
| worst day / worst 21 sessions / CVaR1 | -6.06 / -10.46 / -3.03% | -6.97 / -11.15 / -2.91% | -7.19 / -10.94 / -2.86% | -6.05 / -10.45 / -3.02% |
| margin/equity mean / p95 / max | 5.6 / 8.5 / 13.6% | 5.6 / 9.1 / 14.2% | 7.1 / 10.9 / 19.3% | 5.6 / 8.5 / 13.6% |
| largest market risk share mean / p95 | 0.220 / 0.371 | 0.221 / 0.376 | 0.209 / 0.370 | 0.220 / 0.371 |
| largest class risk share mean / p95 | 0.448 / 0.681 | 0.449 / 0.686 | 0.267 / 0.410 | 0.448 / 0.681 |
| effective markets (risk) | 7.89 | 7.85 | 8.89 | 7.89 |
| contracts per year | 1,953 | 1,996 | 2,434 | 1,956 |
| costs per year (fees + 1 tick) / mean equity | 2.06% | 2.09% | 3.00% | 2.06% |
| attribution shares: forecast, correlation, scale, vol/caps, rounding, drift | .291 .263 .019 -.001 .428 .000 | .272 .131 -.007 -.001 .605 .000 | .276 .131 -.009 .023 .563 .016 | .293 .265 .017 -.006 .432 .000 |
| R3 cap binding days | | | | 148 of 4,240 (3.5%) |

Yearly returns (%), R0 / R1 / R2: 2010 +13.6/+14.3/+7.3; 2011 -0.8/-6.5/-11.1; 2012 -6.7/-2.7/-9.5; 2013 +9.0/+13.7/+20.4;
2014 +9.4/+10.6/+16.1; 2015 -5.4/-3.3/-7.0; 2016 -1.8/-5.9/+3.8; 2017 -4.6/-4.7/-9.6; 2018 -3.7/-2.5/-6.3; 2019
-2.5/-3.3/-8.3; 2020 +28.8/+24.3/+25.1; 2021 -0.5/-0.7/+5.5; 2022 +25.7/+22.5/+21.5; 2023 -6.9/-5.1/-14.5; 2024
-6.5/-5.0/-4.7; 2025 -12.7/-5.3/-14.9; 2026 to Oct -4.7/-2.9/-7.6.

## Registered decision rule
Preferred to R0 if (a) share of time outside 7-13% is lower AND (b) p95 ex-ante held risk is lower AND (c) net Sharpe is
not more than 0.05 below R0 (0.158, so at least 0.108).
* R1: (a) 34.1 < 40.9 yes; (b) 13.34 < 14.37 yes; (c) 0.207 >= 0.108 yes. R1 PREFERRED to R0.
* R2: (a) 32.0 < 40.9 yes; (b) 13.39 < 14.37 yes; (c) 0.023 < 0.108 no. R2 NOT preferred (fails the Sharpe condition;
  it also costs 0.9% a year more, because class scales move daily and re-trade every market in a class).
* R3 (safeguard only): binds on 3.5% of days; Sharpe change +0.000; worst 21 sessions -10.46% to -10.45%; worst day
  -6.06% to -6.05%; p95 held risk unchanged (14.36%), max 20.96% to 17.21%. It trims the extreme tail of ex-ante risk at
  almost no cost and has no visible effect on realised losses, as amendment 1 item 4 anticipated.
Under the registration, R1 becomes the risk layer for new candidates; A2-D is not modified.

## What the numbers say, and limits
* At USD 1M, rounding is the largest single source of day-to-day variation in held ex-ante risk (43% of the variance
  in R0, 60% in R1), larger than forecast changes or correlation. 7,985 of R0's 21,993 trades were in the zero zone
  (one contract or less either side). Whole contracts, not the risk formula, dominate risk control at this capital.
* R1 removes most of the correlation-driven variation in intended risk (the correlation share falls from 0.263 to 0.131
  and corr(intended, held) rises from 0.80 to 0.91), with the same turnover and cost as R0.
* Realised volatility still spends about a third of the time outside 7-13% in every arm; ex-ante control does not
  control realised volatility well, mostly from the upside (above 13% about a quarter to a third of the time).
* The Sharpe differences (0.16 vs 0.21 vs 0.02) are well inside the noise of a 16-year sample (standard error of an
  annual Sharpe estimate about 0.25); the decision rule is a registered screen, not evidence that R1 earns more.
* Costs at USD 1M are about 2% of equity a year in R0 and R1 (fees plus 1 tick), roughly as large as the net return.
* Inspected period; one universe; daily decisions only; C from 252 sessions only.
