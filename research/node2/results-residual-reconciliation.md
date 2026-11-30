# A2-D residual reconciliation at contract level (mandate 2026-11-30e section 5, 2026-11-30)

Added reconciliation; the frozen A2-D run and results-A2D-ledger.md are not changed. Research node (R2-8, project
40208954, notebook node2.ipynb), QC data only, no Object Store. Code: research/node2/rr_orders.py (reads all orders of
BD2, project 40112505 backtest 76eab85bc8554c0d0298fba1cfc7f102, inside the kernel with the QC api object, so no fill
or price record leaves QC) and research/node2/rr_recon.py (run as committed at b9efec5 for the tables below).

## Coverage
All 20 markets, all years 2010 to 2026, every filled order: 42,439 orders (8 final-day orders unfilled), grouped into
41,897 fills by contract, fill bar, side and roll flag, 1,676 contracts, each with its own QC daily trade and quote bars
(100% of fills had a usable bar). No sampling was needed.
Checks: fill-based P&L rebuilt from cash flows plus held contracts at their own last close minus fees = 5,632,210
(ledger 5,632,455; difference is the fee schedule, below). The exact identity (contract marks + fill terms minus fees)
closes to 0. Continuous marks rebuilt = 15,590,957, identical to a2d_ledger.py. Fill price minus the order-side quote
open: median 0.0039 (one tick on rates), so every fill is the next regular-session quote open plus 1 tick, as SB-007 found.
Fees: the kernel API does not expose fee amounts, so fees use the QC schedule seen on every order (2.47 per contract,
2.15 for ES NQ RTY): 714,691 against QC's 714,397 (a few orders were charged no fee; 294 USD, immaterial).

## Definitions (fixed before running)
Gap = fill-based P&L minus continuous marks (root net position times the Panama series change, switching at the fill bar
close, as in results-A2D-ledger.md). Exact split:
* (a+b1) contract marks minus continuous marks: the held contract marked close to close against the Panama series.
  (a) is the part on days when the held contract is the one the series maps to, (b1) the part on days when it is not
  (roll timing, calendar spread). The first run's split used the history expiry column and was invalid; the split is
  from the 2026-12-01 rerun (section at the end): a = 0, b1 = all of it.
* (b2) roll legs: every execution term of the "roll in/out" fills (fill-bar leg, spread, slippage, outliers).
* For all other fills, on the traded contract's own fill bar (O, H, L trade bar, Qs quote open on the order's side):
  (e1) fill-bar timing leg dq (C - O); (c) spread at the fill dq (O - Qs); (d) modelled slippage dq (Qs - fill);
  (f) quote-quality outliers: (c) of fills whose order-side quote open lies more than 1% outside the same bar's traded
  high-low range (rule stated in advance); (g) fills without a usable bar.
* Memo, not part of the gap: (e2) decision-to-fill move dq (O - previous close), the 14.5 hour wait from the 19:00
  decision to the next open; quoted half-spread at the open |dq| (ask open - bid open) / 2.

