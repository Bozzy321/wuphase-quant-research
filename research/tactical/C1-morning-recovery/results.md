# C1 morning recovery: registered native test at USD 1,000,000 (2026-12-01)

Registration registration.md (6ce68b6) and implementation amendments 1 and 2 (no rule changes). Project 40263354, code
src/main.py at dbbf9ae, backtests in backtests.md, raw statistics in results/. QC minute data, regular hours only (no
overnight session; NKD's Japanese session absent), open-interest-mapped contracts, micros per CE-002, IB fees, 1 tick
slippage per side on top of quote fills (so the bid/ask spread is also paid). Every year 2010-2026 was inspected in
ENTRY-001: this is an in-sample executability test, not validation. Supporting evidence going in was weak (one hourly
event-study cell); the liquidation-recovery measurement was withdrawn by the hourly null calibration and is not used here.

## Result against the registered criterion
| | A: C1 long (PB, LR) | B: short mirror | C: random-day long placebo |
|---|---|---|---|
| trades (per year) | 1,109 (65.9) | 860 (51.1) | 522 (31.0) |
| mean risk per trade (1 sd) | 4,566 | 4,595 | 4,519 |
| gross P&L | +427,480 | +13,182 | +26,180 |
| fees / slippage / spread | 33,843 / 184,763 / 156,119 | 33,777 / 178,428 / 208,932 | 14,296 / 80,195 / 78,120 |
| net P&L (QC net profit) | +52,755 | -407,955 | -146,431 |
| gross / net per unit of risk | +0.084 / +0.010 | +0.003 / -0.103 | +0.011 / -0.062 |
| net 2010-16 / 2017-22 / 2023-26 | -137,130 / +139,789 / +50,096 | -157,946 / -146,341 / -103,668 | -22,469 / -94,131 / -29,831 |
| win rate; price above entry at the 4th hour | 52%; 55% | 43%; 46% | 45%; 47% |
| MFE / MAE (sd) | +0.49 / -0.43 | +0.40 / -0.42 | +0.37 / -0.39 |
| capture (P&L / MFE) | +0.02 | -0.26 | -0.17 |
| stopped out | 12% | 10% | 9% |

Registered criterion: (1) mean monthly net P&L of A minus C over 2017-01 to 2026-10 = +2.66k [+0.82, +4.43] (month
bootstrap): interval excludes zero; (2) A's 2023-26 net = +50,096 > 0. **C1 formally passes the registered criterion.**
A versus the short mirror B: +3.73k per month [+2.04, +5.47] over 2017-26.

## Is the difference just frequency or risk? (mandate 2026-12-01c point 3)
Risk per trade is the same in every arm (about 4,500, the 0.5% budget), so per-unit-risk and per-trade comparisons agree.
Arm C trades half as often as A, so C was scaled to A's trade count and to A's risk in every market x period cell:
| period | A net | C at A's trade count | C at A's risk | A minus matched C |
|---|---|---|---|---|
| 2010-16 | -137.2k | -88.9k | -89.7k | about -48k (A WORSE than random) |
| 2017-22 | +140.0k | -207.4k | -208.6k | about +348k |
| 2023-26 | +50.1k | -46.8k | -45.4k | about +96k |
| all | +52.9k | -343.1k | -343.8k | about +396k |
(31 A trades in 2023-26 fall in cells without C trades.) The advantage over random long entries is not a frequency or
risk artefact in 2017-26; in 2010-16 it is reversed.

## Reading, bluntly
1. Formally a pass; economically marginal. Net +52,755 on USD 1M over 16.8 years is about 0.3% a year. Costs (375k) take
   88% of the gross. At twice the fees and slippage the net is -166k, at three times -384k (spreads unchanged). The
   registered cost model charges both the quoted spread and one extra tick per side; that is conservative, but even the
   cost decomposition does not turn this into an economically meaningful return.
2. Circularity. The criterion window 2017-26 is exactly where ENTRY-001's hourly event study found the effect that
   selected C1. The out-of-selection period inside the history, 2010-16, shows A losing -137k and doing WORSE than
   frequency-matched random longs (-89k). The pass is what the selection guaranteed was likely; it is not independent
   evidence. Only the prospective record can be.
3. What the market did: after a pullback or liquidation in the regular-hours data, the next morning's first four hours
   rose more often than random (price above entry at the 4th hour 55% vs 47% random, 46% for the short mirror), with a
   wider range in both directions (MFE +0.49, MAE -0.43 sd), consistent with ENTRY-001. The short mirror earned nothing
   gross, so this is not a generic "fade yesterday" effect; it is long-side only.
4. By market (A net): NQ +114k, ES +57k, CL +28k carry it; 6E -52k, NKD -40k, ZN -32k, GC -12k lose. Equity index
   futures in 2017-26 are where it lives; rates and FX do not show it. PB (+50.8k net) carries it; LR is flat (+2.0k).
5. Execution: entries filled one minute after the regular open (mean and 90th percentile delay 1.0 minute); fees 34k,
   slippage 185k, spread 156k; max margin 10.6% of equity; 7 trades skipped for size, none for the risk cap; 21 skipped
   for stale contract data.
6. Loss attribution (A, 528 losers, -1,225k): direction 302 (-810k, the recovery did not come), timing 132 (-287k,
   below entry at the 4th hour but the session closed above entry: the 4-hour horizon was too short for those),
   management 34 (-80k, stopped out before a recovery or gave back MFE >= 0.5 sd), execution 59 (-24k, positive mid-to-mid
   but negative after costs), sizing 1 (-15k, gap through the stop).

## What follows (registered path) and what was not done
* Next per registration: a combined run with CE-M1-R0 in one shared USD 1M book, with risk budgets fixed in
  amendment-3.md before that run; then a frozen prospective record. The combined run was NOT run in this session: it needs
  a merged harness (CE-002 daily harness plus C1's minute-level intraday overlay on the same tickers) and could not be
  built, tested and finished before the 15:35 to 17:00 shadow window; it is the next item.
* My recommendation, given points 1 and 2: do the combined run only as a cheap check of netting and margin, and treat
  the prospective record as the real test; do not allocate research effort to tuning C1 (no rescue, no thresholds).
