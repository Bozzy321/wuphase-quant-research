# Decision log (newest last). Decisions are by Bowen unless marked otherwise.

| Date | Decision | Supersedes / notes |
|---|---|---|
| 2026-10-28 | CTA-BASE-001 kept as the tradable trend foundation; data validation before performance evaluation | |
| 2026-11-28 | Primary testing moves to multi-asset CTA trend following; CYP and REC15 frozen as equity benchmarks; macro/micro research is context, never a compulsory filter | |
| 2026-11-28 | Multi-horizon risk engine (sigma*, adverse sigma*, HAR) accepted as a negative result; plain EWMA com 60 is the reference estimator | CTA-BASE-002 V1 R1/R2 |
| 2026-11-28 | DATAFIX and BUFFIX adopted as the corrected base (C1); frozen B preserved unchanged | DD-002, DD-003 |
| 2026-11-28 | Strategy intent: enter credible medium-term trends, allow uncapped long-term continuation, no fixed holding period | |
| 2026-11-28 | Probation (A1a, A1b) and sizing (A2-S, A2-DS, A3) variants archived; thresholds not to be optimised further | L2 policy runs |
| 2026-11-28 | A2-D = leading management candidate (persistent directional management with a 0.5 minimum exposure rule) | |
| 2026-11-28 | 0.5 entry qualification archived (no value under A2-D; interaction -0.32%/yr, t -1.5) | L3 Q2/Q4 |
| 2026-11-28 | A2-D frozen as PRIMARY candidate; A2-D + weekly rebalancing frozen as CHALLENGER; neither modified afterwards | L3 Q3/Q6 |
| 2026-11-28 | Maturity x pullback resilience recorded as a session-weighted finding only; vanishes under equal-trade weighting with controls | L3 inference |
| 2026-11-28 | Repository wuphase-quant-research approved; research node for mechanism discovery, native LEAN for validation | |
| 2026-11-28 | Validation categories: previously inspected periods with unseen policies; reserved markets with confirmed or uncertain exposure; prospective observations after freeze | holdouts/ |
| 2026-11-28 (Claude, per registered rule) | A2-D remains PRIMARY: the weekly challenger fails the fixed selection rule at matched ex-ante risk (W2 +0.29 pp/yr, t 1.06) | CTA-FINAL-PROTOCOL rule; for Bowen to confirm |
| 2026-11-28 (Claude, per protocol) | Entry representations E1-E4 archived; stage 2 of CTA-ENTRY-FORM-001 not run | stage 1 negative |
| 2026-11-28 (Claude) | Registered discovery sequence complete; no further discovery experiments added without a decision-log entry | CTA-FINAL-PROTOCOL |
