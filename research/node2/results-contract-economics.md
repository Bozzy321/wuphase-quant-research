# Contract economics (mandate 2026-12-01 section 4), 2026-12-01

Measurement, not optimisation. One pre-stated rule set, evaluated once; no roll-date search against profitability.
Research node (project 40208954, node2.ipynb), QC data only. Code: research/node2/ce_econ.py (as committed at 0400738,
output o_ce) and research/node2/rr_recon.py (A2-D o_rr3, M1 o_rrm1). Universe: the 20 discovery markets and the 10 CE
micro contracts. Exploratory, inspected data.

## Method
Point-in-time chains: on each of the 197 month ends 2010-06 to 2026-10 the QC future chain provider listed the contracts
trading that day; the three nearest expiries of every snapshot, plus every contract A2-D or M1 actually rolled between,
form the contract set (68 to 200 contracts per market; micros from their listing: MES/MNQ/M2K 90 month ends, MCL 64).
Each contract has its own QC daily trade close, volume, open interest (requested as its own data type) and closing
bid/ask. Front = nearest-expiry contract with a close that day and a later expiry; next = the second nearest.
(a) Annualised roll yield = ln(front / next) / (years between expiries), month ends; positive = backwardation, which a
long earns as the contract converges and a short pays. (b) Front open-interest and volume share, closing quoted spread in
ticks; and at each actual roll of A2-D and M1 the new contract's OI share the day before and the days left to the old
contract's expiry. (c) Held contract versus continuous series (rr_recon.py). (d) Three contract-choice rules on the same
daily positions: LTD (front to its last trade date, what the theoretical LAST_TRADING_DAY series does), OI (larger open
interest of front and next at the previous close), M30 (front until 30 calendar days before expiry, then next).

## (a) Term structure: annualised roll yield, % a year (median; mean; share of months backwardated)
| market | 2010-22 | 2023-26 | | market | 2010-22 | 2023-26 |
|---|---|---|---|---|---|---|
| ES | +1.27; +0.81; 76% | -3.74; -3.83; 0% | | GC | -1.11; -1.22; 18% | -4.76; -4.81; 0% |
| NQ | +0.32; -0.03; 64% | -4.33; -4.40; 0% | | SI | -1.30; -1.53; 27% | -5.39; -4.57; 13% |
| RTY | -0.54; -0.66; 35% | -3.67; -3.58; 0% | | HG | -0.98; -0.02; 35% | -3.98; -3.85; 13% |
| NKD | +0.26; +0.97; 53% | +1.05; +1.36; 65% | | CL | -3.45; -6.52; 32% | +8.95; +13.66; 85% |
| ZT | +0.43; +0.51; 72% | -1.06; -1.06; 15% | | NG | -15.25; -21.15; 19% | -48.26; -45.43; 22% |
| ZF | +1.25; +1.67; 76% | -0.64; -1.26; 22% | | ZW | -8.18; -10.32; 9% | -13.35; -13.30; 0% |
| ZN | +1.80; +1.78; 87% | -0.42; -0.69; 39% | | ZC | -8.18; -2.61; 20% | -12.19; -5.62; 15% |
| ZB | +3.24; +1.80; 90% | +0.33; +0.34; 57% | | ZS | -2.22; +6.06; 38% | -6.62; +1.17; 24% |
| 6E | -0.87; -1.18; 13% | -1.81; -1.77; 4% | | MCL | +13.64; +14.83; 89% | +9.07; +13.72; 85% |
| 6J | -0.68; -1.22; 7% | -4.46; -4.43; 0% | | MES, MNQ, M2K | +0.58, +0.01, +0.39 | -3.75, -4.30, -3.58 |
| 6B | +0.03; -0.24; 50% | 0.00; -0.07; 48% | | M6E, MJY, M6B, M6A | -1.08, -1.89, -0.27, -0.03 | -1.76, -3.18, -0.16, -0.48 |
| 6A | +1.33; +1.28; 70% | -0.57; -0.46; 35% | | MGC, SIL | -0.97, -1.40 | -5.27, -5.49 |
(MCL has data only from 2021; its 2010-22 column is 2021-22.) In 2023-26 the financial term structures flipped: with US
short rates near 5%, long equity index, gold, silver, yen and short-dated Treasury futures cost 1 to 5% of notional a
year in roll-down, which shorts earned; crude was in steep backwardation (+9%), natural gas and wheat in steep contango
(-48%, -13%). These are carry returns of the same order as a trend strategy's whole annual return per unit of notional;
they are a candidate independent return source (mandate section 2) and a cost or gain hidden inside every directional
position.

