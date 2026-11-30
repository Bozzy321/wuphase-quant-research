# Invested without meaningful return, and missed opportunities by class (mandate 2026-12-01 section 3), 2026-12-01

Description only; nothing here is an entry filter. Research node, QC data only. Code: research/node2/idle.py (as
committed at 0400738, output o_idle) on the ledgers of research/node2/mvm.py (A2-D 10M; CE-002 BASE and CE-M1-R0 1M;
CE-003 CE-M1-R1 and CE-M3-R1 1M). Exploratory, inspected data, marks basis (Panama series, no costs).

## Definitions (fixed before running)
Non-overlapping 63-session windows on the ES calendar, 2010-07 to 2026-10 (66 windows). Gross risk G = sum over markets
of |position| x multiplier x sigma. INVESTED: window mean G at least half the run's mean G (every window qualified for
every book). IDLE: invested and |window P&L| <= 0.5 x daily P&L standard deviation x sqrt(63) (band in the table).
Market description per window: markets in a strong-trend state at the window end (|trailing 120-session sum r| /
sqrt(120) >= 2), mean |63-session move| in vol units, share of markets moving more than 1 vol unit, mean pairwise
correlation of daily r. Winning and losing market contributions are summed separately to tell offsetting from stillness.

## Results
| book (band) | class | windows (2023-26) | P&L % of capital | markets held | turnover | winning markets / losing markets | strong markets | mean move | share > 1 unit | mean correlation |
|---|---|---|---|---|---|---|---|---|---|---|
| A2-D (+-4.16%) | idle | 31 (4) | +0.66% | 18.8 | 0.17 | +6.21% / -5.55% | 0.9 | 0.69 | 24% | +0.104 |
| | gain | 21 (4) | +11.50% | 19.1 | 0.17 | +15.86% / -4.35% | 3.0 | 1.05 | 44% | +0.138 |
| | loss | 14 (6) | -7.85% | 19.1 | 0.18 | +2.75% / -10.59% | 0.4 | 0.57 | 16% | +0.162 |
| BASE (+-3.43%) | idle | 29 (5) | +0.24% | 8.6 | 0.21 | +4.18% / -3.93% | 1.0 | 0.72 | 24% | +0.112 |
| | gain | 22 (3) | +8.55% | 8.5 | 0.19 | +11.86% / -3.31% | 2.6 | 1.01 | 43% | +0.132 |
| | loss | 15 (6) | -6.36% | 8.7 | 0.24 | +1.46% / -7.82% | 0.6 | 0.56 | 16% | +0.148 |
| M1 R0 (+-4.22%) | idle | 30 (6) | +0.68% | 9.2 | 0.07 | +6.35% / -5.67% | 1.2 | 0.67 | 23% | +0.130 |
| | gain | 27 (6) | +9.91% | 9.1 | 0.07 | +13.35% / -3.44% | 2.1 | 0.92 | 36% | +0.118 |
| | loss | 9 (2) | -8.37% | 9.2 | 0.08 | +5.25% / -13.62% | 0.4 | 0.73 | 25% | +0.143 |
| M1 R1 (+-5.06%) | idle / gain / loss | 30 / 27 / 9 | +0.78% / +11.84% / -9.44% | 9.1 | 0.07 | idle +7.42% / -6.64% | 1.2 / 2.1 / 0.4 | | | |
| M3 R1 (+-4.79%) | idle / gain / loss | 32 / 26 / 8 | +0.48% / +11.62% / -9.39% | 9.1 | 0.08 | idle +7.02% / -6.54% | 1.1 / 2.2 / 0.5 | | | |
All windows: 1.5 strong markets on average, mean move 0.78 vol units, 29% of markets beyond 1 unit, correlation +0.127.
Idle share of windows: A2-D 47% (2010-22 52%, 2023-26 29%), BASE 44% (46%, 36%), M1 45% (46%, 43%).
Idle quarters common to A2-D, BASE and M1 (window start month): 2012-06, 2015-02, 2016-05, 2017-02, 2017-08, 2018-04,
2019-01, 2019-10, 2020-04, 2020-07 and 2024-03.

