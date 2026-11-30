# H-SLOWFREQ-001 registration (committed 2026-11-30, before any LEAN run of this rule and before the 2007-01 to 2009-05
window is read by anyone)

## Hypothesis
Slow trend signals with infrequent decisions beat the same signals with daily decisions net of costs, and beat A2-D, in
these 20 markets. Origin: SB-005 (research node, inspected 2009-06 to 2026-10 data). Twelve-month momentum rebalanced
monthly had the best net Sharpe of 13 simple rules (+0.64) and the only clearly positive 2023-26 result (+0.61). It is
one of 13 variants on inspected data, so its level is selection-biased. What this test can establish is narrower: does
monthly decision frequency itself add value against the same 12-month signal decided daily, on data nobody has seen?

## Rules (fixed now, no parameter is tuned)
* Universe: the 20 discovery markets, QC continuous futures, BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY mapping, the roll
  rules and contract specifications of the frozen harness. QC data only, no Object Store.
* Signal S: sign of the 252-session price change of the back-adjusted continuous series (12-month momentum). No scaling.
* Risk: sigma = EWMA of daily price changes, alpha 1/61, as in the harness. Position per market in risk units
  S / sigma, equal risk across markets, portfolio target 10% annual volatility using the harness's covariance and IDM
  (the "A2-D sizing" version) and, separately, a fixed scalar with no covariance or IDM (the "standalone equal-risk"
  version, scalar fixed from the pooled 2009-06 to 2022-12 risk of the rule: inspected data only).
* Arms (all five run once per window):
  M1 TS12m monthly: decisions on the first trading day of each month, positions held between decisions (no daily
     resizing). A2-D sizing.
  M2 TS12m monthly, standalone equal-risk.
  M3 TS12m monthly signal, contracts resized daily for volatility and portfolio changes with the harness's 10% buffer
     (this is how SB-005 modelled it: constant risk units, so its turnover figure excluded vol resizing). A2-D sizing.
     M1 against M3 separates "decide rarely" from "resize rarely" (links to H-PORTLAYER-001).
  D1 TS12m daily (same signal, decided and resized daily, 10% buffer as in the harness). A2-D sizing.
  A  A2D-v1 frozen, unchanged.
* Execution and costs: harness model unchanged (next session open, 1 tick slippage, measured fees, rolls 2 sides).

## Windows
W1 Untouched history: decisions from 2008-01-02 to 2009-05-29 (17 months), using 2007-01-03 onward for the 252-session
   lookback and the 61-session volatility. No other use of 2007-01 to 2009-05 is allowed before this run. A2-D needs
   longer warm-up than the data allow for its slow speeds; arm A in W1 is therefore run with whatever warm-up the frozen
   code requires and reported as information only if it cannot trade from 2008-01.
W2 Prospective: from the first shadow date after the arms are frozen, scored no earlier than 12 months later.
2023-2026 is never used to judge this hypothesis (inspected).

## Measures and decision (fixed now)
Net return, vol, Sharpe, max drawdown, turnover (contracts), costs, per class P&L, M1 minus D1 and M1 minus A monthly
differences with t.
* W1 SUPPORTS the frequency effect if M1 net return > D1 net return AND M1 costs < D1 costs. Otherwise NOT SUPPORTED.
  M1 minus M3 is reported as the resizing effect, information only (no decision rule in 17 months).
* W1 is 17 months dominated by the 2008 trend year; it cannot confirm superiority over A2-D, only flag a contradiction.
  "M1 beats A" in W1 is information only.
* Adoption of any slow monthly architecture needs W2 (12 months prospective) with M1 minus A > 0 and no drawdown beyond
  1.5x A's. Until then nothing is deployed.

## What would kill it
M1 net below D1 in W1 (frequency adds nothing out of sample), or M1 turnover not materially below D1 (implementation
does not deliver the low turnover the research model assumed).
