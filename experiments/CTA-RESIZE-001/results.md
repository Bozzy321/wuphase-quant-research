# CTA-RESIZE-001 results (run 2026-11-28, discovery 2009-06 to 2022)
Validity: every measurement copy reproduced its recorded final equity exactly (A2-D daily 19,291,357; base daily
15,853,016; A2-D weekly 23,775,820; base weekly 20,108,710). QC backtests: see infrastructure register (R1 RA-RD).

## Part A: executed resizes of established positions
| | A2-D daily | Base daily | A2-D weekly | Base weekly |
|---|---|---|---|---|
| Resize orders in established positions (events with complete 21-session windows) | 17,917 (17,837) | 16,727 (16,651) | 5,596 (5,563) | n/a (4,690) |
| Decreases: move vs matched controls h5 / h21 (daily sigma) | -0.06 (t -2.0) / +0.02 (t 0.2) | +0.05 (t 1.5) / +0.30 (t 5.1) | -0.11 (t -4.9) / +0.01 (t 0.1) | -0.08 (t -4.8) / +0.12 (t 1.7) |
| Increases: move vs matched h5 / h21 | +0.07 (t 1.8) / +0.26 (t 2.0) | +0.12 (t 3.7) / +0.41 (t 5.1) | +0.11 (t 2.8) / -0.08 (t -1.1) | +0.18 (t 3.6) / +0.07 (t 2.2) |
| Sum of change value vs keeping previous exposure, net of the change's cost, h5 / h21 | -5.17M (t -3.2) / -10.86M (t -2.8) | -4.82M (t -3.4) / -10.19M (t -2.9) | -2.72M (t -2.6) / -10.02M (t -2.2) | -2.12M (t -2.9) / -7.53M (t -1.8) |
Matched control: same market and year, established, no change, prior 5-session directional return within 0.25 sigma.
Unconditional control (established sessions without a change), A2-D daily: +0.10 at h5, +0.36 at h21 (trend drift).

Origins (A2-D daily; largest log component of the target change): forecast 15,461 events (component share 0.67),
rounding 1,649 (0.24), volatility 357, IDM 278, capital 85, cap 5, allocation 2. Value vs keeping at h21: forecast
-0.70M (after 1.62M of its own costs), rounding -7.77M (1,244 of 1,649 are decreases; timing -0.34 sigma at h21),
volatility -0.14M, IDM -0.07M. Base daily: forecast -2.12M, rounding -5.89M at h21. The rounding residual is exactly the
integer-contract rounding error (the six components reproduce the continuous target change identically), so these
events are trades in small positions where one contract is a large share of exposure.

## Part B: paired daily vs weekly attribution on the common price path
| | A2-D weekly vs A2-D | Base weekly vs base |
|---|---|---|
| Gross P&L difference (run level) | +4.16M (19.64 - 15.47) | +4.08M (16.07 - 11.99) |
| Gap P&L when weekly holds MORE than the daily target (daily would have cut) | +3.49M (13,443 decisions) | +3.07M (10,935) |
| Gap P&L when weekly holds LESS (daily would have restored) | -0.68M (12,600) | -0.47M (10,113) |
| Exposure effect total | +2.81M | +2.61M |
| Residual (path, compounding, portfolio interactions) | +1.35M | +1.47M |
| Cost difference (weekly minus daily, fees + slippage) | -0.33M | -0.17M |
| Held / daily-target ex-ante risk on skip decisions | 1.085 | 1.095 |

## Findings
1. Short-term mean reversion is not supported as the main mechanism. After daily decreases the market does not move in
   the position's direction more than matched controls at h21 under A2-D (+0.02, t 0.2), and at h5 decreases are mildly
   well timed in every run. (Base daily is the exception at h21: +0.30, t 5.1, where cuts preceded continuation.)
2. The weekly gain comes mainly from delayed reductions: holding exposure that daily sizing would have cut earned
   +3.5M (A2-D) because established trends keep their average drift (+0.36 sigma per 21 sessions) and the cuts carry no
   information about reversal. Delayed restorations cost much less (-0.7M).
3. Weekly carries about 8.5-9.5% more ex-ante risk on skip decisions, so part of the gain is higher average exposure to a
   positive-drift state; this is tested at matched ex-ante risk in CTA-WEEKLY-RISK-001.
4. Integer rounding in small positions is the largest single source of negative change value (exploratory reading of a
   registered measurement): one-contract changes in large-contract markets cut or add a large share of exposure.
5. Increases are informative (positive vs matched controls in most runs); decreases are not.
Limitations: change value assumes the changed exposure is held for h sessions with no later change, so horizon values
are not additive with later trades; matched controls condition only on market, year and 5-session return.
