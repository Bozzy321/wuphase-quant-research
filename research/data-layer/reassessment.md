# DI-001 Part 2: reassessment on the clean layer (2026-12-01, narrowed to decision-driving conclusions)

Scope cut by the 2026-12-01e reset: only conclusions that drive current decisions. ENTRY-001, HORIZON-001, MOVES-001 and
contract economics were not rerun; how they are exposed is in audit-results.md section 4. Part 3 (forecast magnitude) dropped.

| conclusion | verdict | numbers |
|---|---|---|
| CE monthly candidates' FX signals (CE-002, CE-003, shadow v3.1-CE) | unchanged | built by DATAFIX from the held quarterly contract, the same construction as wp_data; M6E M6B M6A also map to no serials in any QC mode |
| A2-D period performance (native backtests, shadow records) | unchanged | fills on real contracts, DATAFIX signals; no frozen or prospective record touched |
| A2-D research decomposition against the continuous series (results-A2D-ledger, residual reconciliation, contract economics "instrument difference") | qualified | measured against LTD Panama marks; the FX part (-2,896k of -3,836k, 2010-22) contains the stale-then-jump artefact and is not an execution cost until recomputed on wp_data |
| Trend returns weakened after 2010 (TSMOM month mean by period) | unchanged | +0.113 / +0.018 / +0.011 becomes +0.097 / +0.023 / +0.017; TS12m net SR 1.18 / 0.51 / 0.61 becomes 1.10 / 0.35 / 0.63 |
| Large trends scarcer in 2023-26 | unchanged | share of market-months with abs R12 >= 1: 42 / 41 / 27% becomes 39 / 39 / 27%; mean abs R12 1.02 / 0.99 / 0.74 becomes 0.95 / 0.95 / 0.74 |
| FX trend supply collapsed (abs R12 0.92 to 0.63; FX TSMOM +0.120 in 2010-15) | qualified | FX 2010-15 was inflated by DD-009: abs R12 1.32 / 0.92 / 0.63 becomes 0.97 / 0.83 / 0.63; FX TSMOM +0.120 / +0.053 / -0.033 becomes +0.038 / +0.053 / -0.018. FX was never a strong trend class in our data; the fall is smaller and gradual |
| Strong trends kept paying (abs R12 >= 1.5 bucket) | unchanged | +0.059 / +0.163 / +0.139 becomes +0.109 / +0.119 / +0.164 |
| Weak-trend months turned into losses (abs R12 < 0.5) | qualified, largely reversed for 2016-22 | +0.111 / -0.128 / -0.049 becomes +0.058 / -0.021 / -0.048: the 2016-22 loss was mostly a data artefact; only 2023-26 shows weak-trend losses |
| Same slope of next month on R12 in every period | qualified | +0.053 / +0.053 / +0.050 becomes +0.061 / +0.040 / +0.051 |
| Diversification fell (mean pairwise daily correlation rose) | qualified | 0.091 / 0.119 / 0.173 becomes 0.127 / 0.141 / 0.186: still rising, by 0.06 not 0.08; stale FX weeks had pushed 2010-17 correlation down |

Raw tables: outputs/reassess-trend-weakening.txt (original block reproduces research/history/trend-weakening/note.md exactly).
The original note is not edited; this file is its correction.

## Proposed log entries (for research/hypotheses/LOG.md; not edited here)
* DI-001 (2026-12-01): DD-008 cause found (DD-009: QC maps FX to dataless serial months under LTD, FDM and OI). Clean layer
  research/data-layer/wp_data.py = the DATAFIX contract chain; native harnesses with DATAFIX are unaffected. Research-node
  studies built on wp_load/cell7/eload carry FX artefacts to 2017 (6M, 6C later) and LTD thin-contract signals in metals,
  rates and grains (DD-010).
* Trend-weakening note (2026-11-30) qualified: decline and 2023-26 scarcity hold; FX's 2010-15 trend supply and the 2016-22
  weak-trend losses were largely artefacts; correlation rise 0.06 not 0.08. research/data-layer/reassessment.md.