## Decomposition (USD thousands)
| | gap | a+b1 contract vs continuous | b2 roll legs | c spread | d slippage | e1 fill-bar leg | f outliers | g no bar | fees | remainder | memo e2 | memo half-spread | fills | outlier fills |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2010-26 | -9,959 | -3,246 | -1,708 | -1,436 | -2,508 | -379 | +71 | -38 | -715 | 0 | +620 | -3,418 | 41,897 | 2,846 |
| 2010-22 | -9,316 | -3,837 | -1,278 | -1,085 | -1,863 | -576 | -130 | -13 | -534 | 0 | +1,279 | -2,842 | 31,837 | 2,272 |
| 2023-26 | -643 | +591 | -430 | -351 | -645 | +197 | +201 | -25 | -181 | 0 | -660 | -576 | 10,060 | 574 |
Roll legs (b2) split: fill-bar leg -113, spread -977 (of which outlier fills -319), slippage -619.
Grouped by cause: modelled slippage 3,127 (2,508 + 619; equals SB-007b's exact 1 tick figure, 3,127k); spread at the
fill excluding outliers 2,094 (1,436 + 658); contract versus continuous marks 3,246; fees 715; fill-bar timing 492;
quote-quality outliers by the rule 248 net (non-roll +71, roll -319); fills without bars 38.

## By market (USD thousands, 2010-26; columns as above)
| market | gap | a+b1 | b2 | c | d | e1 | f | g | fees | e2 | half-spread | outlier fills |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NKD | -886 | +39 | -233 | -140 | -131 | +4 | -410 | 0 | -16 | +104 | -674 | 338 |
| RTY | -13 | -3 | -8 | +7 | -12 | -102 | +111 | 0 | -6 | +94 | -20 | 59 |
| 6E | -681 | -695 | -37 | -76 | -52 | +106 | +97 | 0 | -24 | +67 | -97 | 22 |
| 6J | -895 | -642 | -64 | -103 | -55 | -93 | +89 | 0 | -27 | +173 | -152 | 28 |
| 6B | -1,056 | -645 | -54 | -196 | -79 | -67 | +20 | 0 | -37 | -43 | -165 | 26 |
| 6A | -1,274 | -960 | -53 | -76 | -58 | +48 | -141 | 0 | -34 | -111 | -165 | 62 |
| ES | -159 | -7 | -35 | -31 | -71 | +23 | -22 | 0 | -15 | -65 | -45 | 60 |
| NQ | -282 | -6 | -35 | -26 | -27 | -129 | -44 | 0 | -15 | -92 | -46 | 66 |
| ZT | -433 | +116 | -116 | -54 | -283 | +15 | 0 | 0 | -110 | +112 | -235 | 0 |
| ZF | -12 | +56 | -63 | +157 | -189 | +89 | 0 | +11 | -72 | +138 | -108 | 0 |
| ZN | -224 | -13 | -72 | +88 | -215 | +54 | -25 | 0 | -41 | +74 | -116 | 2 |
| ZB | -461 | +43 | -65 | -116 | -211 | -114 | +8 | +13 | -20 | -103 | -121 | 29 |
| GC | -485 | -182 | -84 | -114 | -55 | -14 | +45 | -63 | -17 | +112 | -226 | 131 |
| SI | -573 | -348 | -80 | +43 | -101 | -209 | +134 | 0 | -12 | +277 | -145 | 277 |
| HG | +70 | +234 | -36 | -28 | -80 | -55 | +58 | -3 | -19 | +3 | -136 | 362 |
| CL | -1,207 | -448 | -35 | -296 | -108 | -391 | +114 | -4 | -38 | -379 | -148 | 339 |
| NG | -481 | +201 | -174 | -186 | -162 | -265 | +140 | +24 | -58 | +211 | -246 | 598 |
| ZW | -340 | +150 | -144 | -151 | -186 | +291 | -236 | -20 | -45 | -203 | -203 | 229 |
| ZC | -104 | +27 | -170 | -35 | -301 | +342 | +103 | +4 | -75 | +192 | -216 | 125 |
| ZS | -463 | -165 | -151 | -100 | -131 | +86 | +30 | 0 | -33 | +60 | -155 | 93 |
Contract versus continuous marks by period: 2010-22 6A -916, 6E -702, 6B -654, 6J -624, CL -406, ZC -259, SI -227,
GC -223, ZS -212, NG +212, HG +111 (FX alone -2.90M of the -3.84M); 2023-26 ZC +286, ZT +158, HG +123, SI -121 and FX
about -44k in total.

## By year (USD thousands: gap, a+b1, b2, c, d, e1, f)
2010 -699, -308, -66, +101, -69, -372, +34 | 2011 -1,226, -417, -79, -28, -110, -525, -19 | 2012 -951, -401, -94, -196,
-116, -110, -3 | 2013 -1,048, -512, -128, -41, -143, -227, +44 | 2014 -657, +25, -70, -325, -155, -154, +66 | 2015 -1,305,
-467, -79, -182, -148, -221, -166 | 2016 -829, -533, -103, -288, -151, +356, -67 | 2017 -442, -151, -96, -50, -165, -107,
+174 | 2018 +54, -82, -81, +176, -187, +381, -102 | 2019 -519, -244, -81, -285, -159, +252, +44 | 2020 -776, -422, -91,
-306, -157, -158, +406 | 2021 -369, -315, -122, +44, -174, +499, -240 | 2022 -548, -10, -188, +295, -128, -190, -299 |
2023 +613, +177, -128, -40, -145, +449, +388 | 2024 -653, +117, -180, -274, -185, +221, -297 | 2025 -218, +161, -47, +58,
-163, -315, +109 | 2026 -384, +136, -75, -95, -152, -158, 0.

## Quote-quality outliers (rule: order-side quote open more than 1% outside the bar's traded range)
2,846 of 41,897 fills (6.8%) are flagged, but their spread term nets to only -248k: 2010-22 -401k (2,272 fills),
2023-26 +153k (574). Largest by market: NKD -537k (338 fills; 2010-22 non-roll -333k, matching DD-007's -341k), ZW
-284k (one fill on 2021-11-26 is -241.5k), 6A -194k; CL, NG, SI, RTY, GC, HG and ZC outliers net positive. Most flagged
fills are the trade-bar versus quote-bar coverage mismatch SB-007 s5 described (a quote open outside a day-session trade
range), which has no consistent sign. Largest single effects: ZW 2021-11-26 -241.5k, NKD 2021-03-08 -97.2k, ZW
2021-11-26 roll legs +79.9k and -79.9k, 6J 2020-03-09 +73.2k, NKD 2024-08-07 -71.4k, 6E 2022-03-09 +67.3k, SI
2010-11-26 +65.8k, CL 2022-03-17 -65.1k, ZC 2021-04-26 roll -64.8k.

## Reading
1. The 9.96M gap (the 9.80M "residual" plus the earlier fee and fill-bar items) is now fully attributed with a zero
   arithmetic remainder. In order of size: modelled 1 tick slippage 3.13M (31%), held contract versus continuous series
   marks 3.25M (33%), spread at the fill 2.09M (21%), fees 0.72M (7%), fill-bar timing 0.49M (5%), quote outliers by the
   stated rule 0.25M (2.5%), fills without bars 0.04M.
2. Quote quality explains little of it. The rule flags many fills but they net to -0.25M; DD-007 (NKD) is confirmed at
   about -0.3M to -0.5M and is the only market where outliers are a large share of the gap. The earlier reading
   "largely quote data quality" (SB-007b) is not supported for the residual as a whole.
3. The pre-2023 versus 2023-26 difference (-9.3M against -0.6M) has three sources: the contract versus continuous term
   (-3.84M against +0.59M, mostly FX 2010-22), the decision-to-fill and fill-bar timing (fill-bar leg -0.58M against
   +0.20M), and wider quoted spreads before 2023 (memo half-spread about 89 USD per fill group against 57). Slippage and
   spread per fill are of similar order in both periods.
4. Execution timing: the 19:00 decision to next-open wait (memo e2) was worth +0.62M over the run (+1.28M 2010-22,
   -0.66M 2023-26), i.e. noise of either sign, not a systematic cost; it is not part of the gap because the continuous
   marks also switch after the fill. The earlier a2d_gap.py figure for the fill-bar leg (+0.55M, measured on the
   continuous series' own bars) is superseded by the contract-level -0.49M (non-roll -0.38M, roll legs -0.11M).
5. Consequence for the A2-D ledger: the mark-based capture figures overstate what fills could earn by about 0.74M a
   year in 2010-22 (9.3M over 12.6 years), of which about 40% is held-contract versus continuous-series marking (all on
   days the series mapped to a different contract), roughly a quarter explicit cost (non-roll slippage 1.86M and fees 0.53M) and the rest spread, roll legs and fill-bar timing.
   Mark-based and fill-based statements nearly agree in 2023-26 (gap -0.64M over 3.8 years).

## Mapping versus roll-calendar split (rerun 2026-12-01, rr_recon.py at 5b3ba3e, output o_rr3)
Rule (data based, fixed): a held contract is on the map on day t when its own close equals the RAW continuous close on t
and on t-1 (relative difference below 1e-7). Every other component of the run is unchanged (identical totals).
* (a) mapping on on-map days: 0 in every market and year (to the dollar). When the strategy holds the contract the
  continuous series maps to, the Panama back-adjusted changes are exactly the contract's own changes; back-adjustment
  itself creates no P&L difference.
* (b1) all 3,246k (2010-22 -3,836k, 2023-26 +591k) sits on days when A2-D held a different contract from the series.
  Off-map held days / held days: 6E 3,032/4,162, 6J 2,992/4,110, 6B 2,995/4,133, 6A 3,030/4,150 (about 73%), GC
  4,023/4,023, SI 3,867/3,869, HG 4,095/4,097 (all), ZS 1,796/4,068, ZT 1,652/4,218, ZF 1,628/4,170, ZN 1,145/4,099,
  ZB 1,148/4,127, ZW 1,091/4,069, ZC 1,094/4,065, CL 763/4,115, NG 747/4,147, ES 260/4,135, NQ 256/4,134, NKD
  252/4,137, RTY 129/2,094. The LAST_TRADING_DAY series maps to the nearest listed contract, including thin serial
  months (FX, metals) and expiring contracts after the strategy has rolled (rates and grains roll before first notice).
* What b1 is: the difference between the contract held and the series' contract over the same days, i.e. term-structure
  (calendar spread) movement, not execution. The contract-economics study (results-contract-economics.md) shows that no
  real-contract rule recovers it: holding the nearest contract to expiry, the higher open-interest contract or rolling
  30 days before expiry all earn about the same as A2-D's actual contracts on FX (6A 2010-22: series +972k, rules +28k
  to +106k, A2-D's held contracts about +56k). The continuous series overstates what directional exposure in FX contracts
  actually earned (partly also GC and SI; HG the other way); this is a property of the theoretical series, not a cost.
Final attribution of the 9.96M gap: instrument difference (held contract versus continuous series) 3.25M, all of it
roll-calendar (b1), mapping (a) 0; genuine execution cost 6.33M (slippage 3.13M, spread 2.09M, fees 0.72M, roll-leg
fill-bar timing 0.11M, quote outliers 0.25M net, no-bar fills 0.04M) plus the non-roll fill-bar timing leg 0.38M.
