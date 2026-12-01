# PROPX-002 registration: confirmation of PROPX on markets the discovery study never touched (2026-12-01)

Written and committed before any PROPX-002 outcome is computed. Confirms or rejects H-PROPX-001 (MOVES-001 candidate).
Research node, project 40208954, own notebook propx002.ipynb. QC data only, simulation only, no Object Store, no
optimiser, no backtest. Code: p2_core.py (pair states on top of MOVES-001 m_core.py, unchanged), p2_fx.py, p2_real.py,
p2_boot.py (MOVES-001 mboot, unchanged), p2_null.py. Only result tables leave QC.

## Step 1 data probe (no outcomes; p2_diag.py, p2_diag2.py, outputs in outputs/)
* QC returns no data for fed funds (ZQ), three-month and one-month SOFR (SR3, SR1), ICE Brent (B), the dollar index (DX)
  or Bund and Bobl (FGBL, FGBM), with the default and with explicit exchanges. These cannot be tested on QC data.
* Eurodollar (GE) has data 2008 to 2023-06-16 (last price change); 57% of 2023 days unchanged, 100% from 2024 (stale
  after the CME conversion of Eurodollar into SOFR futures on 2023-04-14). Used from 2008 to 2023-03-31.
* Brent (BZ), RBOB gasoline (RB), heating oil (HO): clean continuous series from 2008 (single genuine 9 sd days, March
  2020 and March 2022).
* FX continuous series: the DD-008 defect is present in 6C (10 shifts of 8 to 20 sd on mid-quarter serial expiries
  through 2017-02) and in 6M (through 2018-11-19, i.e. later than DD-008's 2017-03 cut). Dropping FX before 2017-03 would
  not clean 6M. The DD-008 alternative is used instead: contract-level series built from individual QC contracts
  (p2_fx.py: nearest quarterly contract, roll 5 business days before its expiry, every daily change measured inside one
  contract, additive back-adjusted chain). On those series every day of 6 sd or more is a known event (6S 2011-09-06 and
  2015-01-15 SNB, 6M 2016-11-09 and 2024-06-03 elections, March 2020, April 2025); 75 quarterly rolls each, from 2008.

## Pairs (fixed by economic logic, before outcomes)
The PROPX mechanism is a leader repricing that its economically linked follower has not yet absorbed. Two links, the
same two as MOVES-001, applied to markets the 20-market study never used as followers:
1. Energy leads US short-term rates, D = -sign(leader z20): oil and gasoline feed headline inflation and inflation
   expectations, which move the expected policy path. Follower: Eurodollar (GE, three-month rate futures, price = 100
   minus rate), the only QC short-rate market (ZQ and SR3 absent). Leaders: CL (the discovery leader, applied to a new
   follower); BZ (Brent, the global crude benchmark); RB (RBOB gasoline, the CPI gasoline component that household
   inflation expectations track most closely). HO is not used: distillates add little beyond CL and BZ and have the
   weakest direct CPI link of the three refined products considered. Pairs CL>GE, BZ>GE, RB>GE.
2. US 10-year yields lead other currencies against the dollar, D = +sign(ZN z20) (lower US yields weaken the dollar;
   currency futures are quoted in USD per unit): followers 6C (CAD), 6S (CHF), 6M (MXN), 6N (NZD). Pairs ZN>6C, ZN>6S,
   ZN>6M, ZN>6N.
Excluded on purpose: new leaders on the study's own followers (for example BZ>ZT ZF ZB), because BZ and CL trigger on
the same days and the outcomes would repeat the discovery data; Ultra bond, Ultra 10-year and 2-year variants (too close
to the originals); 6L and 6Z (monthly contracts with heavy defects in the probe, not in the listed candidates).

## Rule (unchanged from MOVES-001 definitions.md S4, committed at 35987f7)
z20 = sum of the last 20 risk-normalised daily returns / sqrt(20), r_t = (C_t - C_{t-1}) / sd_{t-1}, sd = EWMA (alpha 1/61)
of squared close changes. ON for a pair when leader |z20| >= 1.5 (leader z20 on the union calendar, forward filled, as
m_core.cross) and the follower's own |z20| < 1; position in the follower in direction D. Valid days, 12-month sign T12,
volatility tercile V, analysis window 2010-01-01 to 2026-10-30, periods 2010-16 / 2017-22 / 2023-26: m_core.prep,
unchanged. Leaders CL, BZ, RB, ZN and follower GE: QC continuous, BACKWARDS_PANAMA_CANAL depth 0, LAST_TRADING_DAY.
FX followers: contract-level series as above.

## Outcomes and comparisons (unchanged)
F20, F60 = D x (C[t+h] - O[t+1]) / sd_t minus 3 ticks / sd_t (next-open entry, net of costs), vol units. PS reported for
reading only. Control: OFF days of the same pair in the same follower, t+6 .. t+252, same T12 and V, scored in the ON
day's D, pooled with weight 1 per (ON day, control) pair. EV = mean ON outcome minus pooled control outcome. Interval:
calendar-month block bootstrap, 2,000 reps, seed 20261201, all pairs of a month together. Money: USD per ON pair-day at
1 risk unit (USD 1,000 per daily sd) = EV_F20 x 1,000; USD a year if one unit were added on every ON pair-day.
Cells: pooled (all seven pairs stacked, one row per ON pair-day), each family, each pair; all, each period, long, short.
Sample sizes: ON pair-days and distinct triggers (ON dates more than 10 business days apart).

## Surrogates (unchanged specifications, the same code end to end)
N1 random walks with volatility clustering (p2_null.py, local, 20 seeds): MOVES-001 m_null specification on the 9
PROPX-002 markets with their real spans (GE to 2023-03-31), classes energy (CL BZ RB), rates (ZN GE), fx (6C 6S 6M 6N).
N2 calendar-month block bootstrap of real days (p2_boot.py, node, 10 seeds): MOVES-001 mboot verbatim on the PROPX-002
data. A real EV survives a surrogate if it lies above the surrogate mean + 2 sd across seeds.

## Pass rule (binding, on the pooled set, F20)
PROPX is CONFIRMED only if all hold: (1) pooled EV_F20 > 0 with its month-block 95% interval excluding zero; (2) the
pooled EV_F20 point estimate is positive in at least two of the periods with data (a period has data if it holds at
least 30 ON pair-days); (3) pooled EV_F20 exceeds the N1 mean + 2 sd and the N2 mean + 2 sd. Otherwise NOT CONFIRMED.
Families, pairs, F60, long/short and year breakdowns are reported as readings and cannot rescue a failed pooled test.
If the pooled test passes but one family is negative, the verdict says so. If it passes, results.md adds a proposed
native USD 1M test spec (not run).

## Number of tests
One binding test (pooled F20). Family and pair cells (2 + 7, times 4 period cells, times 2 outcomes) are descriptive.
