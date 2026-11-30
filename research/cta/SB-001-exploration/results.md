# SB-001 Stream B exploratory market study (EXPLORATORY, 2026-11-30)

Status: EXPLORATORY. Hypothesis discovery, not independent testing. Nothing here feeds the frozen A2D-v1 evaluation.
Environment: QuantConnect research node (R2-8), project 40208954 "WuPhase Stream B Research", notebook research.ipynb
(code: sb001.py cell 1, cell2.py cell 2). Data: QC continuous futures, BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY mapping
(not the strategy's DATAFIX series), the 20 discovery markets, 2009-06 to 2022-12, statistics on 2010-2022 sessions.
No ObjectStore, no reserved markets, no 2023+ data. Output transcribed from the notebook's output view (QC strips
notebook outputs on sync, so the transcription is the record).

Representations (exploratory, not the strategy's exact forecasts): f_h = (p_t - p_t-h) / (sigma_t sqrt h), sigma = EWMA of
price changes (alpha 1/61); F = clip(SCALE_MAIN x mean(f20, f60, f130, f260), +/-2); Fs = clip(SCALE_SLOW x mean(f130,
f260), +/-2); trend direction d = sign(Fs); age = sessions since the sign of Fs last changed; progress = move since then in
U (U = sigma sqrt 21 at the sign change). "Established" = age >= 21 and progress >= 1 U (A2-D's graduation idea, defined
on the market, not on trades). R_h = d x forward h-session move / U_t. Excess x63 = bucket mean minus the mean of all
established sessions, per year, t across 13 years. Sessions overlap heavily within a market: n is not independent;
the yearly t is the honest unit and is still optimistic (cross-market dependence within a year).

Population: 20 markets, 61,592 sessions, 38,125 established (61.9%).

## A1a fast agreement inside established trends
| bucket | n | R21 | R63 | R130 | x63 | t63 | volr21 | R63/volr |
|---|---|---|---|---|---|---|---|---|
| all established | 38125 | +0.109 | +0.280 | +0.556 | 0 | | 1.024 | +0.266 |
| d*F >= 1 | 22487 | +0.147 | +0.368 | +0.784 | +0.031 | +0.58 | 1.044 | +0.340 |
| 0.5 <= d*F < 1 | 7929 | +0.039 | +0.124 | +0.349 | -0.135 | -2.15 | 1.000 | +0.132 |
| 0 <= d*F < 0.5 | 4955 | +0.096 | +0.223 | +0.170 | -0.010 | -0.09 | 0.988 | +0.214 |
| -0.5 <= d*F < 0 | 2154 | +0.036 | +0.147 | +0.073 | -0.144 | -0.56 | 0.988 | +0.167 |
| d*F < -0.5 | 600 | -0.015 | -0.003 | -0.306 | -0.374 | -1.47 | 1.025 | +0.025 |

## A1b five-session forecast change in the trend direction
| bucket | n | R21 | R63 | R130 | x63 | t63 | volr21 | R63/volr |
|---|---|---|---|---|---|---|---|---|
| dF5 <= -0.5 | 4496 | +0.096 | +0.231 | +0.346 | -0.044 | -0.72 | 1.020 | +0.234 |
| -0.5 < dF5 <= -0.15 | 7390 | +0.095 | +0.226 | +0.361 | -0.032 | -0.64 | 1.003 | +0.224 |
| abs(dF5) < 0.15 | 14820 | +0.128 | +0.348 | +0.741 | +0.035 | +1.14 | 1.049 | +0.322 |
| 0.15 <= dF5 < 0.5 | 7606 | +0.081 | +0.231 | +0.533 | -0.025 | -0.61 | 1.002 | +0.219 |
| dF5 >= 0.5 | 3813 | +0.136 | +0.278 | +0.509 | +0.013 | +0.16 | 1.018 | +0.258 |

## A2a progress since the slow sign change
| bucket | n | R21 | R63 | R130 | x63 | t63 | volr21 | R63/volr |
|---|---|---|---|---|---|---|---|---|
| 1-2 U | 7930 | +0.081 | +0.186 | +0.555 | +0.001 | +0.01 | 1.017 | +0.187 |
| 2-4 U | 12249 | +0.099 | +0.279 | +0.618 | -0.015 | -0.18 | 1.021 | +0.257 |
| 4-8 U | 10326 | +0.199 | +0.526 | +0.796 | +0.334 | +2.22 | 1.040 | +0.509 |
| >= 8 U | 7620 | +0.034 | +0.047 | +0.117 | -0.283 | -1.22 | 1.016 | +0.031 |

## A2b age of the slow sign
| bucket | n | R21 | R63 | R130 | x63 | t63 | volr21 | R63/volr |
|---|---|---|---|---|---|---|---|---|
| 21-60 | 5503 | +0.079 | +0.084 | +0.504 | -0.080 | -0.31 | 1.037 | +0.045 |
| 61-130 | 9491 | +0.106 | +0.405 | +0.934 | +0.149 | +0.99 | 1.038 | +0.370 |
| 131-260 | 12605 | +0.158 | +0.422 | +0.619 | +0.103 | +0.97 | 1.009 | +0.426 |
| > 260 | 10526 | +0.070 | +0.102 | +0.168 | -0.153 | -1.50 | 1.023 | +0.094 |

A1 by class, fast disagreeing (d*F < 0) vs all established, R63: equity +0.388 vs +0.408 (n 402); rates +0.302 vs +0.511
(600); fx -0.085 vs +0.265 (497); metals +0.170 vs +0.022 (400); energy +0.011 vs +0.107 (414); ags -0.119 vs +0.164 (441).

## A3 contract granularity (contracts held at |F| = 1 under 10% target vol, 6 equal groups, IDM 2, yearly price-change sd)
| Capital | 2016 median contracts | markets < 1 contract | < 3 | mean rounding error (|F| 0.25-2) | 2022 median | < 1 | < 3 | rounding error |
|---|---|---|---|---|---|---|---|---|
| $100,000 | 0.10 | 100% | 100% | 99% | 0.04 | 100% | 100% | 100% |
| $500,000 | 0.48 | 79% | 100% | 68% | 0.22 | 100% | 100% | 87% |
| $1,000,000 | 0.96 | 53% | 95% | 39% | 0.44 | 85% | 100% | 66% |
| $10,000,000 | 9.58 | 0% | 0% | 4% | 4.42 | 0% | 10% | 8% |

## Reading (exploratory; each line says what would test it)
1. Short-horizon forecast weakening carries no detectable information about continuation inside established trends
   (A1b: no gradient, all |t| < 1.2). Exposure cuts triggered by the fast blend falling therefore give up continuation
   without being told anything. This supports H-AEP-001 (asymmetric persistence) as a mechanism, consistent with
   RESIZE-001. Test: a registered policy that does not cut established exposure on blend weakening alone, at matched
   ex-ante risk, against A2-D.
2. Outright disagreement is different from weakening: d*F < -0.5 has the lowest continuation (x63 -0.37, t -1.5, small
   n), and the effect is concentrated in fx and ags; equity and metals disagreement is not informative. So "require
   stronger evidence to reduce" is not "never reduce": deep disagreement is weak evidence of deterioration. The
   non-monotone 0.5-1 bucket (t -2.15) sits between two unremarkable buckets and is treated as noise from multiple cuts.
3. Remaining opportunity is not monotone in distance travelled or age: the middle of a trend (4-8 U, 61-260 sessions)
   carries the most forward move per unit risk; very extended trends (>= 8 U, > 260 sessions) carry little. This is
   one look at two cuts; it suggests "economic time" (progress in U) may describe trend life better than calendar age,
   and that very mature trends deserve no extra exposure. Not a basis for any rule yet.
4. Granularity is a first-order implementation constraint, not a detail. With standard contracts, the frozen design is
   not executable below roughly $5-10 million: at $1 million, 85% of markets cannot hold one contract at |F| = 1 (2022
   volatility); rounding error averages 66%. Even at $10 million, the median market holds about 4 contracts in 2022, so
   rounding and the 0.5-contract buffer floor materially shape exposure (consistent with the RESIZE-001 rounding residual
   being the largest single cost). Next: repeat with micro contracts where they exist (MES, MNQ, M2K, MYM, MGC, SIL,
   MHG, MCL, M6E, M6A, M6B; micro treasury yield futures differ in design) and a fractional-contract diagnostic.

## A3b granularity with smaller contracts (cell 3; 2022 volatility, |F| = 1, IDM 2; size factors from exchange specs:
micros 1/10 for ES NQ RTY 6E 6B 6A GC HG CL, 1/5 SI; minis 1/4 NG, 1/5 ZW ZC ZS; none for NKD ZT ZF ZN ZB 6J)
| Capital | standard: median, <1, rounding error | micros: median, <1, rounding error | micros + minis: median, <1, rounding error |
|---|---|---|---|
| $100,000 | 0.04, 100%, 100% | 0.15, 100%, 89% | 0.19, 100%, 86% |
| $250,000 | 0.11, 100%, 98% | 0.38, 75%, 71% | 0.48, 70%, 62% |
| $500,000 | 0.22, 100%, 87% | 0.76, 65%, 52% | 0.97, 50%, 40% |
| $1,000,000 | 0.44, 85%, 66% | 1.51, 35%, 33% | 1.93, 20%, 24% |
| $2,000,000 | 0.88, 55%, 39% | 3.02, 20%, 17% | 3.87, 10%, 12% |
| $5,000,000 | 2.21, 10%, 16% | 7.55, 0%, 7% | 9.67, 0%, 5% |

5. Micro contracts lower the practical floor of the frozen design to roughly $2 million (rounding error near 15%), not
   to $100,000-$500,000. The binding markets are the four Treasury futures, NKD and 6J, which have no smaller contract.
   A small-capital WuPhase portfolio is therefore a different design question (universe, allocation and granularity),
   not a scaled-down A2-D. Candidate Stream C topics: contract-aware allocation; universe choice by tradable
   granularity decided before seeing returns; and a fractional-contract diagnostic benchmark that measures how much
   of A2-D's discovery result depends on scale.
