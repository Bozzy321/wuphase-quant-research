# H-SLOWFREQ-001 window W1 results (untouched history, decisions 2008-01 to 2009-05), run 2026-11-30

Registered in registration.md and amendment 1 before any run; preflight.md (faithfulness PASS, M2 scalar 2.66).
QC project 40215805, ten backtests (each arm with OUT 4 and OUT 6; equity identical between the two runs of every arm).
Window reported from 2008-01-02; months from end-December 2007 to end-May 2009 (17 monthly returns).

## Coverage and warm-up (disclosed, mandate s2)
QC data from 2007-01-03 for 18 markets; ES and NQ from 1998 (the harness starts 2007-01-01, so the same warm-up).
RTY has NO QC data before 2017 (the CME Russell contract did not exist), so W1 trades 19 markets and the equity class
has three. GC, SI, ZW, ZC and ZS have 3 fewer trading dates than the others over 2006-06 to 2009-05 (exchange
holidays). First signals: 16-17 January 2008 for every market (261 sessions of history). The monthly arms take their
first decision on 1 February 2008 (the 2 January decision came before any signal); D1 and A trade from 17 January.

## Results (net of all modelled costs; report window)
| Arm | total Dec07-May09 | 2008 / 2009 Jan-May | realised vol | maxDD | contracts | fees | episode slippage | ex-ante held (target) |
|---|---|---|---|---|---|---|---|---|
| M1 monthly signal, monthly hold, class | -0.32% | +5.72 / -5.72 | 12.20% | -11.4% | 4,474 | 10.9k | 310k | 9.98% (9.84%) |
| M2 monthly, monthly hold, equal risk x2.66 | -1.92% | | 14.80% | -13.2% | 5,524 | 13.5k | 387k | 12.84% (12.82%) |
| M3 monthly signal, daily resizing | +0.10% | | 11.84% | -10.7% | 4,644 | 11.3k | 320k | 9.85% (9.84%) |
| D1 daily signal and sizing | -0.99% | +5.60 / -6.23 | 12.36% | -14.1% | 6,257 | 15.2k | 373k | 9.80% (9.78%) |
| A A2D-v1 frozen | +13.96% | +21.98 / -6.58 | 16.80% | -14.3% | 11,856 | 28.8k | 633k | 12.24% (12.17%) |
Episode slippage is the harness's signed slippage summed over episodes opened in the window (includes timing drift).
Monthly-hold arms: 29 monthly decisions, 5,823 skipped daily changes (2,156 contracts not traded in M1); the 1.5x
overshoot rule kept held risk at target (9.98% against 9.84%).

## Contrasts (mean monthly difference, t over 17 months)
M1 - D1 (monthly decisions and sizing together): +0.03% a month, t 0.13.
M3 - D1 (signal decision frequency): +0.06%, t 0.23.
M1 - M3 (resizing frequency): -0.02%, t -0.41.
M1 - M2 (portfolio construction): +0.08%, t 0.40.
M1 - A: -0.84%, t -1.37 (information only). D1 - A: -0.88%, t -1.92.
P&L by class ($k), M1 / D1 / A: equity +383 / +416 / +178; rates +143 / +153 / -58; fx -68 / -318 / +195; metals -148 /
-45 / +133; energy -85 / -73 / +953; ags -272 / -247 / +75.

## Decision under the registered rule
W1 SUPPORTS the frequency effect as written: M1 net (-0.32%) is above D1 (-0.99%) and M1's costs are below D1's (28% fewer
contracts, 28% lower fees, 17% lower episode slippage). Stated plainly: the support is formal. The return difference is
0.03% a month with t 0.13, so W1 shows that monthly decisions cut turnover by about a quarter at no measurable loss of
return; it does not show that they add return. Decision frequency (M3 - D1) and resizing frequency (M1 - M3) are both
indistinguishable from zero here. Most of the turnover saving comes from deciding the signal monthly (M3 traded only 4%
more contracts than M1), not from freezing contracts.

## What W1 says that matters more
* The slow 12-month rule did not capture the 2008 crisis trend well: +5.7% in 2008 against +22.0% for A2-D, whose
  energy, FX and metals positions (+1.28M together) turned faster. All arms lost about 6% in the 2009 reversal.
* So on unseen data the slow, low-turnover rule was not superior to the multi-speed frozen candidate. This is the
  caution in the mandate: slow momentum's strong 2023-26 showing (SB-005) is not a general law. A single 12-month
  lookback reacts late to a regime break; A2-D's faster components and lifecycle management did that job in 2008.
* Equal-risk construction (M2) at the calibrated scalar ran hotter than intended (realised 14.8%, ex-ante 12.8%):
  the scalar was calibrated in a calmer, less correlated period. Fixed-scalar construction is fragile; covariance-aware
  construction (class weights plus IDM) held target better.
* A2-D's own result here (+13.96%, Sharpe 0.66 on the window) is its first result on never-read history. It was
  registered as information only; it is recorded and does not change A2-D's status (no capital, prospective record).

## Status and next
H-SLOWFREQ-001: W1 formal SUPPORT, economically neutral on return, positive on turnover. W2 (prospective) is next: M1 and D1
need a shadow harness v3 (the SF switches added to the shadow harness, checksummed, verified trade-identical for A2D,
BASE and WEEKLY) and two more strategies in runner.js; W2 starts on the first scheduled record after that is committed
and is scored no earlier than 12 months later. The 2007-01 to 2009-05 window is now INSPECTED for these rules and for A2-D.
Implication for architecture: decide slowly where the economics are slow, but keep a faster path for regime breaks.
That points toward the "adaptive medium-term with uncapped long participation" family rather than a pure slow CTA.
