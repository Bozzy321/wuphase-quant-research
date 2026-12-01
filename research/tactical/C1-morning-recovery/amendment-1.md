# C1 amendment 1 (2026-12-01, after three 3-month smoke tests on 2024-Q1, before any full-period run)

The smoke tests (project 40263354, backtests cf3c33ec, b7716dac, e79631e7; 2024-01 to 2024-03, used only to debug the
harness, their P&L is not a result) showed implementation defects, not rule questions:
1. With LAST_TRADING_DAY mapping the traded contract is the expiring front month up to its last trading day; for GC (and
   CL) that means trading a delivery-month contract whose minute bars are sparse, so market orders filled hours late.
   Change: subscribe and trade with OPEN_INTEREST mapping (the liquid contract, as CE-002 does). The signal series is then
   the Panama series of the open-interest-mapped contract, which differs from the ENTRY-001 series only around roll
   dates; signal counts are reported for comparison with ENTRY-001.
2. The contract filter (0 to 62 days) excluded the mapped quarterly contract for part of each quarter, so orders waited
   days for data. Change: filter 0 to 182 days.
3. Orders that did not fill in the session stayed open and filled later, outside any tracked trade. Change: every exit
   (time, stop, close) cancels all open orders of the traded contract before flattening; an entry is skipped (counted)
   when the contract has no data in the last 10 minutes.
No signal, sizing, exit or arm rule changes.
