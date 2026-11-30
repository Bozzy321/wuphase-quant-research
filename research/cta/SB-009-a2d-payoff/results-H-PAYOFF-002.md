# H-PAYOFF-002 opportunity expenditure (mandate 2026-11-30e section 4), 2026-11-30

Status label: EXPLORATORY. SB-009 named the idea (limit same-direction re-entry after a failed attempt) but registered
no numeric rule, so nothing here is a registered test. Independent investigation, not optimisation: one round value per
rule, stated before running, no alternatives tried. Code: research/cta/SB-009-a2d-payoff/hp2.py (run as committed at
83dbcfe) on the episode ledgers built by research/node2/mvm.py (A2-D at 10M, CE-002 CAP BASE at 1M, CE-M1-R0 = CE-002
CAP M1 at 1M). Research node, QC data only.

## Definitions (fixed before running)
* Unresolved opportunity, per market and direction d: consecutive d-episodes belong to one opportunity unless, between the
  previous d-exit and the next d-entry, the strategy held the opposite direction in one episode of at least 20 sessions,
  or more than 60 sessions passed. Failed attempt = episode P&L <= 0 (fills; open episodes at their marked value).
  f_prev = consecutive failed attempts immediately before an attempt (reset after a winner).
* Attempt budget (illustrative round value, not from SB-009): after 3 consecutive failures, every further attempt in that
  opportunity is skipped. Ledger-level counterfactual: skipped episodes removed, other positions unchanged.
* Persistent low exposure: after a failed attempt exits, keep 1/3 of its last position until the next attempt of the same
  opportunity, or until the opportunity ends (opposite episode of >= 20 sessions, or 60 sessions). Marked on the Panama
  series, no whole-contract rounding, sliver costs ignored (it replaces part of a later re-entry).
* Scarcity: a market is in a strong-trend state when |trailing 120-session sum r| / sqrt(120) >= 2 (point in time);
  months binned by the count of the 20 markets in that state at month end: 0-2, 3-5, 6-8, 9+.

## Opportunities and attempts
| | opportunities (per year) | mean attempts | risk spent (sum entry R / first R) | P&L (losses, wins) | resolved by a winner | first winner at attempt 1 / 2 / 3 / 4 / 5+ | 2+ attempts never resolved |
|---|---|---|---|---|---|---|---|
| A2-D 10-22 | 340 (27) | 4.19 | 3.95 | +8,110k (-19,434k, +27,544k) | 46% | 63 / 36 / 24 / 12 / 20 | 115, -7,297k |
| A2-D 23-26 | 107 (28) | 5.92 | 5.82 | -2,478k (-9,386k, +6,908k) | 40% | 11 / 12 / 3 / 4 / 13 | 41, -3,706k |
| BASE 10-22 | 249 (20) | 6.01 | 6.70 | +435k (-2,312k, +2,746k) | 45% | 39 / 20 / 17 / 14 / 22 | 89, -636k |
| BASE 23-26 | 82 (21) | 6.20 | 8.61 | -290k (-688k, +398k) | 51% | 7 / 12 / 7 / 2 / 14 | 29, -178k |
| M1 10-22 | 112 (9) | 1.69 | 2.05 | +1,039k (-1,689k, +2,728k) | 54% | 51 / 8 / 2 / 0 / 0 | 17, -404k |
| M1 23-26 | 39 (10) | 1.44 | 1.47 | +465k (-570k, +1,035k) | 56% | 20 / 2 / 0 / 0 / 0 | 4, -200k |
Share of opportunities with 1 / 2 / 3 / 4+ attempts: A2-D 27 / 14 / 11 / 47%; BASE 21 / 15 / 11 / 53%; M1 61 / 26 / 8 / 5%.
In 2023-26 the multi-speed books spent more risk per opportunity (A2-D 5.8 first-entry R against 4.0; BASE 8.6 against
6.7) and resolved no more often: the same number of opportunities a year, each one more expensive.

## Where the winning P&L came from, by failures before the attempt (f_prev)
| f_prev | A2-D n, win, P&L, winners' P&L (share) | BASE n, win, P&L, winners' P&L (share) | M1 n, win, P&L, winners' P&L (share) |
|---|---|---|---|
| 0 | 656, 17%, +3,188k, +16,381k (48%) | 572, 16%, +181k, +1,199k (38%) | 192, 46%, +1,364k, +3,088k (82%) |
| 1 | 412, 17%, +634k, +5,399k (16%) | 386, 17%, -69k, +460k (15%) | 44, 32%, +80k, +466k (12%) |
| 2 | 279, 14%, +6k, +2,992k (9%) | 269, 13%, -54k, +289k (9%) | 9, 44%, +61k, +210k (6%) |
| 3 | 203, 13%, +1,383k, +3,541k (10%) | 196, 12%, -144k, +155k (5%) | 0 |
| 4+ | 506, 12%, +421k, +6,139k (18%) | 581, 13%, +232k, +1,041k (33%) | 0 |
After three or more consecutive failures, A2-D still earned 28% of its winning P&L (9.7M) and BASE 38% (1.2M). Win rates
fall only slightly with f_prev (17% to 12%); late attempts are not much worse bets than first attempts.