## (b) Liquidity
Month-end medians: front OI share / front volume share / closing spread front and next (ticks).
Financial futures: the front holds essentially all liquidity (OI share 0.97 to 1.00, volume 0.99 to 1.00); ES spread 1
tick front, 5 next; rates 1 to 2 ticks. Metals: the nearest listed month is often a thin serial (GC OI share 0.50,
volume 0.07, closing spread 191 ticks front against 13.5 for the next; SI and HG similar). Grains and energy: ZC 0.47,
ZW 0.59, CL 0.63, NG 0.63; ZS front OI share 0.11 (the active contract is usually not the nearest). Micros: the deferred
micro month is very thin (closing spread M2K next 155 ticks, MNQ 86, M6B 120, MGC next 18 but front 36, SIL front 140).
Closing quotes in QC's daily quote bars are wide and often stale for deferred contracts; they overstate spreads at the
time of trading and are used here only for ranking, not costing.
At the actual rolls (median new-contract OI share the day before the roll; median days from roll to the old expiry):
* A2-D: FX 0.11 to 0.13, 6 days; NKD 0.03, 6 days; ES 0.36 and NQ 0.27, 4 days; RTY 0.28, 4 days; rates 0.15 to 0.20,
  25 to 36 days (before first notice); metals 0.58 to 0.71, 33 days; grains 0.73 to 0.79, 19 to 20 days; CL 0.64 and
  NG 0.77, 6 days.
* M1 (micros where held): M6E 0.08, M6A 0.16, M6B 0.25, MES 0.12, M2K 0.12, MGC 0.24, SIL 0.24, MCL 0.22, mostly 4 to 6
  days before expiry (metals 33).
Reading: FX, equity index and NKD rolls happen when most open interest is still in the old contract, i.e. close to
expiry and against the bulk of the market's roll; micro rolls go into contracts holding only a quarter or less of the
micro open interest. Rates, metals and grains roll at a sensible point relative to delivery.

## (c) What the held contract earned versus the theoretical continuous series
A2-D (all years, USD k; from results-residual-reconciliation.md): fills minus continuous marks -9,959 = instrument
difference -3,246 (all roll-calendar, held contract different from the series' contract; mapping on matching days 0)
+ genuine execution cost -6,335 (slippage -3,127, spread -2,094, fees -715, outliers -248 net, roll-leg fill-bar timing
-113, no-bar fills -38) + fill-bar timing on ordinary trades -379. By period, instrument difference -3,836 (2010-22, FX
-2,896 of it) and +591 (2023-26).
M1: see the section "M1 reconciliation" below.

## (d) Instrument choice only, same daily positions (USD k; Panama series for reference)
| run, period | continuous series | LTD gross | OI gross | M30 gross | A2-D actual held contracts | switches LTD / OI / M30 (sum of markets) |
|---|---|---|---|---|---|---|
| A2-D 2010-22 | 18,614 | 14,751 | 14,903 | 15,507 | 14,778 | see per market |
| A2-D 2023-26 | -3,023 | -2,981 | -1,985 | -2,033 | -2,432 | |
| M1 2010-22 | 1,874 | 1,717 | 1,753 | 1,758 | | |
| M1 2023-26 | 238 | 183 | 326 | 313 | | |
(Actual held = continuous plus the instrument difference b1. M1 here is priced in parent contracts, parent-equivalent
positions.) Selected markets, A2-D 2010-22, continuous / LTD / OI / M30: 6E 1,055 / 298 / 335 / 329; 6J 1,806 / 1,109
/ 1,083 / 1,191; 6B 813 / 133 / 181 / 210; 6A 972 / 28 / 106 / 50; GC 230 / 182 / 1 / 30; SI 803 / 598 / 437 / 565; HG
432 / 568 / 469 / 478; ZT 1,631 / 1,581 / 1,584 / 1,682; CL 2,446 / 1,900 / 2,248 / 2,137; NG 1,305 / 1,513 / 1,745 /
1,977; ZC 1,101 / 938 / 700 / 732.
Switch costs: the pre-stated cost model priced each switch at the closing quoted spreads, and those quotes are stale and
very wide for expiring and deferred contracts (for example 6E next-contract closing spread median 60 ticks), giving
implausible totals (A2-D LTD 2010-22 -50.4M, OI -20.3M, M30 -14.9M, against A2-D's actual roll-leg cost of -1.28M over
the same period). The cost side of (d) is therefore NOT usable; only the gross comparison is reported. A usable cost
comparison needs intraday or open quotes at the switch time, which the actual roll fills have (A2-D averaged about 1.1k
per roll over 1,609 rolls).
Reading of (d), gross only:
1. The gap between the continuous series and actual contracts is large; the gap between sensible real-contract choices
   is small. In 2010-22 the three rules land within 0.76M of each other and of A2-D's actual contracts (14.75M to
   15.51M against 14.78M), while the continuous series shows 18.6M. In FX every real contract earned roughly 0.7 to
   0.9M less per market than the series over 2010-22.
