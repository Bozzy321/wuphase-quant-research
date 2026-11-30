# A2-D ledger completion: open positions, excursions, risk units, SB-008 states, opportunity population (2026-11-30)

Source: every order of the Stage B A2-D run BD2 (project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102), re-read
in full (42,447 orders, 100 per call), episodes rebuilt with the SB-009 ledger.js logic (research/node2/a2d_export.js;
reproduces 2,037 closed episodes, +3,429,741, and 19 open). Research-node code: research/node2/a2d_ledger.py,
a2d_opps.py, a2d_gap.py, a2d_diag.py (QC data only; the exported text holds only fill-derived trade records; input
checksum 848194046 matched in browser and kernel). Exploratory, inspected data; future information is used only for
attribution (opportunity population, premature-exit tag).

## 1. Open episodes valued independently
Each of the 19 held contracts was marked at its own last QC daily close (all 2026-10-30, contract-level history), plus
the episode's fill cash flows minus fees. Open episodes = +2,202,714 (residual method had +2,198,989). Closed + open =
+5,632,455 against final equity minus capital +5,628,780: difference +3,675 (0.07%), so the ledger reconciles.
Largest open contributors: CL long +798k (from 2026-01), NKD long +325k, ZT short +216k, 6A long +176k, ZF short
+147k, 6E short +135k, NQ long +120k. Open losers: 6J short -43k (since 2025-07; MFE 179k, gave back 223k), HG long -42k.

## 2. Long versus short with open episodes included (USD; R = entry contracts x multiplier x daily price sigma at entry)
| | n | P&L | mean P&L/R (median) | win | MFE/R | MAE/R | giveback | capture fills (marks) |
|---|---|---|---|---|---|---|---|---|
| 2010-22 long | 687 | +6,516k | +2.5 (-1.9) | 17% | 21.4 | -6.5 | 30.8M | +0.17 (+0.36) |
| 2010-22 short | 675 | +2,248k | +2.7 (-2.0) | 15% | 25.3 | -9.3 | 30.6M | +0.07 (+0.15) |
| 2023-26 long | 358 | -242k | +3.8 (-2.0) | 12% | 19.6 | -6.9 | 14.5M | -0.02 (+0.05) |
| 2023-26 short | 336 | -2,890k | -2.3 (-1.7) | 13% | 12.4 | -7.4 | 10.9M | -0.36 (-0.38) |
Capture = sum of P&L / sum of MFE. Including open positions moves 2023-26 longs from -1,706k (closed only) to -242k:
the closed-only view overstated the long-side damage; the short-side damage (-2.9M) stands.
Mark basis vs fills: MFE, MAE and giveback come from close-to-close marks of the actual position path on QC's Panama
series. Over the whole run the marks sum to +15.59M against +5.63M from fills. Decomposition (a2d_gap.py): intraday leg
of the fill bar +0.55M, fees 0.72M, residual -9.80M (fill price versus bar open, the 1 tick model slippage, roll spreads,
bad quote opens). By episode period, fills minus marks were -7.0M (2010-22 long) and -2.5M (2010-22 short) but only
-0.9M and +0.2M in 2023-26, consistent with SB-007b (pre-2023 fill residual about 17 USD per contract, largely quote data
quality; 2023-26 about 0.2 USD). Consequence: pre-2023 capture on fills understates price capture; the 2023-26 numbers
agree on both bases. Path versus fill correlation per closed episode 0.95.

