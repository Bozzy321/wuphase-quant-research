# EX-001 Execution chronology of the CTA harness (research node, 2026-11-30)

Question (mandate 2026-11-30 s3): the harness decides at 19:00 New York on daily bars and fills at "the next bar's
open". Does that open come from before the order existed?

Sample: 64 orders from the Stage B A2-D run (BD2), stratified and fixed-stride within each group: 26 ordinary, 10
Friday decisions (weekend gap), 8 holiday gaps, 10 roll orders, 10 extreme fills (more than 2% from the submission
mid; selected on outcome, so excluded from average effects). 2011 to 2026, 35 contracts on New York exchange time,
29 on Chicago. Code: cell14.py (daily and minute quote bars, regular hours), cell15.py (extended-hours minute quotes).

## Chronology (all times UTC, from QC's exchange time zone)
* Information: in all 64 orders the last daily bar used by the decision ended before the order was submitted.
* Submission: 23:00 UTC in summer, 00:00 UTC in winter (19:00 New York).
* Execution: the daily bar whose open is used STARTS AFTER the submission in all 64 orders (0 of 64 before). QC's
  daily futures bars here are regular-session bars: about 09:30 to 17:00 New York for COMEX/NYMEX/CME New York-zone
  contracts, 08:30 to 13:20 Chicago for grains. The fill equals that session's opening ask (buy) or bid (sell) plus
  exactly 1 tick slippage (median 1.00 tick, every category). Median gap from submission to the price used: 870
  minutes on weekdays, 2,280 to 3,750 over weekends, up to 5,190 over holidays.
* Conclusion: no fill uses a price from before the order. The SB-007 statement that the fill bar "opens at 18:00 New
  York, one hour before the decision" was wrong (it assumed a Globex-session daily bar); corrected in SB-007.
  The harness's execution is valid but delayed: it waits for the next regular-session open instead of trading the
  overnight electronic market.

## What the delay costs (extended-hours quotes, cell 15)
* The overnight market was open and quoted at the decision time for all 64 orders: median 0 minutes to the first
  quote for New York-zone contracts, 60 minutes for Chicago grains (which reopen at 19:00 Chicago); weekends and
  holidays wait for the Sunday or post-holiday reopen.
* Spread at the first post-decision quote: median 2.0 ticks (p90 7.7). Median overnight spread 1.0 tick; spread at the
  regular open 2.0 ticks.
* Regular open minus the first post-decision quote, on the order's side, excluding the outcome-selected extremes:
  ordinary median -1.0 tick, mean +1.9 bp, adverse in 42%; Friday median 0.0, mean -0.4 bp; holiday mean -42 bp (n 8);
  roll orders mean +111 bp, adverse 70% (n 10: the deferred contract's first overnight quote is thin, so this measures
  quote quality as much as drift). The delay shows no systematic cost for ordinary orders; it adds noise (order-level
  sd of the order of 100 to 200 bp on gap days).
* Interpretation: for a strategy whose holding periods run from weeks to months, a half-day execution lag is not a
  material expected cost on this evidence. It is not free information either: the extremes come from gaps the
  strategy could not have traded around at 19:00 without accepting overnight liquidity.

## Decisions
* No separate execution harness is needed for validity. New executable work (H-SLOWFREQ-001) keeps the same execution
  model so arms stay comparable with A2-D, and reports one sensitivity: fill at the first post-decision extended-hours
  quote plus 1 tick, where QC has the data, to bound the timing effect.
* Roll orders deserve their own treatment: rolling at the regular-session open of the deferred contract rather than
  the first overnight quote is the safer default, which is what the harness does.
* Point-in-time quote checks for any new harness: reject a fill quote wider than k times the contract's trailing
  median spread at the same session phase, and wait for the next bar (no use of the completed day's range).
