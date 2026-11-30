# SB-002 exposure persistence vs target chasing (EXPLORATORY, research node, 2026-11-30)

Lightweight simulation (cell4.py) in the SB-001 kernel: the 20 discovery markets, 2010-2022, the SB-001 exploratory
forecasts. Continuous positions in risk units (no rounding, no portfolio interaction, equal-weight average of markets),
P&L = x_{t-1} x price change / sigma_{t-1}; costs c x |change in x| in daily-sigma units (c 0, 0.02, 0.05). Sharpe is
scale free, so Sharpe comparisons are at matched risk. Not a LEAN result.

| Policy | mean abs x | turnover / day | Sharpe c 0 | c 0.02 | c 0.05 |
|---|---|---|---|---|---|
| P0 target chasing (x = F) | 0.98 | 0.144 | +0.74 | +0.66 | +0.53 |
| P1 A2-D-like (established: direction kept, floor 0.5) | 1.00 | 0.127 | +0.76 | +0.68 | +0.57 |
| P2 asymmetric (additions follow F; reductions only on fast disagreement and a halved target) | 1.26 | 0.080 | +0.78 | +0.74 | +0.68 |
| P3 symmetric buffer (trade only when target moves > 0.5) | 0.94 | 0.059 | +0.75 | +0.71 | +0.66 |

Yearly differences against P1 (risk-normalised, t across 13 years): P0 c 0 -0.27 (t -0.67), c 0.02 -0.43 (t -1.05);
P2 c 0 +0.36 (t +0.34), c 0.02 +0.92 (t +0.87); P3 c 0 -0.17 (t -0.29), c 0.02 +0.44 (t +0.76).

## Reading
1. Before costs, how exposure is managed barely matters in this representation (Sharpe 0.74 to 0.78). After costs,
   persistence pays because it trades less: P2 halves P0's turnover. A plain symmetric buffer (P3) gets most of the
   same benefit with even less turnover. None of the differences is statistically reliable.
2. So, holding forecast units fixed, asymmetric persistence looks like a cost mechanism, not a continuation mechanism.
   That does not explain the LEAN weekly result, whose gain was mostly gross. The difference: in LEAN, a held position
   is a fixed number of contracts, so when volatility falls in a calm trend, the held risk drifts above target; this
   simulation holds risk units fixed and cannot show that. New exploratory hypothesis H-VOLLAG-001: the weekly gain is a
   volatility-scaling lag (not re-cutting positions as volatility falls in established trends), not forecast persistence.
   Test next (exploratory, research node): the same simulation in contract units with weekly vs daily vol rescaling.
3. Decision (mandate s10): H-AEP-001 as forecast persistence: RETHINK. Keep the cost finding; test the volatility-lag
   representation before any registered strategy comparison.
