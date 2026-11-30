# SB-009 A2-D payoff structure and H-BEARREV-001 (execution-level ledger, 2026-11-30)

Source: every fill of the Stage B A2-D run (BD2, 2010-06 to 2026-10), grouped into 2,037 closed position episodes
(19 still open at the end are excluded; they were mostly long-running winners). P&L per episode = actual fill cash
flows minus fees (rolls and resizes included). "Early" = closed within 28 calendar days (about 20 sessions); early
closure is not the same as a loss and both are shown. Long and short episodes are sized by the same rules and are
similar in number (10-22: 687 long, 675 short; 23-26: 350 long, 325 short), so dollar totals are comparable, but this is
not a full dollar-risk normalisation.

## Long versus short by period ($k, episodes, share profitable)
| | 2010-22 long | 2010-22 short | 2023-26 long | 2023-26 short |
|---|---|---|---|---|
| All closed episodes | +6,516 (687, 17%) | +2,248 (675, 15%) | -1,706 (350, 11%) | -3,628 (325, 10%) |
| Early, <= 28 days | -3,574 (479, 9%) | -3,745 (449, 7%) | -2,397 (268, 9%) | -2,076 (259, 8%) |
| Middle, 29-90 days | -2,245 (106, 11%) | -2,707 (107, 9%) | -1,855 (56, 13%) | -1,365 (41, 7%) |
| Long, > 90 days | +12,335 (102, 60%) | +8,700 (119, 50%) | +2,545 (26, 23%) | -187 (25, 40%) |
By class, 2023-26 ($k, long / short): equity +786 / -492; rates -1,152 / -576; fx -1,377 / -337; metals +1,616 / -673;
energy -895 / -1,272; ags -685 / -278. In 2010-22: equity +2,573 / -1,788; rates +1,659 / +2,175; fx -1,535 / +2,576;
metals +1,368 / -979; energy +720 / +1,507; ags +1,731 / -1,243.

## What it shows (per year: 2010-06 to 2022-12 = 12.6 years; 2023-01 to 2026-10 = 3.8 years)
1. Trend following's payoff shape is clear in 2010-22: 91% of long and 93% of short early attempts lost, and early plus
   middle attempts cost about 0.97M a year in total; 221 long-held episodes (> 90 days) earned 21.0M, about 1.67M a
   year. The edge is entirely the winner tail paying for many cheap failures.
2. In 2023-26 both sides of that equation moved. Failed attempts became more frequent (early plus middle episodes 163 a
   year against 91) and cost about 2.0M a year (equity was roughly 1.3 times larger, so the cost per dollar rose about
   1.5 times). The winner tail shrank from 1.67M to 0.62M a year: long winners from 0.98M to 0.66M a year, short
   winners from +0.69M to -0.05M a year (25 short episodes held beyond 90 days netted -0.19M).
3. H-BEARREV-001, A2-D side: the extra 2023-26 loss on shorts (-3.6M against -1.7M on longs, with similar episode
   counts) did NOT come from shorts failing faster: early short attempts cost about the same as early long attempts
   (-2.1M against -2.4M). It came from the absence of profitable long-lasting shorts. That is consistent with
   established downtrends reversing (SB-008), and it is spread across classes: every class lost on shorts, while longs
   still made money in equity and metals. Connection now shown in dollars at the trade level; the causal "bear
   reversal" label still rests on SB-008's state analysis, not on tagging each A2-D short by state (next step).
4. Not a reason to remove shorts: in 2010-22 shorts earned +2.2M overall and +8.7M from long-held shorts, with rates,
   FX and energy shorts among the best contributors.

## Implication for payoff construction (mandate s2)
The decisive quantities are (a) the cost per failed attempt and the number of attempts, and (b) how much of the rare
large moves the strategy keeps. Neither requires predicting which trend will succeed. Two construction ideas follow,
neither tuned:
* H-PAYOFF-001 probe and scale: enter new trends at a fraction of full risk and add risk only as the move proves
  itself (progress in entry-volatility units), keeping established trends uncapped. Expected effect: lower cost per
  failed attempt, slightly later full participation in winners. Directly measurable on the episode ledger first.
* H-PAYOFF-002 attempt budget: limit how often a market can be re-entered in the same direction after a failed attempt
  within a short window (repeated whipsaw cost), without touching the first entry.
Both are tested first as lightweight simulations on the research node, with fixed fractions chosen from simple
round numbers (1/3 and 2/3 of full size), then natively if worthwhile.

## Status of the H-PAYOFF-001 simulation
cell22.py (probe and scale vs full-size entry on the same BLEND20-260 direction, sizes 1/3, 2/3, 1 fixed in advance,
compared at equal volatility) is written and committed but NOT yet run: the research notebook session closed when the
notebook exceeded QuantConnect's 128,000-character save limit, and the kernel state (SIG) was lost. Next session starts a
fresh, modular notebook (data-loading cell, then one cell per study, no pasted data blocks) and runs it first.

## Addendum 2026-11-30 (mandate): reconciliation and equity normalisation
* Reconciliation: total run P&L = final equity 15,628,780 - 10,000,000 = +5.63M. Closed episodes (2,037) = +3.43M.
  The 19 episodes open at the end therefore carry about +2.20M (residual method: the open positions' mark-to-market is
  not separately rebuilt from fills; most are long-running winners such as 6J, ZT and CL). Interest is not credited in
  the harness. Any attribution that ignores open episodes understates the winner tail, most of all in 2023-26.
* Equity-normalised (each episode's P&L divided by account equity on its entry date, from QC's equity chart; summed):
  | | early | middle | long | total |
  |---|---|---|---|---|
  | 2010-22 long | -29.8% | -18.9% | +104.1% | +55.4% |
  | 2010-22 short | -32.1% | -22.5% | +69.2% | +14.6% |
  | 2023-26 long | -13.9% | -11.1% | +14.6% | -10.4% |
  | 2023-26 short | -12.2% | -8.1% | -1.3% | -21.6% |
  Per year: the cost of early and middle attempts rose from 8.2% to 11.8% of equity a year (1.45 times); closed long-held
  winners fell from 13.8% to 3.5% of equity a year; long-held shorts from 5.5% to -0.3% a year. The dollar picture holds
  after normalisation.
* Still to do (needs the research node, fresh modular notebook): risk normalisation (dollar volatility at entry), and
  for each episode maximum favourable and adverse excursion, peak-to-exit giveback and profit capture, plus tagging each
  short with its SB-008 state at entry. Until then "winner" means a profitable closed episode, not a measured
  favourable excursion.
