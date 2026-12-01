# MOVES-001 results: where large directional moves start (2026-12-01)

Definitions committed at 35987f7 before any outcome. Code m_core.py, m_real.py, m_boot.py, m_null.py, m_a2d.py; post-outcome
checks m_post.py to m_post5.py and m_fix.py. Research node, project 40208954, own notebook moves001.ipynb. QC data only,
simulation only, no Object Store, no optimiser, no backtest launched. A2-D read-only (BD2 order list, 42,439 orders, no
missing pages). Raw tables in outputs/ (transcribed from QC project files; N1 run locally on synthetic data).
Exploratory: the 2010-2026 history is inspected, so nothing below validates anything.

## 0. A data defect found on the way (read this first)
QC's FX continuous futures (6E 6J 6B 6A, LAST_TRADING_DAY mapping, Panama adjustment) contain unadjusted level shifts
from 2008 to 2017-02: 41 days of 8 to 39 daily sd in 2010-17 alone, every one on the Friday or Monday after a mid-quarter
serial-month expiry (mid Feb, May, Aug, Nov), none reversing, each with a 1.5% to 11% jump in the RAW front/next price
ratio and no roll in the RAW front series (outputs/o_post.txt, o_post4.txt). In that window (9% of days) sit 40% to 50% of
all 4+ sd FX days before 2017; after 2017-02 the window holds none. These are contract switches without adjustment, not
market moves. They manufactured 20 of the 39 "abrupt" episodes, more than half of the VOLUP state's ON days, and a
spurious -4.7 vol unit FX effect in the term-structure state. Two in-place repairs failed (v1 too narrow because its 8 sd
condition is circular once earlier jumps are removed; v2 hit 247 days in 6E alone, i.e. it also removed genuine moves),
so the sensitivity run (v3) drops FX before 2017-03-01; FX re-enters after its warm-up, about 2018-03.
This is not a MOVES-001 issue only: ENTRY-001, HORIZON-001, the A2-D marks (wp_load P2) and every FX number built on these
series before 2017 carry the same jumps. It is a plausible part of the H-EXECDRAG "instrument, FX pre-2023" residual.
Both versions are reported below. Where they differ, v3 is the one to believe.

## 1. Large-move episodes, abrupt versus gradual
Rule: |sum r over 60 sessions| / sqrt(60) >= 2, merged per market when same-direction start dates are within 20 sessions.
Type from the largest 3-session block's share of the 60-session move: abrupt >= 0.5, gradual < 0.25, mixed otherwise.

| | episodes (per market-year) | abrupt | mixed | gradual | abrupt by period | gradual by period |
|---|---|---|---|---|---|---|
| real, as loaded | 274 (0.82) | 39 | 179 | 56 | 26 / 10 / 3 | 24 / 21 / 11 |
| real, v3 | 249 (0.81) | 19 | 174 | 56 | 6 / 10 / 3 | 24 / 21 / 11 |
| N1 random walks with volatility clustering (20 seeds, all 20 markets) | 288 +-17 (about 0.89) | 37 +-5 | 213 +-17 | 39 +-6 | 15 / 13 / 8 | 16 / 14 / 8 |
| N2 month-block bootstrap of the v3 data (10 seeds) | 258 | 31 +-8 | 171 +-14 | 56 +-6 | 14 / 11 / 6 | 23 / 22 / 11 |

Evidence:
* The number of 2-sigma 60-session moves is what a random walk with volatility clustering produces (0.81 against about
  0.89 per market-year). Large-move supply is not abnormally rich in any period; 2023-26 has 15 a year against 12 and 18.
* Genuine abrupt starts are rare, about half the N1 rate (19 against about 35 expected at the same market-years), and below
  the bootstrap (31 +-8). Real repricing jumps that then hold for 60 sessions are less common than chance would give.
* Gradual moves are more common than on the GARCH random walk (56 against about 37 at the same market-years, about 3 sd)
  but exactly as common as in the month-block bootstrap (56 +-6). Within-month dynamics of real returns are enough to
  produce them; they do not need dependence longer than a month.
* Abrupt moves are mostly short-side (14 of 19) and in equity indices (8 of 19, e.g. ES 2018-01-26, 2018-09-20, 2019-12,
  2025-01).

Which type the CTA captures and which it pays for (v3; A2-D actual at USD 1M, proxy in vol units):

