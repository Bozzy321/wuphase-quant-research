# Shadow order recording: targeted checks of kinds X, F, C and O (2026-11-30, mandate 2026-11-30e s8)

Purpose: the v2.1/v3.1 order record (SCORING-amendment-2) had been verified for roll (R) and discretionary (D) orders
only. This checks forced flat (X), policy exit (F), notional cap (C) and overshoot (O) orders. The live shadow projects
(40220392, 40220395) and every earlier record are untouched.

## Method
1. Scratch copies: QC project 40226798 (v2.1: main ck 214378201, wplib ck 188404346) and 40226802 (v3.1: main ck
   179019055, wplib ck 188404346), read back with equal checksums.
2. Discovery (scratch only): wplib with a logging addition (src/mk_kinds_scratch.py, ck 189736318) listing every non
   roll mandatory order with date, market and quantity, one full history run per strategy to 2026-11-27 (backtests
   e4425ed6 A2D, e612c310 BASE, c3fed945 WEEKLY, 8f20bce0 M1, 7c1e7871 D1). Counts 2010 to 2026:
   | kind | A2D | BASE | WEEKLY | M1 | D1 |
   |---|---|---|---|---|---|
   | X forced flat unpriced | 0 | 0 | 0 | 0 | 0 |
   | F policy exit | 342 | 0 | 344 | 0 | 0 |
   | C notional cap | 77 | 81 | 64 | 49 | 52 |
   | O overshoot (1.5x) | 0 | 0 | 0 | 1,692 | 0 |
   (C orders are almost all ZT, whose low volatility makes the risk target exceed 2x equity notional.)
3. Verification: the EXACT v2.1/v3.1 files (discovery wplib replaced by the original, checksums re-read) run with the
   runner's own cfg (OUT 8) and END on the first date of each kind, so the date is the record's own decision. Each
   recorded "SH o" entry was compared with the orders LEAN itself shows as submitted at that decision
   (backtests/orders/read, status Submitted), and the kind with the state in the same record and the fills before it.

## Results (all pass)
| strategy, decision | backtest | orders recorded / LEAN submitted | checked entries |
|---|---|---|---|
| A2D 2010-10-19 | 45a43632 | 8 / 8, all identical (contract, quantity) | 6E F M -7 (held +7, target 0, block set); 6B F M -9 (held +9) |
| WEEKLY 2010-10-19 | 288ff473 | 3 / 3 identical | 6E F M -8 (held +8); 6B F M -9 (held +9) |
| A2D 2010-08-25 | ea1b51e3 | 13 / 13 identical | ZT C M -93: held 186, target capped at 93.3, order to round(target) 93 |
| BASE 2010-08-25 | f61a57bd | 13 / 13 identical | ZT C M -93: held 186, capped target 93.3 |
| WEEKLY 2010-08-25 | 51a062fc | 9 / 9 identical | ZT C M -95: held 189, capped target 93.65 |
| M1 2010-07-14 | adcb5c72 | 1 / 1 identical | CL O M +8: held -16, target -8.47 (16 > 1.5 x 8), between monthly decisions |
| M1 2010-11-24 | 33c06c51 | 9 / 9 identical | ZT C M -67 (held 119, capped 52.2; C takes precedence over O as coded); O M on GC -8 (15 to 7), HG -7, SI -5, ZB -8, ZC -21, ZF -29, ZN -16, ZW -12, each with held above 1.5 x round(target) |
| D1 2010-11-24 | 45fca5bf | 10 / 10 identical | ZT C M -65 (held 118, capped 53.2) |
Every non discretionary entry carried the mandatory flag M; every other entry was D and matched a LEAN order.

## Not verifiable on history
X (forced flat because the target contract is unpriced at the roll date) never occurred in any of the five strategies
from 2009-06 to 2026-11 on QC data. Its record line is written by the same sho() call as the roll legs (verified R in
verification/v21-v31-trade-identity-2026-11-30.md) with kind "X"; it cannot be exercised without changing trading code,
which is not done. It stays untested and is flagged if it ever appears in a record.

## Findings for scoring
1. Full exits: on a decision that closes a position (F, or any order to zero), the SH market line shows "q +0 -"
   (the harness removes the held contract when it submits the closing order), not the position before the fill. The
   position before execution is the negative of the SH o quantity (and equals the previous record's q). Partial orders
   (C, O, D) keep the pre-decision q as documented. Scoring ledgers (amendment 2 item 4) should take the position
   before execution from the previous record or from the SH o line, not from the same record's q on exit days.
2. Record size: QC keeps at most 50 custom runtime statistics and silently ignores the rest (seen in CE-003). v2.1/v3.1
   records use 48 (44 SH keys including one "SH portfolio .1" continuation, plus A perf, A run, A run vol-matched,
   Z err). Any day on which two more values exceed 200 characters (continuation keys) would silently drop the last
   SH o lines or SH orders. Nothing is changed in the frozen harnesses; the runner or check_gaps could flag a record
   whose SH o line count is below the market count.
