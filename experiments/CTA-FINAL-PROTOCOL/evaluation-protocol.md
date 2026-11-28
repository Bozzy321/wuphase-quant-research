# CTA final evaluation protocol (committed 2026-11-28, before any reserved data is opened)

Status: COMMITTED, NOT YET EXECUTED. Binding from the moment Bowen approves opening reserved data. Nothing below may be
changed after that point; any change before it gets a new commit and a decision-log entry.

## 1. What is evaluated
* Candidate: A2D-v1 exactly as frozen (strategies/cta/candidates/A2D-v1, main ck 207769312, wplib ck 133656336, cfg ck
  14036486). Selected under the rule fixed in CTA-FINAL-PROTOCOL/protocol.md; the weekly challenger failed that rule at
  matched ex-ante risk (CTA-WEEKLY-RISK-001) and is not eligible for selection on evaluation data.
* Reported alongside for information only, never for selection: A2D-WEEKLY-v1 (frozen), the corrected base C1, and the
  frozen reference B. Choosing between candidates on evaluation results is forbidden.
* Data: QuantConnect's own futures data only, no Object Store, no external files. Outputs are aggregate statistics; no
  raw market data is exported or committed.

## 2. Order of evaluation (each stage run once, results committed before the next stage starts)
Stage A. Reserved markets 6C 6S ZL ZM HO RB PL PA YM HE, discovery dates 2009-06 to 2022-12-31.
  * A2-D run as a standalone 10-market portfolio with identical code, risk target, sizing, buffer, cost model and
    execution. The only additions are per-market contract specifications (roll cycle, multiplier, tick, group) taken
    from exchange specifications, written and checksummed before the run, and the market list.
  * Reported separately for the "no known exposure" group (6C 6S HE) and the "uncertain exposure" group (ZL ZM HO RB PL
    PA YM), plus the combined 10.
  * The same run executes the corrected base on the same 10 markets for the A2-D minus base comparison.
Stage B. Time period 2023-01-01 to the latest QC data, the 20 discovery markets, labelled PREVIOUSLY INSPECTED PERIOD
  (CTA-BASE-001 and V0/V0.1 saw it; no A2-D or C1-family result has been computed on it). A2-D and base, same code, with
  the warm-up taken from data before 2023 as in normal operation.
Stage C. Prospective shadow record (holdouts/prospective-shadow/protocol.md), scored no earlier than 12 months after
  its start.

## 3. Measures (every stage)
CAGR, realised vol, Sharpe, max drawdown, worst day / 5 days / 21 days, CVaR1 and CVaR5, ex-ante held risk, costs,
yearly returns, yearly A2-D minus base differences with t across years, both halves of the period, per asset class
P&L, and the lifecycle check from CTA-LIFE-ATTR-002 (net P&L by holding band; continuation value beyond session 60).
Cost stress as in CTA-COST-STRESS-001: 2x slippage, 3x slippage, roll legs 3x.

## 4. Acceptance criteria (fixed now)
Stage A (primary test, 13 complete years):
  * PASS if all of: (a) A2-D minus base mean yearly difference > 0 on the combined 10 markets; (b) A2-D CAGR > 0 at 1x;
    (c) continuation value beyond session 60 > 0; (d) A2-D minus base > 0 under 2x slippage.
  * FAIL if A2-D minus base mean yearly difference < 0 with t <= -1, or A2-D CAGR <= 0 at 1x.
  * Otherwise INCONCLUSIVE.
  * The no-known-exposure group is reported but has too few markets for its own criterion; a sign disagreement with the
    combined result is recorded as a caveat.
Stage B (about four years, low power): reported with direction only. A2-D minus base > 0 is "consistent"; < 0 is
  "inconsistent". No t threshold. It cannot by itself overturn a Stage A PASS or rescue a FAIL.
Stress labels (both stages): "fragile" if A2-D CAGR <= 0 at 2x slippage; "cost-dominated" if <= 0 at 3x.

## 5. Interpretation and treatment of outcomes
* Stage A PASS (and Stage B consistent or inconclusive): A2-D proceeds to the prospective record as the programme's
  candidate. No parameter is changed.
* Stage A FAIL: A2-D is recorded as not validated. No re-tuning, no re-run on the reserved markets, no switch to the
  weekly challenger on the strength of its evaluation numbers. Any new idea starts a new discovery cycle whose only
  untouched validation is prospective data.
* Stage A INCONCLUSIVE: the prospective record decides; reserved data is not reused.
* Every stage's output is committed in full, including failures, before anything else is done.
* After evaluation, the reserved markets and 2023+ become inspected data for all future work and are classified as
  such in holdouts/CLASSIFICATION.md.