| type | n | A2-D aligned / opposite at start | A2-D aligned days in move | A2-D USD per episode, first 5 sessions / 60-session move | proxy capture of move (real / N1 / N2) | proxy aligned at start (real / N1) |
|---|---|---|---|---|---|---|
| abrupt | 19 | 16% / 79% | 30% | -1,114 / +871 | 0.27 / 0.16 / 0.29 | 26% / 37% |
| mixed | 174 | 45% / 49% | 67% | -313 / +10,718 | 0.68 / 0.45 / 0.55 | 37% / 34% |
| gradual | 56 | 64% / 30% | 82% | +297 / +18,358 | 1.06 / 0.59 / 0.67 | 61% / 33% |

* The CTA's money from large moves is gradual and mixed moves: A2-D span totals +1.45M (gradual) and +2.95M (mixed)
  against +41k for abrupt moves. It is positioned for gradual moves before they start (64% aligned, against 33% on random
  walks), because they continue an existing drift.
* Abrupt moves catch it on the wrong side (79% opposite at the start, worse than a coin) and it captures about a quarter
  of them, no better than on surrogates. They are too few to matter in money: the CTA neither earns nor loses much there.
* What it pays for is ordinary days: A2-D -194k a year outside all episode spans (-106k in 2010-16, -215k in 2017-22,
  -321k in 2023-26); the proxy -152k (-124k, -151k, -187k).
* Method warning: the "earns inside large-move windows, loses outside" split is largely a selection identity. The same
  proxy on N1 random walks earns +206k a year inside spans and loses -280k outside (N2: +154k, -161k). The real book's
  edge over surrogates is a better capture of gradual and mixed moves (0.68 to 1.06 against 0.45 to 0.67), not the sign of
  the split. The +1.0M / -0.56M HORIZON-001 framing should be read against this null.

## 2 and 3. State variables (eight, fixed before outcomes)
EV = ON-day outcome minus pooled forward-window matched control (same market, 12-month sign and volatility tercile),
PS = an episode in the position direction starts within 20 sessions (points), F20 / F60 = net forward return in vol
units. Intervals: calendar-month block bootstrap. Surrogate z = (real - surrogate mean) / surrogate sd across seeds.
Full tables: outputs/o_mv1.txt (as loaded), o_mv1_fx3.txt (v3), surrogate-survival.txt.

v3 data, full sample and periods (10-16 / 17-22 / 23-26; * interval excludes zero):

| state | PS full | F20 full | F20 by period | F60 full | N1 / N2 z on F20 | verdict |
|---|---|---|---|---|---|---|
| VOLUP vol rising from low base | -3.2* | -1.04* | -1.12 / -0.73 / -1.14 | -1.54 | -2.8 / -1.9 | null (one period, N2 fails) |
| VOLDN vol falling | +0.2 | -0.19 | -0.14 / -0.32 / -0.05 | -0.27 | -1.5 / -0.9 | null |
| PROPC class peers moved, market quiet | -2.3* | -0.03 | -0.07 / -0.11 / +0.19 | -0.61 | -0.5 / -0.3 | null on returns; fewer starts (one period) |
| PROPX leader moved (CL to ZT ZF ZB, ZN to FX), market quiet | +0.8 | +1.90* | +1.52* / +2.54* / +0.79 | +3.19* | +4.4 / +4.3 | candidate (v3 only) |
| CORRHI high cross-market correlation | +0.3 | -0.19 | -0.52 / -0.07 / -0.30 | -0.44 | -1.0 / -0.6 | null |
| TSCHG front/next spread change | -1.4* | +0.07 | +0.15 / +0.29 / -0.49 | +0.43 | +1.3 / -0.6 | null (as loaded -1.04*, FX artefact) |
| VOLEXP volume expansion | -1.2 | +0.16 | +0.46 / +0.01 / -0.01 | +0.49 | +1.1 / +1.1 | null |
| OIEXP open-interest expansion | -0.7 | +0.05 | -0.19 / +0.27 / +0.07 | +0.09 | +0.6 / +0.1 | null |

Money at 1 risk unit (USD 1,000 per daily sd): PROPX +1,903 per ON market-day over 20 sessions, +8,758 a year if one unit
were added on every ON day (92 ON market-days a year). Every other state's F20 effect is within +-200 USD per ON day and
not distinguishable from zero. By side (v3): PROPX long +1.55*, short +2.26*; VOLDN long -0.32* (one cell).

