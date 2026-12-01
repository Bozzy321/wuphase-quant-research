# DI-001 audit results (2026-12-01)

Code di_audit.py at 9379af6 (rules in its header, fixed before running), wp_data.py; research node project 40208954,
notebook di001.ipynb, kernel Foundation-Py-Default. Raw tables in QC files o_diaud0.py and o_diaud1.py; transcription in
outputs/audit-compact.txt. 34 markets (20 discovery, 10 CE micros, 6C 6S 6M 6N), 4 mapping modes x 4 normalisations,
2008-01 to 2026-10, counts from 2010. Narrowed on 2026-12-01e to defects that can change a backtest result.

## 1. The DD-008 mechanism, found
QC's map files for LAST_TRADING_DAY and FIRST_DAY_MONTH send FX to the nearest listed month, which is a serial month two
thirds of the time (Jan, Feb, Apr, May, Jul, Aug, Oct, Nov). QC has no bars for those serial contracts before about 2017
(6E G12 and F12: 0 rows), so the continuous series is filled forward with a stale price for weeks (6E LTD: 1,231 stale
days since 2010, e.g. 1.3163 repeated from 2012-02-01 to 02-10) and then jumps when the map reaches the quarterly
contract. The jumps are identical under RAW, BACKWARDS_RATIO and both Panama methods, so no adjustment setting repairs
them. OPEN_INTEREST maps to the serial for one day each month and still has 631 stale days and 9 to 14 jumps.
3 sd jumps 2010-17 (BACKWARDS_PANAMA_CANAL; LTD / OI / FDM / OIA): 6E 19/12/19/1, 6J 16/9/18/0, 6B 19/9/17/3, 6A 20/11/20/2,
6C 18/14/17/1, 6M 36/17/37/3 (6M through 2026, not 2018). 6S, 6N and the FX micros are clean in every mode.
12-month sign of the LTD series differs from the clean series on 3 to 6% of days (6M 9%), the blend sign on 12 to 21%.

## 2. Contract-level FX series (p2_fx.py construction, now wp_data.build): validated
Rolls exactly 4 a year, no gap days, held contract median volume share 0.99 to 1.00. Every day with |r| >= 6 since 2009-06
is confirmed by the next quarterly contract moving the same way by a similar amount on its own bars (6E 2014-09-04 -6/-6;
6B 2016-06-24 -12/-12; 6S 2015-01-15 +42/+42; full list in outputs/audit-compact.txt). The three unconfirmed FX days
(6N 2020-03-12, M6A 2020-03-12, M6B 2016-06-24) have a stale or missing next contract, and all three dates are the COVID
liquidation and the Brexit vote, confirmed by the parent contracts the same day.

## 3. Other asset classes (only what can change a backtest)
* Equity index, rates: no jumps in any mode. Rates under LAST_TRADING_DAY hold the contract into its delivery month:
  12-month sign differs from the executable series on 6.6% of days in ZT (blend 12.7%), 1 to 3% in ZF ZN ZB.
* Metals: LTD and FDM map GC SI HG to thin serial months half the time (volume share about 0); no price jumps in the parents,
  but signal disagreement 3 to 6% (12-month) and 8 to 12% (blend). SIL: 22 jumps under LTD, 8 under OI. OI and OIA leave
  300 to 713 stale-map days in GC SI HG.
* Grains: LTD signal disagreement 7 to 11% (12-month), from holding into delivery. ZS LTD maps off-cycle 17% of days.
* Energy: OPEN_INTEREST_ANNUAL maps CL and NG to a deferred contract (volume share 0.16, 0.31); other modes fine.
* Multipliers and ticks: all 34 match the exchange specifications (QC grains in USD per bushel, multiplier 5,000).
* Quotes: quote open outside the traded range by more than 1% on 763 NKD days, 700 to 1,150 days in CL NG SI HG,
  300 to 500 in GC and grains (DD-007 class; affects LEAN daily fills, not signals). Wide open spreads: NKD 244, MJY 198,
  6N 193, SIL 122.
* MJY: broken first bars to 2011-01 (+inf, +39 sd), 29 stale days.
* FORWARD_PANAMA_CANAL: 3 to 29 unexplained 3 sd mismatches in rates, grains and energy; nobody uses it.

## 4. Who consumed what (consumption map)
| study or strategy | signal series | P&L series | DD-008/009 exposure |
|---|---|---|---|
| A2-D, frozen evaluation, shadow v2.1/v3.1/v3.1-CE, CE-002, CE-003, RA-001, FRONTIER-001, SF1, XS-001/002/003 | DATAFIX contract chain (OI subscription only for the chain) | fills on held quarterly contracts | none for signals; frozen B (pre-DATAFIX, OI continuous) has DD-002 |
| SB-001 to SB-009, AS-001 stage 1, node2 studies (A2-D ledger, H-PAYOFF, monthly vs multispeed, idle) | wp_load / cell7: LTD + BACKWARDS_PANAMA_CANAL | same continuous series (risk units) | FX 2010-17 jumps and stale weeks; metals and grains thin-serial signals |
| ENTRY-001, HORIZON-001 (EDAT via eload) | LTD + Panama | same | as above |
| MOVES-001 | LTD + Panama; fx3 sensitivity drops FX before 2017-03 | same | 6M/6C not in its universe; fx3 is clean for 6E 6J 6B 6A |
| PROPX-002 | FX followers from p2_fx contract chain; GE continuous LTD | same | clean (GE limit known) |
| contract economics, residual reconciliation | individual contracts plus LTD Panama as the "continuous" reference | fills | the FX "instrument difference" (-2,896k of A2-D's -3,836k in 2010-22) is measured against the LTD series and so contains its stale-then-jump artefact; it should not be read as an execution cost until recomputed on the clean series |
