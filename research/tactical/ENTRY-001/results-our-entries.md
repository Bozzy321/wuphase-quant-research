# ENTRY-001 Task 2: were our actual entry timings better than random timing in the same environment? (2026-12-01)

Code e1_ours.py at 8242110 (research node, entry001.ipynb), raw tables outputs/o_e1ours.txt. Episodes from the unchanged
mvm.py ledger, orders read inside the kernel: A2-D = BD2 (project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102,
USD 10M; 42,439 filled orders, 2,056 episodes, +5,632,210, matching results-A2D-ledger.md) and CE-M1-R0 (project
40220870, backtest 522d33a0e8bfdc14297edefce91b834a, USD 1M; 3,936 orders, 245 episodes, +1,504,652). Each episode's
entry is treated as an event at its decision date in its direction, entered at the next regular-session open, against
the amendment 2 controls (same market, direction, 12-month sign, volatility tercile; all eligible dates in the next
252 sessions, pooled). Units: entry-date daily vol, net of 3 ticks. Exploratory: inspected data, read-only use of
existing backtests.

## Timing value of the entries (EV = our entry minus random entries in the same environment)
| | n | EV 1d | EV 5d | EV 20d | EV 60d | notes |
|---|---|---|---|---|---|---|
| A2-D long | 975 | +0.01 [-0.04,+0.06] | +0.01 [-0.14,+0.16] | +0.03 [-0.39,+0.43] | +0.16 [-0.69,+0.92] | MAE20 +0.38* (less adverse than controls) |
| A2-D short | 944 | -0.01 [-0.07,+0.04] | +0.10 [-0.09,+0.30] | -0.06 [-0.54,+0.43] | -0.16 [-1.05,+0.76] | 2017-22 F5 +0.50* only |
| M1 long | 122 | +0.24 [+0.07,+0.42]* | +0.18 [-0.21,+0.60] | +0.79 [-0.14,+1.85] | +1.08 [-0.60,+2.98] | UB +12 points*; 2023-26 F60 +2.93* |
| M1 short | 110 | -0.09 [-0.23,+0.06] | +0.26 [-0.19,+0.75] | +1.02 [-0.22,+2.44] | +0.92 [-1.09,+3.07] | 2023-26 F20 +1.55*, F60 +4.27* |

By period (A2-D, 20 sessions): long 2010-16 +0.38, 2017-22 -0.14, 2023-26 -0.25; short -0.51, +0.78, -0.28, all with
intervals spanning zero. By class (both sides, 20 sessions) every A2-D class is within noise (-0.33 metals to +0.26
equity).

Reading:
1. A2-D's entry timing is exactly as good as random timing in the same directional environment, on both sides, at every
   horizon, in every period. Its entries neither add nor destroy value; the result of an A2-D trade is decided by the
   environment it trades in and by what happens after entry. The 2023-26 losses are therefore not a timing failure of
   the entries; they come from the environment (the trend baseline halved, results.md) and from management after
   entry (results-A2D-ledger.md: giveback and repeated attempts).
2. CE-M1-R0's entries look better than random: long entries +0.24 on the first session and a 12-point better chance of
   +1 before -1; 20 and 60 session EV positive on both sides (+0.8 to +1.1, z 1.2 to 1.6), significant in 2023-26.
   n is small (29 to 48 per period cell) and the tests are many, so this is a lead, not a finding. A conjecture for
   why: M1 decides once a month on a slow signal, so its entries are not triggered by a recent move and avoid buying
   after extended short-term runs; the A2-D multi-speed blend enters on faster signals right after moves.

## Loss attribution: closed losers that never became meaningfully favourable (MFE < 1R)
First matching rule (registration): execution (marks P&L >= 0 but fills < 0), direction (random timing in that market,
direction, 12-month sign, volatility tercile and period also lost over the same holding period, c_k <= 0), timing
(c_k > 0 but our entry did worse), sizing (our entry did at least as well, episode resized to 2x), management (the rest).
| | n | loss | direction | timing | management | sizing | execution |
|---|---|---|---|---|---|---|---|
| A2-D all | 1,077 | -8.60M (30% of closed losses) | 382, -4.74M (55%) | 220, -2.55M (30%) | 5, -0.00M | 3, -0.01M | 467, -1.30M (15%) |
| A2-D 2010-16 long / short | 200 / 205 | -1.34M / -1.79M | -0.65M / -1.02M | -0.38M / -0.46M | | | -0.30M / -0.31M |
| A2-D 2017-22 long / short | 143 / 134 | -1.24M / -0.90M | -0.59M / -0.51M | -0.50M / -0.26M | | | -0.15M / -0.12M |
| A2-D 2023-26 long / short | 196 / 199 | -1.62M / -1.73M | -0.78M / -1.19M | -0.63M / -0.32M | | | -0.21M / -0.21M |
| M1 all | 40 | -0.57M (26% of closed losses) | 20, -0.34M (61%) | 14, -0.22M (38%) | 0 | 0 | 6, -0.01M |

How to read this honestly:
* The median A2-D never-favourable loser lasted 2 sessions. Over 1 or 2 sessions the environment has no positive
  expected value after costs (baseline F1 -0.06, F5 +0.00), so c_k <= 0 for most of them: "direction" here mostly means
  "there was no edge at the horizon this trade lived", not "we were on the wrong side of the trend". These are the
  cost of short-lived attempts that the multi-speed blend opens and closes quickly; the same conclusion as the ledger's
  repeated-attempt tag, from another angle.
* "Timing" (environment positive over the holding period, our entry worse) is 30% of these losses for A2-D and 38% for
  M1. Conditioning on the trade being a loser pushes our side of the comparison down by construction, so this bucket is
  an upper bound on timing damage; the unconditional timing EV above (zero for A2-D) is the right measure of timing skill.
* Management and sizing are essentially empty for never-favourable losers: if the market moved our way from entry to
  exit, the episode rarely lost while staying below 1R. Management and sizing losses live in the OTHER loser group
  (favourable then lost, 405 episodes and -14.4M in results-A2D-ledger.md), which this rule set does not cover.
* Execution: 467 A2-D episodes (-1.30M) lost on fills while their close-to-close marks were flat or positive: -0.88M in
  2010-22 (about 68k a year) and -0.42M in 2023-26 (about 110k a year). Per year it is NOT concentrated before 2023, so
  it is not explained by the pre-2023 quote-quality residual (SB-007b); it is the fill bar's open-to-close leg, roll
  spreads and fees on trades that live one or two sessions, i.e. a real cost of short-lived attempts.
* The 2023-26 short book (-1.73M in never-favourable losers) is dominated by "direction" (-1.19M): shorts opened where
  random shorting in the same environment also lost over the trade's life. That matches the bear-reversal diagnosis
  (H-BEARREV-001): in 2023-26 the environment for shorts was poor, not the entry timing.

## Summary for decisions
Our entries are not the problem for A2-D: timing value zero, losses of never-favourable trades are short-lived attempts
in environments without edge at that horizon plus pre-2023 fill noise. M1's slow, monthly entries show signs of positive
timing value against random entries in the same environment (small samples). Neither result suggests a retrospective
entry filter; none is proposed.
