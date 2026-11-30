# XS-002 / XS-003 addendum: universe from the probe and fixed YLAG (2026-12-01, before any XS-002 or XS-003 arm runs)

Probe backtest a7d27f0e8e94d2471e23f8e9c36b636e (QC project 40239144, ARM PROBE, no positions; only eligibility months
and yield alignment were logged and read; no return statistic was computed). 94 candidates loaded, no runtime errors.

## Eligible universe under the registered rule (months eligible out of 197 monthly reviews, first to last month)
| class | markets ever eligible | mean eligible per month | markets |
|---|---|---|---|
| equity | 3 | 1.77 | ES (197, 2010-06 to 2026-10), NQ (138, 2010-06 to 2026-10), RTY (14, 2025-02 to 2026-10) |
| rates | 4 | 1.66 | ZT (53, 2013-06 to 2022-04), ZF (58, 2019-03 to 2024-07), ZN (19, 2015-03 to 2026-10), GE (197, 2010-06 to 2026-10) |
| fx | 1 | 0.94 | 6E (186, 2010-06 to 2026-10) |
| crypto | 1 | 0.37 | BTC (72, 2020-11 to 2026-10) |
| vol | 1 | 0.90 | VX (177, 2012-02 to 2026-10) |
| comm | 18 | 17.50 | GC, SI, HG, CL, NG, ZW, ZC, ZS, HE, LE (all 197); RB 195, HO 196, KE 196, ZM 195, ZL 195, GF 192, SB 165 (from 2013-02), BZ 143 (from 2014-12) |
Total 28 markets ever eligible (mean about 23 a month). Never eligible (66): NKD ZB 6J 6B 6A ACD AJY ANE 6L 6C CJY 6S
EAD ECD ESK 6M 6N 6R CNH 6Z ETH F1U TN UB YM RX EI BIO RS1 EMD SDA TPY IBV CU DCB EH AZ1 APS B7H A1R A7E A9N A8K AC0 B0
A7Q AD0 A3G R5O MEF M1B S5O MAF A0D A0F FRC HCL LBR BCF BWF ZO EDP AUP PA PL HRC.

Consequence, stated before any arm runs: the binding condition for quarterly financial futures is the next-contract
volume (median of at least 100 over 252 sessions); deferred quarterlies trade mainly in roll weeks, so most currencies,
ZB, NKD, YM and EMD never qualify. Breadth therefore grows almost only in commodities (8 to 18). FX has one market and
is excluded from cross-sectional carry (classes need at least 2 markets); crypto and vol enter only the time-series
arm. Equity cross-sectional carry is ES versus NQ (plus RTY from 2025). The rule is not changed: it was registered
before the probe, and changing it now would be a choice made after seeing the universe.

## Yield alignment for XS-003 (data alignment only)
Correlation of daily dollar changes per contract with daily par-yield changes over the probe's last 579 common days:
lag 0: ZT -0.926, ZN -0.946; lag -1: 0.018, -0.057; lag +1: 0.056, 0.017. YLAG = 0 is fixed for X3-RVD (the cfg already
has YLAG = 0, so xcfgs2.json is unchanged).
