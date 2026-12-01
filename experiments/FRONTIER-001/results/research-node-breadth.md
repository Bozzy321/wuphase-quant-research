# FRONTIER-001 breadth arm, research-node ESTIMATE (2026-12-01 22:20, src/fr_breadth.py at bdc7ec0, notebook fr002.ipynb)

Registered in registration-breadth.md (98141aa). Run under infrastructure/QC-USAGE-RULES.md: one pasted cell, plain
import of the visible module fr_breadth.py, one readable output file (o_fr003.py). Stress computed in the browser from
the monthly series with the same JS code as research-node-estimate.md (seed 1, 10,000 paths).

Universe: 43 roots loaded; XS-002-eligible markets per month mean 21.6; after the unchanged CE-002 eligibility at USD 1M
(2 contracts at |F| = 1, at most 2 markets per driver) the ACTIVE book averages 8.8 markets (min 5, max 11) and 7.2
drivers, about the same count as the 20-market book. January sets: 2011 GE HE LE M6E NQ ZC ZL; 2014 ES GE HE HG LE M6E
NG VX ZL; 2018 ES GE HE M6E MGC NG VX ZC ZL; 2022 GE LE M2K M6E MBT MCL MES MGC ZC; 2026 HE M2K M6E MBT MCL MES MGC ZC ZM.

| arm | CAGR | vol | Sharpe | maxDD | Calmar | longest uw | skew | worst 12m | costs | B1 50% / 30% / below | B1 CAGR p5 / p50 | B2 50% / 30% | B4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 broad 10% | +4.53 | 9.58 | 0.51 | -22.3 | 0.20 | 1,599 | -0.37 | -16.0 | 0.72 | 0.0 / 6.8 / 7.3 | -0.6 / +4.2 | 2.0 / 30.9 | -36.2 |
| M1 broad 15% | +6.11 | 14.35 | 0.49 | -32.5 | 0.19 | 1,688 | -0.42 | -22.8 | 1.05 | 1.9 / 33.9 / 9.8 | -1.5 / +5.6 | 17.9 / 67.2 | -48.2 |
| M1 broad 20% | +7.57 | 19.06 | 0.48 | -42.8 | 0.18 | 1,671 | -0.42 | -29.8 | 1.38 | 11.7 / 68.4 / 12.7 | -2.9 / +6.8 | 41.1 / 88.4 | -58.9 |
| M1 20-market 10% (estimate) | +6.96 | 9.76 | 0.74 | -21.3 | 0.33 | 562 | +0.11 | -20.2 | 0.56 | 0.0 / 2.3 / 1.1 | +2.3 / +7.2 | 1.1 / 20.8 | -39.8 |
| M1 20-market 15% (estimate) | +9.56 | 14.40 | 0.71 | -31.8 | 0.30 | 749 | +0.11 | -30.2 | 0.80 | 0.7 / 18.8 / 1.7 | +2.5 / +9.9 | 10.1 / 54.3 | -54.1 |
| M1 20-market 20% (estimate) | +12.14 | 19.03 | 0.70 | -41.7 | 0.29 | 756 | +0.06 | -39.2 | 1.04 | 4.3 / 42.9 / 2.0 | +2.8 / +12.7 | 27.5 / 76.0 | -65.3 |

Answer: under these rules breadth does NOT raise M1's Sharpe or survivable CAGR; it lowers them (Sharpe 0.74 to 0.51 at
10%, underwater spells three times longer, monthly skew turns negative). The reason is mechanical and is the finding:
at USD 1M the CE-002 eligibility rule (at least 2 contracts at unit forecast, at most 2 markets per driver) does not let
the book grow. Adding classes cuts each market's risk weight, so fewer markets clear the 2-contract minimum, and the
driver cap keeps grains and energy at two each. The book stays at about 9 markets but swaps liquid rates and FX (ZT, ZF,
6B, 6A, NKD fail the XS-002 next-contract volume test or the minimum) for GE, livestock, VX and BTC, which earned less.
Breadth needs either more capital per market or finer contracts (micros); at USD 1M with whole contracts the
granularity limit, not the market list, caps the number of independent bets. Estimate only; no native run planned
because it does not change the recommendation.
