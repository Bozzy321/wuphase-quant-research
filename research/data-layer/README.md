# Research data layer (DI-001, 2026-12-01)

## What to use
**Signals: build them from the contract the strategy would hold, never from a QC continuous series.** On the research node:

```python
exec(open("wp_data.py").read())      # needs qb = QuantBook()
D = load("6E")                       # dict(df, tick, mult, spec_mult, sym)
D["df"].close                        # additive back-adjusted chain, every change measured inside one contract
D["df"].lr                           # log return inside one contract (close_r is the ratio chain)
D["df"].bad                          # defect mask: stale held contract or a documented QC limit window
EDAT[tk] = MDAT[tk] = mdat_view(D)   # drop-in for ENTRY-001, HORIZON-001, MOVES-001 loaders
```

Roll rule (identical to the native harnesses' DATAFIX path, main_c3.py `_target`/`_roll_date`): hold the nearest contract
whose month is in CYCLE (FX, equity index, rates quarterly; GC even months; SI HG ZW ZC 3/5/7/9/12; ZS 1/3/5/7/11; CL NG
MCL every month) until 5 business days before its last trade (financials, energy) or before first notice (ags, metals,
rates). Serial and off-cycle months are never held. Tests: `python3 test_wp_data.py` (synthetic panels: no roll spread
leaks into returns, serial months never held, gap flag, ratio chain, limit mask).

**Native LEAN:** keep `DATAFIX = True` (already on in A2-D, the evaluation harness, shadow v2.1/v3.1/v3.1-CE, CE-002,
CE-003, RA-001, FRONTIER-001, SF1 and the XS harnesses). It is the same construction, so their signals are clean whatever
mapping mode the subscription uses. If a new algorithm must use a QC continuous series for signals, no single setting is
clean in every market; per class (audit-results.md):

| class | acceptable QC continuous setting | avoid |
|---|---|---|
| equity index, micros MES MNQ M2K | any mapping, BACKWARDS_RATIO or BACKWARDS_PANAMA_CANAL | FORWARD_PANAMA_CANAL |
| rates | OPEN_INTEREST or OPEN_INTEREST_ANNUAL | LAST_TRADING_DAY (holds into delivery month; 12-month sign differs 1 to 7% of days) |
| FX 6E 6J 6B (and M6E/M6B/M6A) | OPEN_INTEREST_ANNUAL | LAST_TRADING_DAY, FIRST_DAY_MONTH, OPEN_INTEREST (map to dataless serial months) |
| FX 6A 6C 6M | none fully clean (OIA leaves 1 to 3 jumps and 39 to 174 stale days); use contract chain | as above |
| metals GC SI HG, MGC SIL | none fully clean: OI and OIA leave 300 to 713 stale-map days in GC SI HG; use contract chain | LAST_TRADING_DAY, FIRST_DAY_MONTH (thin serials, volume share about 0; SIL 14 to 22 jumps) |
| energy CL NG MCL | LAST_TRADING_DAY or OPEN_INTEREST | OPEN_INTEREST_ANNUAL (maps to a deferred contract, volume share 0.16 to 0.31) |
| grains | OPEN_INTEREST | LAST_TRADING_DAY (12-month sign differs 7 to 11% of days) |

## Limits QC data cannot fix (documented, masked where a window exists)
* FX serial months: QC has no bars for most serial contracts before 2017 (6M and 6C later), yet its map files point to them.
* NKD: no Japanese session; bars are the CME regular session only. Quote opens are often far outside the traded range
  (763 days, DD-007): cap fills to the bar's range.
* GE (Eurodollar) stale from 2023-06-16 while still returning rows (mask `limit`). No QC data for ZQ, SR3, SR1, ICE Brent,
  DX, FGBL, FGBM.
* MJY first bars to 2011-01 broken (masked); MJY has 29 stale days and 198 wide-quote days: thin.
* Daily bars are regular-hours only (ENTRY-001 note): the next open skips the overnight session.
* FORWARD_PANAMA_CANAL shows unexplained 3 sd mismatches against contract changes in rates, grains and energy; not used.
