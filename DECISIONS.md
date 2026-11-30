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
| 2026-11-30 | A2D-v1 CONFIRMED as primary candidate under the pre-registered selection rule; weekly challenger stays frozen and archived (higher historical return does not override the matched ex-ante risk requirement) | mandate 2026-11-30 s2; confirms 2026-11-28 rule decision |
| 2026-11-30 | A2-D attribution: gain is additional gross profitability from continued directional participation through temporary disagreement between the blend and the slow components, concentrated in later medium-term and extended stages; attributed to persistent directional management AND exposure retention (0.5 floor), not direction alone | CTA-LIFE-ATTR-002, L2/L3 |
| 2026-11-30 | Weekly: "daily resizing chases reversals" is NOT supported as the principal mechanism; evidence points to greater exposure maintained in established favourable trends. Recorded as new hypothesis H-AEP-001 asymmetric exposure persistence, separate from the frozen A2-D evaluation; not permission to raise leverage or pyramid | CTA-RESIZE-001, CTA-WEEKLY-RISK-001 |
| 2026-11-30 | Entry representations E1-E4 archived as negative results for their specific implementations only; no stage 2; not a claim that entry timing is worthless (benchmark is retrospective, direction-conditioned, not executable) | CTA-ENTRY-FORM-001 |
| 2026-11-30 | Maturity x pullback: concentrated in long-lived trends, not a general property of trade maturity; the original interpretation is withdrawn as a confirmed mechanism. A2-D policy performance and its explanation are separate questions | supersedes the 2026-11-28 framing |
| 2026-11-30 | Execution: A2-D keeps its edge over the corrected base under all tested cost stresses but absolute profitability is execution-sensitive; beating a weak benchmark does not justify capital. Execution quality, capital efficiency, collateral, concentration and implementation are standing priorities; contract-rounding findings preserved (relevant to small portfolios) | CTA-COST-STRESS-001, CTA-RESIZE-001 |
| 2026-11-30 | Frozen evaluation of A2D-v1 APPROVED under the committed protocol after procedural preflight; discovery closed for this candidate only, not for the programme. Three streams: A frozen evaluation, B exploratory market research, C new strategy development | mandate 2026-11-30 s3, s5 |
| 2026-11-30 | Stage A and B accepted as reported; Stage B CONSISTENT under the exact protocol (sign of A2-D minus base at 1x); the interim 'inconsistent across costs' wording withdrawn | stage-B-results.md |
| 2026-11-30 | Do not deploy capital to A2-D: improvement over a weak baseline, not a viable absolute strategy. A2D-v1 frozen benchmark, prospective record continues | mandate 2026-11-30 (post-evaluation) |
| 2026-11-30 | Active research redirected to new mechanisms, portfolio architecture, horizons, long/short asymmetry, implementation efficiency (Streams B and C) | mandates 2026-11-30 (expanded horizon; post-evaluation) |
