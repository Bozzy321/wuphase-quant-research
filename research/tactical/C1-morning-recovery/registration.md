# C1 morning recovery: registration of one native LEAN test at USD 1,000,000 (2026-12-01, before any code or run)

Source: research/tactical/ENTRY-001/candidates.md (C1). Evidence behind it is weak (PB long 4h entry value +0.067
daily vol, interval excluding zero in 2017-22 and 2023-26 only; about one such result is expected by chance across
the 72 event-horizon pairs tested). Every historical window 2010-2026 has been inspected, so this backtest is
IN-SAMPLE by construction: it can reject C1 or show that it is executable after costs; it cannot validate it. A frozen
prospective record follows only if the success criterion below is met. Rules are the candidates.md rules; the only
additions are implementation details stated here before any run. No parameter will be changed after results.

## Data and venue
* QC continuous futures, BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY mapping (as in ENTRY-001), MINUTE resolution,
  regular hours only (extended market hours off, as loaded in ENTRY-001). Limits stated: the overnight session is not
  traded or seen; for NKD the Japanese session is absent (QC regular hours for NKD are US hours).
* Markets (fixed, the ENTRY-001 hourly subset): ES NQ NKD ZN ZB 6E 6J GC CL ZC. Period 2010-01-01 to 2026-10-31.
* Contracts (CE-002 micro list and QC start dates): MES (from 2019-05), MNQ (2019-05), M6E, MJY (2010-12), MGC (2010-10),
  MCL (2021-07). Rule: standard contracts if the size rule gives at least 2 of them; otherwise the micro if its data
  exist; otherwise the standard contract if the size rule gives at least 1; otherwise skip the trade.
* Costs: Interactive Brokers fee model, plus 1 tick slippage per side (fill model on top of quotes, so bid/ask spread is
  paid natively when quote data exist). Margin: QC's futures margin model; an order the model rejects is counted.

## Signal (computed once a day at 18:00 New York from QC daily regular-hours bars of the standard contract, 400 sessions)
PB long and LR long exactly as in research/tactical/ENTRY-001/registration.md (sd = EWMA alpha 1/61 of close changes;
PB: 12-month and lagged 60-session trend up, 5-session drop of at least 2 sd, onset; LR: 3-session r sum <= -3 with
max true range >= 2 x ATR20, onset, first up close within 5 sessions; refractory 10 sessions per type within the
400-session window). Short mirrors (arm B): PB short and LR short (blow-off) from the same definitions.

## Trade rules (all arms)
* Entry: market order one minute after the next regular-session open of the market.
* Exit: market order at the end of the 4th regular-session hourly bar (hourly bars end on whole clock hours; the first
  bar ends at the first whole hour after the open), unless stopped earlier.
* Protective stop: stop market order 1.0 sd (signal-day sd) from the entry fill, against the position.
* Size: contracts = floor(5,000 / (sd x contract multiplier)) (0.5% of the fixed USD 1M capital per 1 sd). At most one
  position per market; nothing held overnight; no pyramiding.
* Daily risk check: the sum of open sd risk (contracts x multiplier x sd) may not exceed 2.5% of current equity; entries
  are processed in the fixed market order above and skipped when they would breach it (counted).
## Arms (separate backtests, same code, one switch)
* A: long PB and LR (C1).
* B: short PB and LR mirrors (control arm; ENTRY-001 expects about zero).
* C: random-day long placebo: on each market-day with 12-month sign up that is not an arm A signal day and not within 5
  sessions after one, enter long with probability 0.03 (numpy seed 20261201, draws in fixed market order every day),
  same entry, exit, stop and size rules. Measures the executable 4-hour drift of a random long entry in an uptrend.
* Cost stress: arm A again with fees x2 and slippage 2 ticks, and fees x3 and slippage 3 ticks (spreads unchanged).

## Reported
Standalone net and gross (gross = net plus fees plus slippage), by period 2010-16, 2017-22, 2023-26; costs; turnover
(contracts, notional / capital per year); margin use; risk-check skips; trade level: share of trades where the expected
recovery happened (price at the scheduled exit above the entry), MFE and MAE in sd, capture (P&L / MFE), and losers by
first matching cause: execution (mid-to-mid P&L >= 0 but net < 0), sizing (loss > 2 x the 5,000 risk budget, gap or
rounding), management (stopped out but the price at the scheduled exit was above the entry, or MFE >= 0.5 sd before
closing at a loss), timing (exited below entry at the 4th hour but the session closed above the entry), direction
(otherwise: the recovery did not happen).

## Success criterion (stated now)
Arm A passes only if (1) the mean monthly net P&L of A minus C over 2017-01 to 2026-10 is positive with a month-block
bootstrap 95% interval excluding zero, and (2) A's net P&L in 2023-26 is positive. Otherwise C1 is archived. Only if A
passes: a combined run with CE-M1-R0 in one shared USD 1M book with risk budgets stated in an amendment before that run,
then a frozen prospective record.