## Attempt budget 3 versus the actual record
| | skipped attempts | skipped P&L (saved losses, missed wins) | top-10% episodes missed | effect 10-22 / 23-26 | marks return a year, vol, Sharpe (10-22, 23-26) |
|---|---|---|---|---|---|
| A2-D actual | | | | | +7.52%, 19.6%, 0.38 (0.85, -0.44) |
| A2-D budget 3 | 860 (42%) | +2,829k (10,115k, 12,943k) | 67, 12,916k | -2,156k / -672k | +5.64%, 14.4%, 0.39 (0.95, -0.80) |
| BASE actual | | | | | +6.37%, 15.6%, 0.41 (0.82, -0.32) |
| BASE budget 3 | 1,043 (52%) | +754k (1,483k, 2,236k) | 108, 2,232k | -701k / -53k | -1.21%, 7.7%, -0.16 (0.11, -0.72) |
| M1 | 0: never binds (at most 2 consecutive failures) | | | | +12.70%, 19.8%, 0.64 (0.90, 0.30) |
(Marks basis: Panama marks of the position path, no costs, divided by fixed capital; use for comparison across arms only.)

## Persistent 1/3 exposure after failures versus exit and re-entry
| | slivers | sliver marks P&L (10-22, 23-26) | marks return, vol, Sharpe (10-22, 23-26) |
|---|---|---|---|
| A2-D | 1,747 | +450k (+247k, +203k) | +7.84%, 19.4%, 0.40 (0.87, -0.42) |
| BASE | 1,716 | +51k (+43k, +8k) | +6.46%, 15.4%, 0.42 (0.83, -0.31) |
| M1 | 136 | -111k (-112k, +1k) | +11.98%, 19.1%, 0.63 (0.88, 0.28) |

## Participation when strong opportunities are scarce (description only)
Markets in a strong-trend state at month end, yearly mean of 20: 2010 2.3, 2011 1.4, 2012 0.7, 2013 2.2, 2014 1.8, 2015
1.6, 2016 1.0, 2017 0.7, 2018 1.1, 2019 1.8, 2020 2.4, 2021 1.5, 2022 2.3, 2023 0.1, 2024 0.6, 2025 0.8, 2026 1.4.
| months by strong markets | n (of which 2023-26) | A2-D P&L %/month, hit, markets held, effective positions, risk in strong markets | BASE same | M1 same |
|---|---|---|---|---|
| 0-2 | 156 (43) | +0.18%, 47%, 18.9, 13.3, 7% | +0.31%, 53%, 8.6, 5.7, 10% | +0.79%, 58%, 9.1, 7.8, 6% |
| 3-5 | 37 (3) | +2.90%, 76%, 18.9, 14.0, 27% | +1.22%, 70%, 8.5, 6.2, 25% | +2.08%, 68%, 9.0, 7.6, 16% |
| 6-8 | 4 (0) | +5.27%, 50%, 19.2, 15.0, 39% | +3.27%, 50%, 9.6, 6.9, 38% | +2.59%, 50%, 9.9, 8.7, 26% |
43 of the 46 months of 2023-26 fell in the scarce bin, against 113 of 151 before. In scarce months none of the books
shrinks: they hold the same number of markets with about the same diversification (A2-D 13 effective positions, M1 8),
so the risk simply sits in markets without strong trends (6-10% of risk in strong-state markets). M1 earned +0.79% a
month in scarce months against +0.18% for A2-D and +0.31% for BASE, through holding rather than re-entering. The
description does not support adding an entry-strength condition: participation in scarce months is already full, and the
books differ in what each position costs while it waits, not in whether they participate.

## Verdicts (exploratory; proposed log status for the coordinator)
* H-PAYOFF-002 "an attempt budget after failed same-direction attempts cuts whipsaw cost": it does cut cost (A2-D saves
  10.1M of losses, BASE 1.5M) but forfeits more in late winners (12.9M and 2.2M; almost all of that value is in top-decile
  episodes), so P&L falls in both periods, including 2023-26 (A2-D -0.67M, BASE -0.05M). Risk-adjusted: A2-D unchanged
  overall (0.39 against 0.38, lower volatility) and worse in 2023-26 (-0.80 against -0.44); BASE much worse. Not applicable
  to M1 (never binds). Proposed status: TESTED-NEGATIVE (exploratory, ledger-level counterfactual, budget value 3 not
  registered in advance by SB-009).
* Persistent 1/3 low exposure instead of exit and re-entry: small positive on the two multi-speed books (A2-D +0.45M,
  Sharpe 0.38 to 0.40; BASE +51k), small negative on M1 (-0.11M). Effects are within noise; record as exploratory, no
  promotion.
* The cost of an attempt budget is the late winners: 28% (A2-D) and 38% (BASE) of winning P&L arrived after 3 or more
  consecutive failures. Opportunity expenditure is better reduced by holding longer (as M1 does) than by refusing
  re-entry.
Limits: ledger-level counterfactuals assume other positions unchanged (portfolio risk scaling would react); marks ignore
costs; inspected data.
