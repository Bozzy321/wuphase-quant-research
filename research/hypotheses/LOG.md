# Hypothesis breadth log (all streams; kept so research-selection and multiple-testing risk stay visible)
Status: OPEN | EXPLORING | REGISTERED | TESTED-POSITIVE | TESTED-NEGATIVE | ARCHIVED | RETHINK.
Origin: discovered (exploratory) vs independently tested is always stated.

| ID | Hypothesis | Origin | Status | Record |
|---|---|---|---|---|
| H-CTA-SPEED | single horizon beats the blend | discovery | TESTED-NEGATIVE | REGISTER CTA-SPEED |
| H-RISK-ENGINE | multi-horizon / adverse sigma / HAR risk estimator | discovery | TESTED-NEGATIVE | CTA-BASE-002 V1 |
| H-PROBATION | probation entry management (A1a, A1b) | discovery | ARCHIVED | L2 |
| H-SIZING | lifecycle sizing (A2-S, A2-DS, A3) | discovery | ARCHIVED | L2 |
| H-A2D | persistent directional management with exposure floor | discovery | TESTED-POSITIVE in discovery; frozen for evaluation | L2, L3, LIFE-ATTR-002 |
| H-Q05 | 0.5 entry qualification | discovery | TESTED-NEGATIVE | L3 Q2/Q4 |
| H-WEEKLY | weekly resizing of established positions | discovery | TESTED: fails matched ex-ante risk | WEEKLY-RISK-001 |
| H-RESIZE-REVERT | daily resizes chase moves that reverse | discovery | TESTED-NEGATIVE | RESIZE-001 |
| H-MATURITY-PB | maturity improves pullback resilience | discovery | RETHINK: concentrated in long-lived trends | L3 inference |
| H-ENTRY-E1..E4 | breakout60, emerging TSMOM60, EMA16x64, recovery in trend add timing value | exploratory | TESTED-NEGATIVE (implementations only) | ENTRY-FORM-001 |
| H-AEP-001 | asymmetric exposure persistence: reductions need different evidence than additions, at comparable ex-ante risk | discovered from WEEKLY/RESIZE | RETHINK: SB-001 blend weakening uninformative; SB-002 in risk units the benefit is turnover (a symmetric buffer does as well), not continuation | research/cta/SB-001, SB-002 |
| H-GRAN-001 | contract granularity creates turnover and blocks diversification, worse at small capital | discovered from RESIZE rounding residual | EXPLORING: SB-001 A3 shows the design is not executable below ~$5-10M with standard contracts | research/cta/SB-001-exploration |
| H-OPP-001 | trend opportunity population independent of current trades; remaining opportunity differs from distance travelled | mandate s7/s8 | EXPLORING: SB-001 A2 mid-trend (4-8 U, 61-260 sessions) richest, very extended trends poor (one look) | research/cta/SB-001-exploration |
| H-VOLLAG-001 | the weekly gain is a volatility-scaling lag (held contracts not cut as volatility falls in established trends) | discovered from SB-002 vs WEEKLY | ARCHIVED: SB-003 single-market sim shows no effect (DW vs DD +0.13, t 0.5) | research/cta/SB-002-exposure-persistence |
| H-BUFFER-001 | a simple symmetric trading buffer captures most cost benefit of persistence rules | SB-002 | OPEN | research/cta/SB-002-exposure-persistence |
| H-PORTLAYER-001 | the weekly gain comes from not re-scaling established positions for daily portfolio-level (IDM, correlation) changes | SB-003, RK-001 | NOT SUPPORTED: IDM-origin changes 278 events, -0.07M; gain is delayed forecast and rounding cuts | research/cta/SB-003-vol-lag |
| H-SLOWFREQ-001 | slow trend signals with infrequent decisions (12-month momentum, monthly) dominate net of costs and held up in 2023-26 | SB-005; LEAN W1 2008-09 | W1 formal SUPPORT on the registered rule (M1 -0.32% vs D1 -0.99%, t 0.13; 28% fewer contracts); not superior to A2-D (+13.96%) on unseen data; W2 prospective pending | research/cta/SB-005 |
| H-FAST-STANDALONE | 5-20 session trend sleeves as standalone strategies | SB-005 | ARCHIVED (negative net of costs throughout) | research/cta/SB-005 |
| H-SLEEVES-001 | independent horizon sleeves beat the netted blend | SB-005 | ARCHIVED as such (identical in risk units); allocation-across-horizons kept as Stream C idea | research/cta/SB-005 |
| H-LONGSHORT-001 | longs and shorts differ systematically | SB-005 | RETHINK: asymmetry follows class drift; study by class and environment | research/cta/SB-005 |
| H-FILLS-001 | QC fills of the CTA harness are valid and costs are as reported | SB-007 | SUPPORTED with DD-007 (bad quote opens in thin contracts) | research/cta/SB-007-fill-audit |
| H-EXEC-LAG | the next-session-open fill (decision 19:00, fill at the next daily bar quote open) changes returns materially | SB-007, EX-001 | NOT SUPPORTED on 64 orders (ordinary orders: median -1 tick, mean +1.9 bp vs first post-decision quote); roll orders worse; sensitivity carried into H-SLOWFREQ | research/cta/SB-007-fill-audit |
| H-EXEC-CHRONO | harness fills use prices from before order submission | EX-001 | REJECTED: all 64 sampled fills use the next regular-session open, 14.5 h after the decision (median); valid but delayed | research/cta/EX-001-execution-chronology |
| H-EFFICIENCY-001 | trend continuation is concentrated in efficient (straight-line) moves; filtering entries on path efficiency cuts failed young trades | SB-006, SB-006b | ARCHIVED (2026-11-30): unsupported in the tested risk-normalised form; efficiency duplicates volatility-adjusted move size (residual t 0.3 and -1.5 at 2,056 A2-D entries). No threshold rescue. Note: "failed" there meant closed within 20 sessions, not a loss | research/cta/SB-006-trend-nature |
| H-LIQUIDATION-001 | sharp down moves in positive-premium assets (equity, metals) reverse at the medium horizon and should not be shorted | SB-006 | OPEN (exploratory) | research/cta/SB-006-trend-nature |
| H-DISAGREE-001 | A2-D entries that oppose the recent 20/60-session move fail more often (causal role of directional disagreement) | SB-006b (frequency only: about half of entries oppose the recent move) | OPEN: studied through H-FASTSLOW-001 |  research/cta/SB-008-fast-slow |
| H-FASTSLOW-001 | fast/slow disagreement states carry distinct slow-direction value | SB-008 | ARCHIVED 2026-11-30: unsupported beyond prior drift (all four states near zero 2010-26); no all-horizons-agree rule, no threshold rescue | research/cta/SB-008-fast-slow |
| H-DRIFT-001 | the up/down asymmetry of slow trends is mostly prior structural drift | SB-008 | SUPPORTED (exploratory; drift from non-overlapping prior window) | research/cta/SB-008-fast-slow |
| H-BEARREV-001 | 2023-26 damage came from established downtrends reversing (bear aligned R60 beyond drift -0.375, t -3.9 vs +0.168 in 2010-22); exhaustion identifiable point in time | SB-008 | PARTLY SHOWN (SB-009): 2023-26 short losses came from missing long-held short winners, not faster-failing shorts; per-trade state tagging pending | research/cta/SB-008-fast-slow |
| H-PAYOFF-001 | probe and scale: smaller initial risk, add as the trend proves itself, uncapped winners, lowers attempt cost without losing the tail | SB-009 | OPEN (research-node simulation first, fixed 1/3 and 2/3 fractions) | research/cta/SB-009-a2d-payoff |
| H-PAYOFF-002 | attempt budget after failed same-direction attempts cuts whipsaw cost | SB-009 | OPEN | research/cta/SB-009-a2d-payoff |
| H-ASYM-001 | longs and shorts should have different jobs (growth vs protection); an 80/20 or conditional-protection design compounds better than symmetric or simply lower exposure | AS-001 | REGISTERED (stage 1 research node) | experiments/AS-001-asymmetric-architecture |
| H-RECYCLE-001 | partial profit-taking with a retained core, or trailing reduction, improves compounding without losing the winner tail | AS-001 | REGISTERED (stage 1) | experiments/AS-001-asymmetric-architecture |