## Reading
1. Being invested without return is the normal state, not an exception: close to half of all quarters for every book.
2. Idle quarters are NOT quiet books. In every book the winning markets earned 4 to 7% of capital and the losing markets
   lost about the same; the books were fully positioned (same markets held and turnover as in gain quarters). Idle is
   offsetting, not stillness.
3. What the markets were doing: idle quarters had fewer strong trends than gain quarters (about 1 strong market against
   2 to 3) and smaller moves (0.67 to 0.72 vol units against 0.92 to 1.05), with LOWER cross-market correlation (+0.10 to
   +0.13). Loss quarters had the fewest strong trends (0.4 to 0.6), the smallest moves for the multi-speed books (0.56)
   and the HIGHEST correlation (+0.14 to +0.16): losses come when markets move together without trending, idleness
   when they move apart without trending.
4. In 2023-26 the multi-speed books turned idle quarters into loss quarters (A2-D 6 of 14 windows lost, 4 idle) while
   M1 stayed mostly idle or gained (2 of 14 lost). M1's lower turnover (0.07 against 0.17 to 0.24) is the visible
   difference; its idle quarters still carried the same offsetting gross P&L.
5. Consequence for research direction (not a filter): a trend book spends half its time carrying risk that nets to
   zero; an independent return source is most valuable if it earns in exactly those offsetting, low-trend,
   low-correlation quarters, and the term-structure results in results-contract-economics.md point to carry as one
   candidate.

## Missed opportunities by class (99 fixed opportunity windows, see results-monthly-vs-multispeed.md)
Aligned / flat / opposite (day weighted), windows never positioned, USD marks inside, size-weighted capture.
| class (windows) | A2-D | BASE | M1 R0 | M1 R1 |
|---|---|---|---|---|
| equity (15) | 91/1/8%, 0, +5,291k, 1.14 | 41/54/5%, 7, +476k, 0.68 | 41/53/6%, 7, +421k, 0.37 | 41/53/6%, 7, +511k, 0.37 |
| rates (22) | 93/0/6%, 0, +5,955k, 0.81 | 53/43/4%, 10, +437k, 0.39 | 52/42/6%, 10, +580k, 0.32 | 52/42/6%, 10, +679k, 0.31 |
| fx (20) | 82/1/17%, 0, +5,389k, 0.69 | 34/59/8%, 11, +354k, 0.30 | 27/58/15%, 11, +247k, 0.13 | 27/58/15%, 11, +296k, 0.13 |
| metals (17) | 82/4/14%, 0, +5,825k, 1.09 | 29/68/3%, 9, +291k, 0.36 | 25/67/8%, 9, +253k, 0.19 | 25/67/8%, 9, +355k, 0.22 |
| energy (12) | 80/2/18%, 0, +6,554k, 1.78 | 44/46/10%, 4, +651k, 1.17 | 43/43/14%, 4, +443k, 0.49 | 43/43/14%, 4, +550k, 0.51 |
| ags (13) | 76/1/23%, 0, +5,027k, 1.02 | 39/54/7%, 7, +529k, 0.71 | 40/53/8%, 7, +493k, 0.41 | 40/53/8%, 7, +564k, 0.39 |
The 1M books miss whole windows mainly in FX (11 of 20; 6J, and much of the time 6E and 6A, are not in the eligible set)
and rates (10 of 22; ZN and ZB never eligible) and metals (9 of 17). Where M1 is positioned its weakest class is FX
(capture 0.13, 15% of window days on the wrong side) and metals (0.19); energy and ags are its best. Missed opportunity
at 1M is first a participation (eligibility and contract size) problem in FX, rates and metals, and second a timing
problem in FX, where the 12-month sign is most often on the wrong side inside the move.
