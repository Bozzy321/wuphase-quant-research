# SB-004 QuantConnect data availability (research node, 2026-11-30)

Data check only (cell6.py): first and last daily bar, bar count, multiplier, tick, for candidate small contracts and
for the earliest futures history. Continuous contract, LAST_TRADING_DAY mapping. No returns computed.

## Earliest history: MATERIAL CORRECTION (DD-006)
| Market | First daily bar | Bars to 2026-11-27 |
|---|---|---|
| ES | 1998-01-02 | 7,386 |
| CL, GC, ZN, 6E, ZC, NKD | 2007-01-03 | 5,007-5,128 |
Every CTA run so far started on 2009-06-01 because the code comment said that was where QC futures data began. That was
wrong: QC daily futures start in January 2007 for the markets checked (ES in 1998). The period 2007-01 to 2009-05,
including the 2008 financial crisis, has never been used by CTA-BASE-001, CTA-BASE-002, L1-L3 or the A2D-v1 evaluation.
After warm-up for 260-session signals, roughly 2008-01 to 2009-05 is tradable: a short but genuinely untouched historical
window. It is reserved now (holdouts/CLASSIFICATION.md section 5) for new candidates, before anyone looks at strategy
results in it. Coverage for all 20 discovery and 10 reserved markets is to be confirmed market by market.

## Small contracts on QC (exchange listing is not the same as QC data)
| Contract | QC data from | Multiplier / tick | Note |
|---|---|---|---|
| MES, MNQ, M2K, MYM (micro equity index) | 2019-05-06 | 5 / 0.25, 2 / 0.25, 5 / 0.1, 0.5 / 1 | |
| MGC micro gold | 2010-10-04 | 10 / 0.1 | |
| SIL micro silver | 2013-06-17 | 1,000 / 0.005 | |
| MCL micro crude | 2021-07-12 | 100 / 0.01 | |
| M6E, M6A, M6B | 2009-03 | 12,500 / 0.0001, 10,000 / 0.0001, 6,250 / 0.0001 | |
| MJY micro JPY/USD | 2010-12-20 | 1.25m / 1e-6 | exists on QC (my earlier "no micro yen" was wrong) |
| MSF micro CHF, MCD micro CAD | 2010-12-20 | 12,500 / 0.0001, 10,000 / 0.0001 | small versions of reserved markets 6S, 6C |
| MIR micro INR | 2013-01-28 | | |
| 10Y, 2YY, 5YY, 30Y micro Treasury yield futures | 2021-08-16 | 1,000 / 0.001 | yield-quoted, not price-equivalent to ZT-ZB; history short |
| MTN micro Ultra 10-Year, MWN micro Ultra Bond | 2026-09-16 | 100 / 0.015625, 100 / 0.03125 | listed, only 53 bars on QC |
| NIY Nikkei yen-denominated | 2012-01-03 | 500 / 5 | yen P&L; not a micro |
| MNK micro Nikkei (CME) | no QC data | | Osaka micro Nikkei is not a QC market |
| MHG micro copper, QG e-mini gas, QM e-mini crude, mini grains XC/XW/XK, YC/YW/YK | no QC data | | |
| MBT, MET micro crypto | 2021 | | outside the CTA universe |

Correction to SB-001 A3b: smaller contracts do exist for yen (MJY), Nikkei (CME and Osaka micros) and Treasuries
(micro yield futures, micro Ultra 10-Year and Ultra Bond). For QC research: MJY is usable from 2010; the micro yield
futures from 2021 with a different quoting basis; the micro Ultra contracts have almost no history; micro Nikkei has no
QC data. Capital-efficiency work (SB-005) must use these availability dates, not exchange listings.
