# HORIZON-001 results: forecast-horizon consistency (2026-12-01)

Definitions committed at 5bfe142 before any outcome. Code h_lib.py, h_real.py (closure fix at 3eed1c1), h_null.py,
h_boot.py; research node project 40208954, notebook horizon001.ipynb (kernel shared with entry001.ipynb, whose loaded
data and order lists were reused). Raw tables: outputs/ (transcribed from the QC output files) and calib-S1-synthetic.txt.
QC data only, simulation only, no Object Store, no optimiser. Exploratory: inspected history, read-only use of existing
backtests (A2-D = BD2 USD 10M, CE-M1-R0 USD 1M, BASE = CE-002 CAP BASE USD 1M). JP225 research not used.

One implementation defect was found and fixed before reading Q2: in the first run family A of A2-D and M1 read BASE's
position path (Python closure). Q1 was not affected. The fix is checked: family A of A2-D is now aligned with large
moves 85% of the time, flat 1%, opposite 14%, matching results-A2D-ledger.md (84/1/15).

## Q1. What generated the thesis, how long that information predicts, what closed the position

**Predictive horizon of each piece of information** (all market-days 2010-26, direction = sign of the signal, next-open
entry, net of 3 ticks, vol units; month-block 95%; outputs/o_hz1.txt):

| signal | 1 session | 5 | 20 | 60 | 120 |
|---|---|---|---|---|---|
| f20 | -0.05* | -0.04* | -0.01 | +0.22 | +0.75* |
| f60 | -0.06* | -0.03 | +0.07 | +0.33 | +0.98* |
| f130 | -0.06* | -0.03 | +0.08 | +0.47* | +1.20* |
| f260 | -0.06* | -0.00 | +0.20* | +0.73* | +1.71* |
| blend F | -0.06* | -0.02 | +0.14 | +0.52* | +1.43* |
| Fs (130/260) | -0.06* | -0.02 | +0.15* | +0.63* | +1.44* |
| T12 | -0.06* | +0.00 | +0.23* | +0.72* | +1.65* |

No component of the A2-D blend, including the fastest one, has directional value inside 20 sessions after costs. Even
f20's value appears only at 60 to 120 sessions. Every piece of information A2-D uses is medium-term information. In
2023-26 the fast and medium components lost value at 20 and 60 sessions (f20 -0.24, f60 -0.26 at 60); only f260, Fs and
T12 kept it (+0.37, +0.19, +0.40).

**Entry thesis (A2-D, 2,056 episodes).** The largest contributor in the trade direction was f20 in 790 episodes
(fill P&L -748k), f60 in 467 (+1.38M), f130 in 363 (+2.36M), f260 in 436 (+2.64M). 54% of entries agreed with the
12-month sign. Fast-led entries are the losing group; slow-led entries carry the money. Reconstruction fidelity: the
reconstructed blend has the episode's sign at 84% of entries (M1: T12 at 82%).

**What closed A2-D positions** (2,037 closed; first-match rule):

| exit cause | n | share | fill P&L | median life (bars) | 12m sign still = s | EV20 | EV60 |
|---|---|---|---|---|---|---|---|
| E3 blend sign change | 1,139 | 56% | -12.99M | 4 | 41% | -0.09 [-0.36,+0.19] | -0.43 [-0.92,+0.06] |
| E4 forecast fade (sign kept, target rounds to zero) | 393 | 19% | -0.95M | 5 | 55% | +0.01 | -0.29 |
| E2 structural (slow forecast flip after graduation) | 232 | 11% | +11.31M | 138 | 58% | +0.59 [-0.11,+1.28] | +0.98 [-0.33,+2.32] |
| E6 not explained by the reconstruction | 227 | 11% | +3.66M | 15 | 69% | -0.02 | -0.09 |
| E5 risk rescale | 46 | 2% | +2.39M | 47 | 78% | -0.13 | +1.20 (wide) |
| E1 forced (roll, unpriced) | 0 | | | | | | |

Of the 1,139 blend-sign exits, 666 (-8.91M) were driven mainly by f20 falling, 279 by f60, 194 by the slow components.
Risk rescaling closed almost nothing: 46 episodes, and IDM was the main piece in none of them (volatility 15, class weight
15, capital 16). Implementation clarification (harness rule, in h_real.py before any run): E3 is not applied to graduated A2-D
positions, which by the harness hold through blend sign changes; they can only leave by E2 or through E4 to E6.
Mandatory caps cannot close a position in this harness (the notional cap only limits size); the only
mandatory exit is the graduated slow exit (E2). Caveat: the E4/E5 split rests on a crude scale reconstruction (only 23%
of E3-E5 exits have a reconstructed target below half a contract), so E4 versus E5 is indicative; E2 and E3 are sign
based and reliable.

