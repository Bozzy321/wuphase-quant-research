# Why trend returns weakened after 2010: evidence and conjecture (2026-11-30)

Sources: AQR TSMOM factors 1985-2026 (research/history/AQR-TSMOM/results.md, context only, gross, about 58 instruments)
and our own 20 discovery markets from QC (trend_weakening.py, run on the research node; only 2009-06 onward is read,
2007-2009 stays reserved). Our data cannot see before 2010, so the long-run contrast is AQR's and the mechanism tests are
inside 2010-2026 only.

## Evidence
1. The decline is real and long-lived in the published record: AQR's 12-month factor had a Sharpe of about 1.6 in the
   1980s and 1990s, 1.13 in the 2000s, 0.46 in the 2010s and 0.32 in 2020-26, with a 78-month underwater spell ending in
   2022. Our period is the weak half.
2. Inside our data the monthly TSMOM return per market (sign of the 12-month move times the next month, vol units) was
   +0.113 in 2010-15 (t 2.9 across markets), +0.018 in 2016-22 (t 0.6) and +0.011 in 2023-26 (t 0.3). The 12-month
   rule's net Sharpe in risk units: +1.18, +0.51, +0.61.
3. Strong trends kept paying. Conditional on a large 12-month move (|R12| >= 1 vol unit) the next month earned +0.11 and
   +0.06 (2010-15, buckets 1-1.5 and >= 1.5), +0.10 and +0.16 (2016-22), +0.16 and +0.14 (2023-26). The slope of next
   month on the 12-month move is the same in all three periods (+0.053, +0.053, +0.050).
4. What changed is the mix: (a) weak-trend months turned into losses (|R12| < 0.5: +0.111 in 2010-15, -0.128 in 2016-22,
   -0.049 in 2023-26); (b) in 2023-26 large trends became scarcer (share of market-months with |R12| >= 1: 42%, 41%, 27%;
   mean |R12| 1.02, 0.99, 0.74), most of all in rates (1.21 to 0.60), FX (0.92 to 0.63) and energy (1.04 to 0.54);
   (c) average pairwise correlation of daily returns across the 20 markets rose from 0.09 to 0.12 to 0.17, so fewer
   independent bets.
5. This matches the trade-level picture: A2-D's edge sits entirely in large-move windows (+34.0M marks inside, -18.5M
   outside; research/node2/results-A2D-ledger.md) and the fixed-rule supply of such windows fell from about 7 to about 3
   a year in 2023-26 (partly truncated at the end of the data). By class, 2023-26 TSMOM was positive in equity and metals
   and negative in rates, FX, energy and ags, the same split as A2-D's 2023-26 P&L.

## Conjecture (not tested here)
* Policy anchoring: near-zero rates and forward guidance in the 2010s, then pegged-looking policy paths after 2023,
  compressed rate and FX trends; the 2022 inflation repricing was the exception that paid (AQR +24.7%, our arms
  +23.5% in 2022). Plausible for the rates and FX collapse in |R12|, but our data only show the effect, not the cause.
* Crowding and faster mean reversion in weak trends (more systematic capital, more short-horizon liquidity provision)
  would explain why weak-trend months turned negative while strong trends still paid. Not identifiable from prices
  alone.
* Higher cross-asset correlation (risk-on and risk-off, dollar and rate shocks) reduces breadth; evidence item 4c shows
  the rise, not its cause.
* Selection: the 1985-2009 record includes the strategy's discovery period; part of the decline may be the usual
  post-publication decay. AQR's own reconstruction cannot separate that.

## What it implies for WuPhase research (no new rule is derived from this)
The weakness is concentrated in time spent in weak or ambiguous trends, not in the response to strong trends. That
points at participation and breadth (how much risk sits in weak-signal markets, how correlated the book is) rather than
at faster or more elaborate signals; it is consistent with H-SLOWFREQ-001 and with AS-001's slow symmetric result.
Any rule built on "trend size" would have to be registered and tested out of sample, not read off this table.


Note added 2026-12-01 (DI-001): rerun on the clean data layer qualifies items 2 to 4: FX 2010-15 trend size and the
2016-22 weak-trend losses were largely QC data artefacts (DD-009, DD-010); the decline and 2023-26 scarcity hold. See
research/data-layer/reassessment.md. The text above is unchanged.