Tests: 8 states x 3 outcomes x 3 periods = 72 period cells for the candidate rule (288 with full, long and short cells),
run on two data versions. As loaded, 12 of 72 period cells excluded zero, mostly PS cells and FX-contaminated cells;
in v3, 8 of 72. By chance about 3.6 per version.

Readings:
1. Volatility transition, correlation regime, term-structure change, volume and open interest carry no stable
   information about where large moves start or about forward trend returns, after matched controls and surrogates.
   The tempting results as loaded (VOLUP F20 -1.14, TSCHG F20 -1.04, z -14.5 against N1) were FX data artefacts: VOLUP
   fell to 661 ON days and TSCHG F20 to +0.07 once FX before 2017 was removed. VOLUP keeps a negative F20 (-1.04) on
   659 ON days, concentrated in equity indices (-3.31 as loaded), but in one period only and not beyond N2.
2. Several states LOWER the chance that a large move starts in the next 20 sessions (PROPC -2.3, TSCHG -1.4, VOLUP -3.2
   points, VOLEXP -2.9 in 2017-22), never raise it beyond chance. Market states that look like "something is happening"
   tend to precede ordinary days, not large moves. None passes the rule (one period each, or below the size bar).
3. Correlation: mean pairwise correlation rose 0.110, 0.131, 0.184 by period, and high-correlation days are 13%, 54%,
   28% of dates; trend positions held in those regimes do slightly worse (F20 -0.19, F60 -0.44) but not measurably so.
   The invested-without-return association (loss quarters had high correlation) is a description, not a predictor.
4. PROPX is the one market-level state with a stable, large, surrogate-surviving effect: after crude oil moves 1.5 sd
   over 20 sessions while US rate futures have not moved (|z20| < 1), rate futures move in the inflation-consistent
   direction over the next 20 to 60 sessions (+2.22 vol units at 20, +3.98 at 60 for the rates leg); after the 10-year
   moves, FX follows (+1.44, 2018 on only). Both sides pay. It does not raise the chance of a 2-sigma move start
   (PS +0.8, not significant): it is drift, not a large repricing.

PROPX caveats (outputs/o_post5.txt), stated bluntly:
* On the data as loaded it fails the rule (2010-16 +0.36, diluted by the FX jumps in the FX leg). It passes only after the
  post-outcome FX exclusion. The rates leg itself uses no FX data and is identical in both versions; the 2010-16 cell in
  v3 is that leg alone (+1.52 [+0.11, +2.57], 369 ON days).
* 2023-26 is weak (+0.79 overall, rates leg +0.44, not significant).
* Concentrated in years: 2022, 2018 and 2017 give 77% of the excess; 2010, 2011, 2016, 2020 and 2025 are negative. Leave
  one year out never drops the full-sample F20 below +1.57. 75 distinct rate triggers and 35 FX triggers.
* Exploratory and in-sample; the 75 + 35 triggers are the effective sample, not 1,549 days.

## 4. Candidates
One: PROPX, written up in candidates.md with mechanism, exposure change and a proposed registered USD 1M native test
(not run). It is a separate directional sleeve idea, not a change to structural CTA risk.

## Conclusions
Evidence:
* Large 60-session moves occur as often as a random walk with volatility clustering produces; genuine abrupt starts are
  rarer than chance and gradual ones are as common as within-month dynamics produce.
* The CTA earns from gradual and mixed moves it is already positioned for and is mostly on the wrong side of the few
  abrupt ones; its cost is ordinary days (-194k a year at USD 1M for A2-D, -321k in 2023-26). The inside/outside split
  itself is mostly mechanical (it appears on random walks).
* None of volatility transition, class propagation, correlation regime, term-structure change, volume or open-interest
  expansion tells, point in time, that a large move is about to start or that a trend position will do better.
* QC FX continuous series before 2017-03 contain unadjusted serial-expiry jumps; earlier FX results need re-checking.
Conjecture (needs the registered test):
* Cross-asset propagation from oil to US rates, and from US rates to FX, is a slow drift that a separate sleeve could earn
  (PROPX). Weak in 2023-26 and year-concentrated.