**Was the thesis still valid at exit, and what happened after?** The 12-month sign still agreed at 49% of closed
exits (41% of blend-sign exits). After the exit, the market in the old direction behaved like random dates in the same
environment: EV5 -0.06 [-0.16,+0.03], EV20 +0.01 [-0.19,+0.20], EV60 -0.16 [-0.55,+0.20] vol units (EV = post-exit
move minus pooled same-market, same-direction, same-T12, same-volatility-tercile controls from the next 252 sessions).
After the short-lived blend-sign exits the market if anything moved less in the old direction than random (EV60 -0.43,
interval just covering zero). Exits with the 12-month thesis intact show EV20 +0.18 and EV60 +0.37, exits after a flip
-0.14 and -0.68, but the method check (Q4) shows that this split manufactures about +0.3/+0.4 and -0.3/-0.5 on random
walks, so these numbers are not evidence of anything.

Bluntly: A2-D does manage medium-term information with fast-reacting rules (56% of exits are blend sign changes after a
median 4 bars, mostly caused by f20), and 41% of those exits happen while the 12-month thesis still holds. But the
opportunity that was abandoned did not, on average, continue: the market after those exits did no better than a random
date in the same environment. The mismatch is real descriptively and costs nothing measurable on average.

**CE-M1-R0** (245 episodes, median life 65 bars): 69% of exits are 12-month sign flips at the monthly decision (-0.56M),
31% are risk, rounding or eligibility exits with the thesis intact (+1.36M). After M1's exits the market moved against
the old direction: EV20 -0.87 [-1.61,-0.15]*, EV60 -1.49 [-2.64,-0.36]*, worst in 2023-26 (-4.06*). This is not
explained by the T12-split bias (the thesis-intact group, whose null bias is positive, shows EV60 -2.05). M1's exits
were not premature; if anything they were well timed (exploratory, n small, monthly exits were not calibrated
separately on surrogates).

**BASE** (2,004 episodes): the same picture as A2-D without the slow exit: blend sign 57%, fade 34%, risk 4%; EV20
-0.10, EV60 -0.14, both covering zero.

## Q2. Same entries, different management (daily aggregate series, net of identical costs; 1 risk unit = USD 1,000 per entry-date sd)

Sharpe of each family's daily aggregate P&L, by period of the P&L date (outputs/o_hz2.txt; full-sample Sharpe
difference against actual with month-block 95%):

| A2-D entries | 2010-16 | 2017-22 | 2023-26 | all | all, minus A |
|---|---|---|---|---|---|
| A actual | 0.93 | 0.21 | 0.08 | 0.49 | |
| M mechanical A2-D lifecycle (no sizing) | 0.76 | 0.79 | 0.15 | 0.45 | -0.04 [-0.49,+0.40] |
| B5 | -0.06 | 0.52 | -0.63 | 0.01 | -0.49 [-1.08,+0.09] |
| B20 | 0.26 | 0.42 | -1.13 | -0.01 | -0.51 [-1.08,+0.06] |
| B60 | 0.17 | 0.40 | -1.05 | -0.04 | -0.54 [-1.07,+0.00] |
| B120 | 0.45 | 0.03 | -0.51 | 0.07 | -0.43 [-0.95,+0.07] |
| C structural (exit on 12m flip) | 1.06 | 0.22 | 0.34 | 0.41 | -0.08 [-0.62,+0.46] |
| D constant risk + portfolio limit, exit as C | 1.13 | 0.22 | 0.64 | 0.69 | +0.20 [-0.30,+0.71] |

Net USD per 1,000 risk-unit sessions: A 18.3k, C 20.7k, D 21.0k, M 17.8k, B5 to B120 between -0.5k and +0.4k.
Family A's exposure grows far above its entry size because A2-D starts small near F = 0 and scales with the forecast
(22,592 unit-sessions a year against 4,829 for D), so annual dollars and per-episode totals are not comparable across
families; Sharpe and P&L per unit-session are.

| CE-M1-R0 entries | 2010-16 | 2017-22 | 2023-26 | all | all, minus A |
|---|---|---|---|---|---|
| A actual | 0.79 | 0.91 | 0.22 | 0.69 | |
| M | 0.40 | 1.11 | -0.08 | 0.56 | -0.13 |
| B5 / B20 / B60 / B120 | 0.22 / 0.38 / 0.40 / 0.68 | 0.23 / 0.51 / 0.31 / 0.68 | 0.23 / 0.42 / 0.15 / -0.62 | 0.22 / 0.43 / 0.30 / 0.39 | -0.46 to -0.25 |
| C | 0.68 | 0.66 | 0.17 | 0.43 | -0.25 [-0.67,+0.16] |
| D | 0.63 | 0.77 | 0.35 | 0.62 | -0.06 [-0.44,+0.30] |

