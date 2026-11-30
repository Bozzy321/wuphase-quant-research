# SB-006b H-EFFICIENCY-001 step 1: A2-D's own entries (research node, 2026-11-30). Code cell18.py.

Question (mandate s3): were A2-D's failed and oscillating entries disproportionately in inefficient moves, beyond what
move size explains? Episodes: every A2-D position episode in the Stage B run BD2 (2010-06 to 2026-10, 20 markets),
rebuilt from the QC order list (entry = position from flat or a sign flip; exit = flat or flip): 2,056 episodes, 19 open
at the end. At each entry, data up to the decision day only: move size z and risk-normalised path efficiency ER over 20
and 60 sessions. Failed = alive 20 sessions or less (71% of episodes); survived = alive 60 or more (14%).
Inference clustered by market (difference computed within each market, then t across the 20 markets).

| | window 20 | window 60 |
|---|---|---|
| Entries in the direction of the past move | 55% | 53% |
| corr(ER, abs z) | 0.82 | 0.85 |
| Failed minus survived: raw ER | -0.045 (t -3.0) | -0.025 (t -3.6) |
| Failed minus survived: abs z | -0.165 (t -3.2) | -0.129 (t -2.8) |
| Failed minus survived: ER beyond size (residual within abs-z bins) | +0.003 (t +0.3) | -0.004 (t -1.5) |
| Failure rate by ER-residual tercile (low / mid / high) | 0.73 / 0.69 / 0.71 | 0.72 / 0.73 / 0.69 |
| 2023-26 failure rate, low vs high residual | 0.76 vs 0.77 | 0.76 vs 0.72 |

## Reading
* Failed A2-D entries did occur on less efficient moves, but only because they occurred on smaller moves. Once move size
  is held fixed, efficiency carries no information about failure (t 0.3 and -1.5; failure rates flat across terciles,
  including 2023-26).
* With returns normalised by volatility, efficiency and size are nearly the same quantity (correlation 0.82 to 0.85;
  ER is roughly abs z / (0.8 sqrt L)). The SB-006 "smooth" buckets were largely a size effect seen through a different
  lens. The connection between SB-006 and A2-D's failures is NOT established.
* A2-D enters against the recent 20- or 60-session move almost half the time (multi-speed blend), which is itself a
  more direct description of why many entries die young.
* H-EFFICIENCY-001 (risk-normalised form): NOT SUPPORTED as an incremental entry filter. Remaining open question, low
  priority: price-based efficiency, which also reflects volatility changes inside the window. Not pursued unless a
  separate mechanism motivates it. No thresholds were fitted.
