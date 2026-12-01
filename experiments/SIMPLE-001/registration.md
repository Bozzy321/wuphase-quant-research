# SIMPLE-001: a 30-second breakout trend system as a complete book at USD 1M (registered 2026-12-01, before any code or run)

Mandate 2026-12-01e (philosophy reset) and 2026-12-01d part A. Native LEAN on QuantConnect's own futures data, simulation
only. No optimiser, no Object Store, no parameter search. Every number below is fixed here and is not changed after any
result is seen. The 2009 to 2026 history is already inspected for trend: results are diagnostic, not validation.

## The system in 30 seconds
* Opportunity: sustained directional moves in any liquid futures market, long or short.
* Why it exists: information diffuses slowly, hedging and policy flows push prices persistently, investors anchor; trends
  last long enough to pay for many small losses (positive skew).
* Entry: the daily close is above the highest close of the preceding 100 sessions (long) or below the lowest close of
  the preceding 100 sessions (short); the order fills at the next session open.
* Risk: a fixed fraction r of current equity per trade. Contracts n = floor(r x equity / (4 x ATR(20) x dollars per
  point per contract)), whole contracts, in the finest contract CE-002 amendment 1 item 1 allows (micro if it is a
  candidate on that date). n below 1 means the trade is skipped. No forecast scaling, no resizing during the trade.
* Exit: trailing stop at 4 x ATR(20) from the best close since entry, ratcheting (it never loosens); a close beyond the
  stop exits at the next open. Nothing else exits a trade: no target, no time limit, no reversal (an opposite breakout
  while a trade is open is ignored). Re-entry only on a later new 100-session extreme.
The values 100 and 4 are taken unchanged from the equity trend system's philosophy (a blind transfer, not tuned on
futures).

## Definitions
* Prices: each market's series is stitched by differences from the contract the harness roll rule selects (DATAFIX,
  XS-002 harness rules for contract choice and rolls). ATR(20) = simple mean of the last 20 true ranges of that series
  (high and low shifted by the same stitching offset as the close). The breakout needs 101 closes and 20 true ranges.
* Micro contracts: a micro trades its parent's signal; its dollars per point = parent multiplier x (micro notional /
  parent notional of the two target contracts). The instrument is fixed at entry and kept until exit (rolled within it).
* Orders: decisions at 19:00 on days with new data, market orders filled at the next bar. Costs: QC fees (Interactive
  Brokers model) plus 1 tick slippage per contract per side, rolls included. Fill cap (DD-007): every fill price before
  slippage is capped to the traded high and low of the bar it fills on; the capped count and dollar effect are reported.
* Rolls: held contracts roll into the target contract when both are priced; if the held contract reaches its roll date
  unpriced in the target, the trade is closed (counted).
* Trading window: no entries before 2010-07-01; data from 2009-06-01 for warm up; statistics 2010-07-01 to 2026-10-30.

## Universes
* A: the 20 discovery markets ES NQ RTY NKD ZT ZF ZN ZB 6E 6J 6B 6A GC SI HG CL NG ZW ZC ZS, micros MES MNQ M2K M6E MJY
  M6B M6A MGC SIL MCL where CE-002 amendment 1 item 1 allows. Every market with enough data is tradable.
* B: the XS-002 mechanical universe, rule unchanged (registration-XS-002-003.md rules 3 and 4; 28 markets ever eligible
  per addendum-XS-002-universe.md: ES NQ RTY ZT ZF ZN GE 6E BTC VX GC SI HG CL NG ZW ZC ZS HE LE RB HO KE ZM ZL GF SB BZ).
  Only those 28 are loaded: the rule is evaluated per market on its own data, so the other 66 candidates can never
  become eligible and loading them changes nothing. Monthly point in time eligibility gates new entries; an open trade in
  a market that leaves eligibility runs to its stop (the stop is the only exit). Micros MES MNQ M2K M6E MGC SIL MCL MBT
  under the same candidate rule.

## Data treatments (not strategy rules)
* FX (DD-008, DD-008b): no clean loader has been relayed, so FX signals are masked: no new entries in 6E 6J 6B 6A 6C or
  their micros before 2017-03-01, and none in 6M before 2018-12-01. Stops of open trades are not masked (none can be
  open before those dates).
* GE (DD-008b, stale from 2023-06-16): no new GE entries from 2023-04-01; a GE trade still open on the first decision on
  or after 2023-04-01 is closed and counted.