| BASE entries | 2010-16 | 2017-22 | 2023-26 | all | all, minus A |
|---|---|---|---|---|---|
| A actual | 0.75 | 0.51 | 0.33 | 0.51 | |
| B20 / B60 | -0.08 / -0.45 | -0.37 / 0.05 | -0.47 / -0.75 | -0.28 / -0.35 | -0.79* / -0.85* |
| C | 0.90 | 0.21 | 0.36 | 0.43 | -0.07 |
| D | 1.11 | 0.46 | 0.77 | 0.79 | +0.28 [-0.17,+0.78] |

Reading:
1. Fixed-horizon exposure on the same entries is worse than actual management at every horizon from 5 to 120 sessions,
   for all three entry populations (full-sample Sharpe 0.0 to 0.1 for A2-D entries against 0.49). The entries carry no
   value at fixed horizons (consistent with ENTRY-001); the money comes from what management does after entry (keeping
   and scaling exposure while the forecast persists). Longer holding is not automatically better: B120 is no better
   than B5.
2. Structural invalidation (exit only when the 12-month sign flips) roughly matches actual management (A2-D 0.41 vs
   0.49, M1 0.43 vs 0.69, BASE 0.43 vs 0.51); its returns are concentrated (drawdown -1.77M on A2-D entries in 2023-26
   because repeated same-direction entries stack while each waits for a 12-month flip).
3. Independent portfolio-risk management (constant risk, portfolio limit, structural exit) has the highest Sharpe on
   A2-D entries in all three periods (+0.20, +0.01, +0.56 over actual) and on BASE entries in two of three (+0.36, -0.05,
   +0.44), and the shallowest drawdown among the long-holding families, but every full-sample interval covers zero and
   the 2017-22 difference is nil. On M1 entries it is slightly below actual. Under the rule fixed in definitions.md no
   family dominates, so no native USD 1M test is proposed.
4. The mechanical lifecycle rule without sizing (M) is close to actual on Sharpe (0.45 vs 0.49), so A2-D's forecast
   sizing adds little risk-adjusted value over holding one unit by the same lifecycle rule.

## Q3. Attribution of losses and wins (rules committed in definitions.md; outputs/o_hz3.txt)

A2-D closed losers (1,748, -28.73M), first match:

| category | n | loss | share | median life | loss 10-16 / 17-22 / 23-26 |
|---|---|---|---|---|---|
| L2 excessive exposure (resized >= 2x, constant entry size would lose < half) | 554 | -14.89M | 52% | 19 | -4.48M / -4.85M / -5.56M |
| L3 profit giveback (was >= 1 vol unit ahead) | 169 | -5.42M | 19% | 19 | -1.82M / -1.52M / -2.08M |
| L4 incorrect direction (market moved >= 1 vol unit against over 60 sessions) | 385 | -4.20M | 15% | 2 | -1.54M / -0.96M / -1.69M |
| L1 execution friction (marks >= 0, fills < 0) | 320 | -2.40M | 8% | 2 | -1.46M / -0.49M / -0.45M |
| L6 poor entry timing (thesis paid, -1 hit first) | 116 | -0.95M | 3% | 3 | |
| L5 unattractive opportunity (no 1-unit move either way in 60 sessions) | 73 | -0.47M | 2% | 3 | |
| L8 incompatible holding horizon (thesis paid, closed by the forecast) | 116 | -0.34M | 1% | 1 | |
| L7 premature exit (thesis paid, closed by risk or a mandatory rule) | 10 | -0.03M | 0% | 2 | |

Overlay: repeated expenditure on unresolved opportunities (same market and direction within 28 days of a loss, no
1-unit favourable move) 643 losers, -7.27M (25% of losses), spread across L1, L2 and L4.

Reading: horizon mismatch is not where A2-D loses money. "Incompatible horizon" and "premature exit" together are 1% of
losses: when the 60-session thesis paid, A2-D was almost always still in or re-entered. The losses are size added to
trades that then failed (L2) and gains given back (L3), plus short attempts in the wrong direction (L4, median 2
sessions). L2 is partly mechanical: A2-D starts small at F near zero and scales up, so most losers that lived a few
weeks qualify; the same scaling produces the winners.

