# SB-008 Fast versus slow direction: agreement, disagreement, drift and regime (EXPLORATORY, research node, 2026-11-30)

Code cell19.py and cell20_21.py. 20 markets, 2010 to 2026-10, returns in risk units (price change / lagged EWMA
sigma). Slow direction = sign of the 250-session move; fast = sign of the 20-session move. Sampled every 5 sessions;
outcomes from the next session in the SLOW direction, in vol units; t = across-market cluster (mean per market, then t
over 20 markets). Overlap within a market remains, so t is still somewhat overstated. Splits are fixed, not fitted.

## 1. States (raw, slow-direction outcome)
| State | share | R5 | R20 | R60 | R120 | MAE20 | slow flips within 60 |
|---|---|---|---|---|---|---|---|
| bull aligned | 0.34 | +0.042 (2.4) | +0.071 (2.3) | +0.089 (1.6) | +0.120 (1.6) | -0.62 | 0.29 |
| bear aligned | 0.26 | -0.005 | -0.045 | -0.064 (-0.9) | -0.058 | -0.61 | 0.33 |
| fast-up in slow-down | 0.20 | -0.012 | -0.028 | -0.086 (-1.6) | -0.115 (-1.7) | -0.60 | 0.46 |
| fast-down in slow-up | 0.20 | +0.044 (2.1) | +0.077 (2.0) | +0.092 (1.7) | +0.101 (1.4) | -0.59 | 0.39 |
Dips inside slow uptrends carried the slow direction as well as aligned uptrends did. Slow downtrends did not continue
on average, aligned or not. Adverse excursion over the next 20 sessions is the same in every state (about -0.6 vol
units), so disagreement does not mark a riskier entry by that measure.
Splits of the disagreement states: rallies inside slow downtrends that the 60-session move does NOT confirm reversed
against the slow side most (R60 -0.138, t -2.8); deep fast moves (|z20| >= 1.5) are rare (205 and 301 samples) and
mixed.

## 2. Drift control (point in time, no overlap with the signal window: mean of sessions t-750 to t-251)
| State | R60 raw | R60 beyond prior drift | 2010-22 | 2023-26 |
|---|---|---|---|---|
| bull aligned | +0.041 (0.7) | +0.014 (0.5) | -0.009 | -0.076 (-0.8) |
| bear aligned | -0.057 (-0.8) | +0.055 (1.2) | +0.168 (2.1) | -0.375 (-3.9) |
| fast-up in slow-down | -0.085 (-1.5) | +0.008 (0.2) | +0.090 (1.6) | -0.221 (-2.1) |
| fast-down in slow-up | +0.070 (1.4) | +0.007 (0.2) | -0.044 (-1.2) | +0.042 (0.4) |
(Rows here need 500 sessions of prior history, so the raw values differ slightly from table 1.) A first version of
this control used a drift window overlapping the signal and produced uniformly negative results; that was an artefact
and is withdrawn (kept in cell20_21.py with the explanation).

## Reading
1. Most of the up/down asymmetry in slow trends is structural drift: once each market's own earlier drift is removed,
   all four states are close to zero over 2010-2026, and slow downtrends are not worse than slow uptrends.
2. Requiring fast and slow to agree would not have helped on average: disagreement states were neither better nor
   worse than aligned ones beyond drift, and dips in uptrends carried the slow trend fully. This supports the
   mandate's caution against an all-horizons-agree rule.
3. The 2023-26 failure has a specific shape: established downtrends (bear aligned) reversed hard beyond drift (-0.375
   vol units over 60 sessions, t -3.9), and rallies inside downtrends kept going (-0.221 for the slow side). In
   2010-22 the same bear-aligned state paid (+0.168, t 2.1). So the regime change was about how downtrends ended, not
   about trend following at large.
4. A2-D link (not established, a hypothesis): its 2023-26 losses were concentrated in short-lived trades; the obvious
   next check is whether those were disproportionately shorts in bear-aligned states. Testable with the BD2 episode
   list and sides, no new parameters.
## Hypotheses
H-FASTSLOW-001 (disagreement states carry distinct slow-direction value): NOT SUPPORTED beyond drift on 2010-2026.
H-DRIFT-001 (slow-trend asymmetry between up and down is mostly prior structural drift): SUPPORTED, exploratory.
H-BEARREV-001 (2023-26 downtrend reversals explain much of the recent CTA damage; downtrend exhaustion is identifiable
point in time): OPEN, next.

## Disclosures added 2026-11-30 (mandate)
* Common endpoint: samples stop 121 sessions before the end of the data for every horizon (so the 5- and 20-session
  outcomes exclude the last 121 sessions too). Future measurements use horizon-specific endpoints.
* Dependence: samples every 5 sessions overlap within a market for horizons above 5, and markets co-move; clustering by
  market handles the second only partly. t values are indicative.
* Drift removal is for attribution only. Structural premia (equity and commodity risk premia, carry) may still be
  legitimate sources of return to hold deliberately; they are a separate design question, not noise.