2. Against A2-D's actual contracts, M30 grossed +729k (2010-22) and +399k (2023-26), OI +125k and +447k, LTD -27k and
   -549k, i.e. at most about 1.1M over 16.4 years on 10M of capital (about 0.7% of capital a year) before costs. M30
   and OI switch more often because they also use serial months: M30 2,269 switches in total against A2-D's 1,609
   rolls (FX 138 to 143 per market against 64 to 65; metals 190 to 191 against 71 to 96), and OI 309 to 349 in metals.
   At A2-D's actual average roll cost (about 1.06k per roll) M30's 660 extra switches cost about 0.7M, leaving roughly
   +0.4M over 16 years (about 0.25% of capital a year), and the extra switches would be into thinner serial contracts, so the real cost per switch is
   likely higher. The net effect is small, a quarter of a percent of capital a year at best, and its sign depends on costs we
   cannot measure well from daily quotes.
3. Conclusion: contract choice among sensible rules changes the cost of directional exposure only marginally in
   these markets (one path, inspected data). The material items are (i) execution cost per traded contract (about 2 ticks plus fees, 6.3M for
   A2-D) and turnover, (ii) the difference between the theoretical continuous series and any real contract (FX
   especially), which affects how backtests on continuous series should be read, and (iii) the carry embedded in the
   term structure (section a), which is a return source in its own right rather than a cost to engineer away by roll
   timing.

## M1 reconciliation
rr_recon.py with RRCFG = M1 (CE-M1-R0, 3,936 orders, 823 contracts, 1,523 micro fills; output o_rrm1). Fill-based
P&L 1,504,652 reproduces the ledger; identity remainder 0; usable bars 100%.
| USD k | gap | instrument (b1) | roll legs (b2) | spread | slippage | fill-bar timing | outliers | fees | memo e2 | memo half-spread |
|---|---|---|---|---|---|---|---|---|---|---|
| 2010-26 | -608 | -35 | -252 | -52 | -119 | -8 | -80 | -62 | +277 | -276 |
| 2010-22 | -691 | -116 | -187 | -87 | -87 | -73 | -99 | -42 | +51 | -214 |
| 2023-26 | +83 | +81 | -65 | +35 | -32 | +66 | +19 | -20 | +226 | -62 |
Roll legs: spread -163k (of which outlier fills -67k), slippage -83k, fill-bar leg -6k. Mapping (a) is 0 again. Note: on
days M1 holds a micro its close never equals the parent's raw continuous close, so micro-held days count as off-map and
b1 includes small micro-versus-parent price differences.
Reading: for the monthly book the instrument difference is negligible (-35k over 16 years) and the gap is execution, of
which the ROLLS are the largest single item (-252k of -608k, 41%): with monthly decisions most of M1's trading is rolling,
and its rolls go into micro contracts that hold a quarter or less of the micro open interest (section b). This is the one
place where contract economics could matter for the 1M candidates: roll cost per contract in thin micro months. Measuring
it properly needs the roll fills' own quotes (available in the order records) rather than daily closing quotes; that is
the next measurement, not a rule change.