## Solvency safeguards (the only portfolio rules)
* Margin ceiling 50%: an entry is skipped if margin used plus the initial margin of today's earlier entries and of this
  entry (QC's buying power model) would exceed 50% of equity.
* Open risk ceiling 20 x r: open risk = sum over open trades of max(0, distance from close to stop) x contracts x
  dollars per point. An entry is skipped if open risk plus its own initial risk would exceed 20 x r x equity.
* Same day entries are processed in alphabetical order of the market symbol. Exits are processed before entries.
No IDM, no vol targeting, no correlation caps, no notional caps.

## Arms (one run each, all at USD 1,000,000)
S-A-025, S-A-050, S-A-100, S-A-200: universe A at r = 0.25%, 0.5%, 1.0%, 2.0%.
S-B-025, S-B-050, S-B-100, S-B-200: universe B at the same four levels. All eight are reported; none is selected for
the standalone answer.
CE-P (code check): CE-M1-R0's rule ported into this harness (12-month sign frozen monthly, CE-002 eligibility loop at the
fixed USD 1M capital and 10% target, class equal weights, IDM capped at 2.5 on signed exposures, EWMA 1/61 risk, 2 x
equity notional cap per market, monthly hold with the 1.5 x overshoot rule, buffer of 10% of the unit position). It is
compared with CE-M1-R0 (CE-002 backtest 522d33a0...: +5.63% CAGR, Sharpe 0.59, max DD -25.2%). If CAGR differs by more
than 1 point or Sharpe by more than 0.10, every combined result is labelled "against the CE-M1 proxy".

## Combined book (rule fixed now)
Selection: among the eight arms, the highest r whose bootstrap probability of a 50% drawdown within 5 years is below 5%;
if both universes qualify at that r, the one with the lower probability (ties: B, the broader). If no arm qualifies,
r = 0.25% in the universe with the lower probability. Call the chosen arm S* with realised vol v_S; v_CE is CE-P's
realised vol.
* CE-VS (CE-M1 scaled to SIMPLE's risk, executed): CE-P with target vol 10% x v_S / v_CE (eligibility still at the
  registered 10% and USD 1M, so the set is unchanged).
* COMBO: one USD 1M portfolio, equal risk budgets: SIMPLE sleeve at r* / sqrt(2) per trade (open risk ceiling 20 x that)
  plus CE sleeve at 10% x (v_S / v_CE) / sqrt(2). Both sleeves keep virtual positions; orders are netted per contract
  (internal crosses at the last price, no cost), margin is shared, and the 50% margin ceiling applies to SIMPLE entries
  against the whole book's margin. Universe as S*.

## Reported (complete systems)
Net CAGR, vol (daily, x sqrt 252), Sharpe (no risk free, QC pays nothing on cash), Calmar (CAGR / |max DD|), max DD and
its duration (peak to recovery, sessions), longest underwater spell, worst rolling 1, 3 and 5 year returns (cumulative,
252/756/1260 sessions), monthly skewness, share of total trade P&L from the top 5% of trades (ceil(5% of N) best
trades), win rate, payoff ratio (mean win / mean loss), trades per year, costs per year (fees + 1 tick per contract, %
of equity), margin / equity mean and max, by period (2010-07 to 2016-12, 2017 to 2022, 2023 to 2026-10: CAGR, vol,
Sharpe, max DD), skipped entries by cause. Trade P&L is fill based (cash flows of every fill including rolls, net of
fees); trades open at the end are marked at the last price.
Stress: circular block bootstrap of monthly returns 2010-07 to 2026-10, blocks of 12 months, 10,000 paths of 60
months, numpy seed 20261201: probability that the path's drawdown (monthly marks) reaches 50%, and probability that the
path ends below its start.
Comparison: CE-M1-R0 as published (+5.63% CAGR, Sharpe 0.59, max DD -25.2%), CE-P, CE-VS, COMBO.

## Questions answered in results.md
Does this simple system compound materially better than CE-M1-R0, at what risk, and does breadth (B versus A) help?
"Materially better" means both: S* has net CAGR at least 3 points above CE-M1-R0's 5.63% (so at least 8.63%) with its
bootstrap probability of a 50% drawdown below 5%; and S* has a higher CAGR and Sharpe than CE-VS (CE-M1 at the same
realised vol). Breadth helps if B beats A on Sharpe at a majority of the four risk levels and on the bootstrap
probability of a 50% drawdown at the selected level. No parameter changes after results; if it fails, it is reported as
failed and the line stops.