A2-D winners (289, +32.16M): W1 large-move capture 47 episodes +12.90M (life 174, capture of the available move 1.00 at
actual size relative to entry size, median giveback 22 vol units, 12m sign still aligned at exit 83%, post-exit 60-session
move +6.0, i.e. the move continued after exit); W2 environment-supported 132, +13.37M (life 104, capture 0.47); W3
idiosyncratic 110, +5.89M (life 9, post-exit -1.5: short winners in environments without edge, not repeatable). Top 10%
of winners earn 60% of winner P&L. Winners are long-lived and mostly closed by the slow exit or unexplained causes;
winners closed while the move continued (W1 post60 +6.0) show the giveback and late exit side, not early exits.

Missed opportunities and flat periods (99 fixed-rule large-move windows): actual A2-D was aligned 85%, flat 1%, opposite
14% of window days, and earned +1.00M a year inside windows against -0.56M a year on non-window days (1M risk units).
Every family loses outside windows; D loses least (-23k a year against +130k inside). A2-D does not miss large moves;
it pays for being invested on days without large moves.

CE-M1-R0 losers (136, -2.20M): giveback 61% (-1.35M), incorrect direction 21%, excessive exposure 10%, execution 5%,
horizon and premature exit 0%. Winners: W2 47 (+1.70M, life 344), W1 12 (+0.68M), W3 40 (+0.63M, post-exit -3.3).
BASE losers repeat A2-D's pattern (excessive exposure 52%, direction 13%, giveback 12%, execution 12%; repeated
expenditure 35% of losses).

No winner characteristic is turned into a filter.

## Q4. Method checks (calib-S1-synthetic.txt, outputs/o_hzb.txt)

* S1 synthetic random walks (10 seeds, GARCH t(4) with a class factor): gross family-minus-mechanical differences are not
  manufactured (mean Sharpe differences -0.01 to +0.12, 1 of 60 intervals excludes zero). The spread across seeds of a
  full-sample Sharpe difference is about 0.25: a single-history Sharpe difference below about 0.5 is within chance, which
  is the scale of every non-fixed-horizon difference in Q2. Net differences on random walks are costs (B120 -0.48).
  Overall post-exit value is unbiased (EV20 -0.01, EV60 -0.05). Splitting exits by the 12-month sign at exit is biased:
  +0.27/+0.39 (still aligned) and -0.26/-0.46 (flipped), intervals excluding zero in 3 to 5 of 10 seeds.
* S2 month-block bootstrap of real increments (10 seeds; keeps cross-market dependence and within-month dynamics): the
  T12-split bias is small (+0.10/+0.09, -0.05/-0.09); overall EV +0.03/+0.01. Fixed horizons are 40 to 49k a year below
  the mechanical rule gross (2 to 3 of 10 intervals exclude zero), because the bootstrap keeps within-month persistence
  that blend management exploits; C and D show no difference.
* S3 real data, mechanical entries: the same ordering as on actual entries (C and D at or above M, fixed horizons below:
  B20 to B120 net Sharpe differences -0.73 to -0.86, intervals excluding zero).
* Dependence: daily aggregate series absorb overlapping episodes; all intervals are month-block bootstraps (date and
  month clusters, cross-market dependence kept). Effect sizes are given in USD a year and vol units.
* Multiple comparisons: 7 families x 3 periods x 3 populations plus full samples. The intervals that exclude zero are
  almost all fixed-horizon families being worse (A2-D B5 2010-16, B60 2023-26; M1 B120 2023-26; BASE B20 and B60);
  that direction is consistent across populations and with S3, so it is not a multiple-testing artefact. No positive
  difference against actual management survives.

## Conclusions

Evidence (exploratory):
* Every A2-D forecast component is medium-term information (value from 20 to 120 sessions, none inside 5 sessions
  after costs), and A2-D closes 56% of positions on blend sign changes after a median 4 bars, mostly driven by f20,
  with the 12-month thesis still intact 41% of the time. The mismatch exists.
* It does not cost money on average: after those exits the market did no better than random dates in the same
  environment, horizon and premature-exit losses are 1% of the loss total, and holding the same entries to the
  12-month invalidation does not raise Sharpe (0.41 vs 0.49). Fixed horizons of 5 to 120 sessions are clearly worse.
* A2-D's losses come from scaled-up failed trades, giveback and short wrong-direction attempts, concentrated on days
  without large moves; it does not miss large moves.
* M1's exits were not premature (post-exit moves went against the old direction).
Conjecture:
* Constant-risk sizing with an independent portfolio limit and a structural exit (family D) may improve risk-adjusted
  returns over forecast-scaled management (higher Sharpe in all three periods on A2-D entries, two of three on BASE),
  but no interval excludes zero and the 2017-22 gain is nil. Not dominant under the registered rule; no native test is
  proposed from this evidence alone.
Method:
* Post-exit value split by the state at exit (here the 12-month sign) is biased on random walks and must be reported
  only against a surrogate calibration.
