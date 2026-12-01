# ECON-001 / COT-HP: hedging pressure from the CFTC Commitments of Traders (registered 2026-12-01, before any outcome)

Narrowed under mandate 2026-12-01e (one mechanism, complete strategy, quick node check, then native test only if it
earns it). Chosen because COT is the only free QC dataset that is stamped at publication time, covers all 20 markets
from before 2009, and has a 30-second economic story. Treasury curve and FRED rates are prices in another form; EIA
weekly stocks are stamped at the reference week end (needs a hand-made release lag) and have no natural gas storage
series; BLS and EODHD calendars lack consensus before 2022 (see ../availability.md).

## The strategy in five answers
1. Opportunity: in each futures market, commercial hedgers sometimes carry unusually large net short (or long)
   positions relative to their own recent history.
2. Why it exists: hedgers pay speculators a premium to take the other side of their hedges (Keynes and Hicks normal
   backwardation; de Roon, Nijman and Veld, Journal of Finance 2000; Basu and Miffre, Journal of Banking and Finance
   2013; Wang, Journal of Futures Markets 2003: speculator positions forecast continuation, hedger positions reversal).
   When hedging demand is unusually heavy on one side, the premium for taking the other side should be larger.
3. When we commit: the report is published Friday 15:30 New York for Tuesday positions (QC stamps it at publication,
   including holiday-delayed releases). Signal z = minus the z-score of commercial net position as a share of open
   interest against the previous 156 weekly reports (minimum 104). We trade at the next regular-session open after
   publication (normally Monday).
4. How much risk: equal risk per market; position = clip(z, -2, 2) / 2 risk units, a risk unit sized by the 61-day EWMA
   daily volatility; no forecast scaling beyond the clip.
5. When we exit: the position is reset to the new signal at each weekly report; no stops, no targets.
The crowding-reversal reading (fade speculators at extremes) is the sign-flipped version of the same signal and is
reported, not traded.

## Data and universe
QC CFTCLegacy (commercialnet, openinterest), mapping fixed by contract identity before outcomes (ec_map.py):
ES E_MINI_SP_500, NQ NASDAQ_MINI, RTY RUSSELL_E_MINI, NKD NIKKEI_STOCK_AVERAGE, ZT UST_2_Y_NOTE, ZF UST_5_Y_NOTE,
ZN UST_10_Y_NOTE, ZB UST_BOND, 6E EURO_FX, 6J JAPANESE_YEN, 6B BRITISH_POUND, 6A AUSTRALIAN_DOLLAR, GC GOLD, SI SILVER,
HG COPPER_1, CL CRUDE_OIL_LIGHT_SWEET_WTI, NG the NYMEX physical contract only if a helper for it returns data (the
Henry Hub penultimate financial look-alike is not the traded contract and is not substituted), ZW WHEAT_SRW, ZC CORN,
ZS SOYBEANS. Prices: QC continuous futures (Panama, last trading day) except 6E 6J 6B 6A, which use the contract-level
series of research/tactical/PROPX-002/p2_fx.py (DD-008). Window: entries 2010-01-01 to 2026-10-30.

## Quick node check (ec_cot.py) and the rule for going native
Weekly portfolio in vol units: each market's weekly P&L = w * (open at next entry minus open at entry) / sd, less
1.5 ticks per side per risk unit changed, averaged across available markets. Benchmarks with the identical
construction: TSMOM (w = sign of the 12-month move) and long-only. Measures: annualised net Sharpe overall and in
2010-16, 2017-22, 2023-26; alpha and t of COT on TSMOM (month-block bootstrap, 1,000 draws); pooled panel coefficient of
next-week return on z with the 12-month sign and the 13-week move as controls; long and short legs; asset classes;
extremes (|z| >= 1.5); the move between the Tuesday reference date and publication (did price move before?).
Null: 200 circular shifts of each market's z series (offsets of at least 52 weeks) with prices fixed.
Go native only if all hold: net Sharpe >= 0.3; alpha on TSMOM with t >= 2; Sharpe above the null 95th percentile;
positive net Sharpe in at least two of the three periods. Otherwise the result is recorded as a null and no native test
is run. Nothing is tuned after outcomes (lookback 156, clip 2, weekly reset are fixed here).

## Native test (only if the rule passes)
Own QC project, USD 1M, daily bars, same rule and markets, 10% annual portfolio vol target with the same per-market
risk units, whole contracts, QC fees and 1 tick slippage, standalone; then one shared USD 1M book with CE-M1-R0 at equal
risk. One run each; outside 15:35 to 17:00 Sydney.
