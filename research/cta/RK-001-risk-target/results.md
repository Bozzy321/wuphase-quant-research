# RK-001 Risk target versus effective risk in the CTA harness (2026-11-30)

Sources: harness code (main_ev.py sizing, wplib rz_guard), shadow records of 30 Nov 2026 (A2D, BASE, WEEKLY), Stage B
risk tables, CTA-RESIZE-001. No new backtests.

## What "10% target" means in the code
Contracts per market n = a_k x F_k x (0.10 / sqrt(252)) x equity x IDM / sigma_k, with a_k equal risk per class then
per market, F the forecast clipped to [-2, +2], and IDM = 1 / sqrt(x'Cx) for x = a_k x sign(F_k) (capped 2.5).
So 10% is the portfolio volatility only when every |F| = 1. It is a scaling constant, not a limit:
* stronger forecasts raise risk (up to twice the target at |F| = 2), weaker ones lower it;
* IDM uses signs only, so when the strongest forecasts sit in a correlated cluster (today: short rates and short FX),
  the realised ex-ante risk of the target portfolio exceeds 10%;
* the notional cap (2x equity per market) and IDM cap (2.5) bind only at extremes;
* there is no portfolio-level risk limit. The only guard (GUARD) is switched off and applies only to the weekly
  diagnostic.

## Snapshot 30 Nov 2026 (decision 27 Nov)
| | ex-ante held | mean abs forecast | held / target contracts, median (mean, max) |
|---|---|---|---|
| A2D | 12.65% | 1.07 | 0.98 (0.97, 1.57) |
| BASE | 14.37% | 1.05 | 0.98 (0.92, 1.74) |
| WEEKLY | 18.76% | 1.07 | 1.21 (1.39, 2.61) |
A2D and BASE hold their targets (median 0.98): their excess over 10% is the target itself, from strong correlated
forecasts. WEEKLY adds drift on top: held positions average 1.39x target because established positions are not cut.

## Over time (Stage B window, report tables)
Mean ex-ante held 8.68% for A2-D (target portfolio 8.56%) and 8.87% for base; realised volatility 10.17% and 10.63%.
On average the portfolio sits below 10% ex-ante (average |F| below 1, and the 252-session correlation lags) and
realises close to 10% because correlations rise in stress. Today's 12.65% is the upper side of that range.

## Rescaling attribution (CTA-RESIZE-001, 2009-2022, already measured)
Origins of A2-D daily target changes in established positions, by largest log component: forecast 15,461 events,
integer rounding 1,649, volatility 357, IDM 278, capital 85. Value of the changes against keeping the old exposure (21
sessions, net of the change's own cost): forecast -0.70M, rounding -7.77M, volatility -0.14M, IDM -0.07M.
H-PORTLAYER-001 (the weekly gain comes from not rescaling for portfolio-level IDM/correlation changes) is NOT
SUPPORTED: IDM-driven changes are few and worth -0.07M. The weekly gain comes from delayed reductions of forecast and
rounding origin, i.e. from holding more exposure in established trends (CTA-RESIZE-001 Part B).

## Consequences for new architectures
* Separate the two jobs. Discretionary resizing (forecast, rounding) can be infrequent; risk control cannot.
* Every new executable model keeps daily mandatory checks: per-market overshoot (H-SLOWFREQ amendment 1: held above 1.5x
  target is cut), notional cap, margin, expiry and rolls.
* A portfolio-level hard limit is still missing. Proposal for the next harness version (not applied to frozen A2-D):
  if held ex-ante risk exceeds 1.5x the nominal target, scale all positions toward target that day. Its cost and
  effect are to be measured as its own registered test, not tuned.
* Rounding: in small positions one contract is a large share of exposure, and rounding changes lost 7.8M. Capital
  efficiency work (micros) addresses the same problem from the instrument side.