## 3. SB-008 state at entry (point in time: slow S = sign of 250-session sum of r, fast F = sign of 20-session sum)
| state at entry | 2010-22 long | 2010-22 short | 2023-26 long | 2023-26 short |
|---|---|---|---|---|
| bull aligned (S+, F+) | +4,003k n252 +4.2R | -766k n81 -15.0R | -1,322k n139 -0.5R | -206k n58 -2.2R |
| bear aligned (S-, F-) | +586k n55 +8.4R | +4,300k n200 +8.2R | -80k n43 -3.6R | -763k n93 -3.3R |
| fast-up in slow-down | +2,941k n231 +2.5R | -1,291k n121 -5.9R | +576k n108 +9.9R | -1,002k n56 -7.1R |
| fast-down in slow-up | -697k n115 -1.9R | -1,184k n241 -2.5R | +585k n68 +7.3R | -919k n129 +0.6R |
(mean P&L/R is outlier-sensitive; medians are near -2R in every cell with enough episodes.)
Reading: in 2010-22 the trend-consistent entries carried the book (bull-aligned longs +4.0M, bear-aligned shorts
+4.3M). In 2023-26 both aligned groups lost (bull-aligned longs -1.3M, bear-aligned shorts -0.8M), while longs entered
against a slow downtrend on a fast upturn made +0.6M and longs in fast-down-slow-up made +0.6M. Shorts lost in every
state in 2023-26. For H-BEARREV-001: shorts entered in established downtrends (bear aligned) and shorts entered when
the fast trend had already turned up inside a slow downtrend lost -1.77M of the -2.89M; the rest came from shorts
against slow uptrends. This supports "established moves stopped paying" in 2023-26 on both sides, not only bear
reversals.

## 4. By class (P&L, mean P&L/R, n; closed + open)
equity: 10-22 long +2,573k / short -1,788k; 23-26 long +1,304k / short -492k. rates: +1,659k / +2,175k; -1,152k / -116k.
fx: -1,535k / +2,576k; -1,202k / -245k. metals: +1,368k / -979k; +1,575k / -591k. energy: +720k / +1,507k; -96k / -1,236k.
ags: +1,731k / -1,243k; -670k / -210k.

## 5. Opportunity population (fixed rule, independent of A2-D)
99 opportunities (|120-session move| >= 2 vol units, windows every 20 sessions, merged), 16,440 market-sessions. Share
of each move that happened while A2-D was aligned / flat / opposite: 2010-22 up 84% / 1% / 15%; 2010-22 down 88% / 0% /
12%; 2023-26 up 87% / 1% / 12%; 2023-26 down (only 3 events) 97% / 1% / 2%. By class aligned share 80% (ags) to 90% (fx).
A2-D almost never MISSES a large move (flat less than 3% of the time); what it gives up is time spent on the wrong side
inside the move (10% to 21% of the move). Marks inside these windows: +34.0M; outside: -18.5M. The whole edge sits in
the large-move windows; everything else costs money. In 2023-26 there were only 12 such opportunities (3 down) against
87 in 2010-22: about 3 a year against 7 a year, so the main 2023-26 difference is the supply of large moves, not the
strategy's ability to be on them once they exist (windows must end by 2026-10-30, so the last months cannot qualify and
the 2023-26 count is somewhat truncated).

## 6. Rule-based tags (closed episodes; overlapping; mechanical, not narratives)
Losing episodes: 1,748, -28.7M. never favourable (MFE < 1R): 1,079 (62%), -8.6M. favourable then lost (MFE >= 4R): 405
(23%), -14.4M. premature exit (next 60 sessions moved >= 1 vol unit in the episode direction): 247 (14%), -4.1M. repeated
attempt within 28 days of a same-direction loss: 1,074 (61%), -13.6M. cost dominated (fees >= half the loss): 10, -4k.
slow trend turned during the episode: 194 (11%), -5.0M. resized up (max contracts >= 2 x entry): 824 (47%), -20.2M.
Winning episodes: 289, +32.2M; 79 inside a same-direction opportunity earned +27.1M (capture 0.58, mean +161R), the
other 210 earned +5.1M (capture 0.32). 18 losing episodes sat inside a same-direction opportunity (-0.6M).
What the evidence supports: (a) losses are dominated by repeated small attempts and by trades that went favourable and
were then lost (giveback), not by explicit costs; (b) episodes that were resized up account for most loss dollars,
which is partly mechanical (bigger positions lose more dollars) and needs a risk-normalised follow-up before any claim;
(c) premature exit is a minority of losses. Not measured here: portfolio concentration and forced cuts.

## Limitations
Marks are close to close on QC's Panama series, not the held contract, and miss the fill bar's open-to-close leg; pre-2023
fills carry known quote-quality noise. R uses one daily sigma, so R multiples are large; compare across groups only.
Opportunities and the premature-exit tag use future data and must not be used as filters.
