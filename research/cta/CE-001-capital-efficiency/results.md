# CE-001 Capital efficiency: contract granularity with the contracts QC actually has (research node, 2026-11-30)

Code cell16.py. Point-in-time facts only: latest price, contract multiplier, and dollar volatility per contract (EWMA
alpha 1/61 of daily changes x multiplier, median over 2024-11 to 2026-11). No returns, no performance, no selection.
Micros used where QC has data (SB-004): MES, MNQ, M2K, M6E, MJY, M6B, M6A, MGC, SIL, MCL. No QC data for micro or mini
versions of NKD, HG, NG or the grains; Treasury micro yield futures are a different instrument (yield, not price) and
are excluded here. Exchange listing is not the same as QC data availability.
Margin: QC's futures margin model returned 0 in the research environment (no margin data attached to the QuantBook
securities), so margin is NOT reported here; it will be read from native LEAN backtests (margin used / equity is
already reported in the harness risk tables).

## Dollar risk per contract (median daily, USD) and notional
Standard: NQ 5,909 (notional 535k), NKD 3,892 (295k), GC 5,352 (365k), SI 5,220 (216k), HG 2,558 (138k), RTY 1,635
(137k), CL 1,609 (83k), NG 1,428 (35k), ZB 652, 6E 642, ZS 536, 6J 499, ZW 420, 6B 366, 6A 344, ZN 333, ZC 262, ZF 221,
ZT 189. Micros: MNQ 591, M2K 163, MGC 555, SIL 928, MCL 161, M6E 64, MJY 50, M6B 37, M6A 35 (MES about 380).

## How many of the 20 markets can be held at |F| = 1 (harness sizing, class-equal weights, IDM 2.0)
| Capital | standard only: markets held / median rounding error | with QC micros |
|---|---|---|
| 50k | 0 / 1.00 | 3 / 1.00 |
| 100k | 0 / 1.00 | 5 / 1.00 |
| 250k | 3 / 1.00 | 9 / 1.00 |
| 500k | 9 / 1.00 | 14 / 0.26 |
| 1M | 13 / 0.31 | 18 / 0.15 |
| 2.5M | 15 / 0.10 | 19 / 0.03 |
| 10M | 20 / 0.03 | 20 / 0.01 |
Rounding error = |held - desired| / desired contracts; a market whose desired size is below half a contract is not
held (error 1.0).

## Reading
* The 20-market architecture is implementable only from about 2.5M with standard contracts, or about 1M with QC's
  micros. Below 500k it does not exist in practice: most of the intended diversification rounds to zero.
* The binding markets are the high dollar-risk ones without QC micros: NKD, HG, NG, the grains to a lesser degree, and
  NQ/GC/SI without micros. Rates and FX are fine at any capital above about 250k.
* So a smaller portfolio must be a different design, not a scaled copy: fewer markets, a larger risk share each, and
  where possible the micro version. The market list must come from a rule fixed in advance on granularity and
  liquidity (dollar risk per contract, QC data availability, one or two per economic driver), never from which
  markets performed well.
* Rounding is not cosmetic: CTA-RESIZE-001 found rounding-driven changes lost 7.8M over 2009-2022 even at 10M.

## Next
Pre-register a granularity rule (point-in-time): at capital C, include a market only if its desired size at |F| = 1
is at least 2 contracts of the finest QC-available version; keep at least one market per class where possible; reweight
the rest equally by class. Test the resulting small-capital portfolios natively (100k, 250k, 500k, 1M) against the same
rule's 10M version, with costs, margin and turnover, on inspected data first and then prospectively.
