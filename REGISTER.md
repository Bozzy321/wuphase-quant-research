# Research register

Status: REGISTERED (protocol committed, not run) | RUN | ACCEPTED | NEGATIVE | INCONCLUSIVE | ARCHIVED | INVALID.
Results quoted are discovery period (2010-2022) unless stated.

## CTA programme
| ID | What | Status / verdict | Source (intake path) | QC |
|---|---|---|---|---|
| CTA-BASE-001 b8 | multi-speed CTA baseline (research notebook) | RUN; builds 1-7 superseded in place (sources lost); whole-period output printed (time-holdout exposure) | project doc claude/wuphase_cta_base_001.py (to migrate) | research notebook, ids not recorded |
| CTA-BASE-002 V0/V0.1 | native LEAN validation pilot 2009-2025 | RUN; ran through 2025 (time-holdout exposure); roll-to-expiry measure broken (replaced in V1) | cta002/main.py | 0d4f3d03, 1b22c2f5 |
| CTA-BASE-002 V1 B | frozen reference (EWMA com 60) | ACCEPTED as frozen B: CAGR 3.33%, Sharpe 0.32, maxDD -23.6%, final 15,606,925 | cta002/v1/main.py ck 99940976 | b2ce5d5a |
| CTA-BASE-002 V1 S/SA/H | multi-horizon risk engine | NEGATIVE (R1 rejected; R2 inconclusive, leaning worse) | cta002/v1/main.py (VARIANT) | ca01e2a2, b34e06ce, 24c1fbe6 |
| V1-D, V1-D2 | PATH-A anatomy, ATTRIBUTION, execution, data check | RUN; V1-D slippage measure wrong (abs), superseded by D2 | cta002/v1d/main.py, main2.py ck 156210554 | f6cc4e15, 28e04a59 |
| CTA-SPEED | single horizons S20 S60 S130 S260 vs blend | RUN: blend best; S20 worse in both halves; all speeds ~-0.4%/yr ex 2020/2022 | main2.py with SIGNAL | 9c0691ed, 0e21430d, c1bcbd4b, 52a7e1a0 |
| C1 | DATAFIX, BUFFIX corrections | ACCEPTED (corrected base 15,853,016) | cta003/c1*.py | 27b14ce5, 1a260892, 06ae61eb, 60ff563a |
| L1 | lifecycle measurement | RUN (first output partly lost to key cap) | cta003/l1.py | 68630984, 1c7936c5, a4ba3e1f |
| L2 measurement M1-M5, M9 | entry study, lifecycle attribution, exits, interaction, mature winners, cohort | RUN | cta003/main_l2.py, wplib.py, wpcfg.py | 4184e1f5, 966218cf, 7fbf89a4; fe945719 INVALID |
| L2 policy arms | A1a A1b A2D A2S A2DS A3 (+0.5/2) | A2D ACCEPTED as candidate; others ARCHIVED | same, cfg POLICY/LVL | see infrastructure/qc_backtests_register.tsv |
| L3 | entry x management 2x2, weekly rebalancing, A2-D attribution, controlled interaction | RUN; Q05 ARCHIVED; weekly promising, mechanism unexplained | cta003/main_l3.py ck 207769312, wplib3.py ck 133656336, wpcfg3.py | 4ae75d7c ... 08f71933 |
| CTA-LIFE-ATTR-002 | incremental lifecycle attribution, medium-exit counterfactual | RUN: A2-D adds most in 61-130 and 131+ bands; continuation beyond session 60 +6.88M (t 1.22), weekly +10.39M (t 1.30) | experiments/CTA-LIFE-ATTR-002 | LA, LW |
| CTA-RESIZE-001 | value of established-position resizes; weekly gap P&L | RUN: reductions not followed by mean reversion; total resize value negative (rounding residual largest); weekly gain from holding more than target | experiments/CTA-RESIZE-001 | RA-RD |
| CTA-WEEKLY-RISK-001 | weekly at comparable ex-ante risk; weekday robustness | RUN: weekday-robust (+1.0 to +1.8 pp/yr) but at matched ex-ante risk +0.29 pp/yr, t 1.06; challenger does not meet the selection rule | experiments/CTA-WEEKLY-RISK-001 | W0-W6 |
| CTA-COST-STRESS-001 | 2x, 3x slippage, roll legs 3x | RUN: A2-D minus base +1.5 to +1.7 pp/yr, t >= 3.4 in all scenarios; base near zero at 3x; weekly has the smallest cost drag | experiments/CTA-COST-STRESS-001 | CB*, CD*, CW* |
| CTA-ENTRY-FORM-001 stage 1 | E1-E4 entry representations vs E0 and same-year null (EXPLORATORY) | NEGATIVE: no timing value for any representation; E4 timing worse than random (t -4.2 to -5.3); stage 2 not run | experiments/CTA-ENTRY-FORM-001 | EF1 |
| A2D-v1 EVAL Stage A | reserved markets 2009-2022, A2-D vs corrected base | PASS under registered criteria, labelled FRAGILE and COST-DOMINATED: +0.52 pp/yr (t 0.56), A2-D CAGR 1.03%, -0.00% at 2x; no-known-exposure group sign disagrees | validation/A2D-v1-EVAL | AD*, AB* |
| A2D-v1 EVAL Stage B | 20 markets 2023-01 to 2026-10 (previously inspected) | CONSISTENT (A2-D minus base +0.50 pp/yr); both lose (A2-D -5.34%, base -5.84%); loss is gross, broad across rates, FX, energy | validation/A2D-v1-EVAL | BD*, BB* |

## Equity / WuPhase programme (to migrate from the Claude project and QC projects)
STATE-001 (closed failed), RD-001, ENGINE v1-v3, Strategy v1 and controls, REC15 findings, OBS-001, TEST-001,
LIFE-001 architecture rev2-3.3, b0-A to b0-E, BUILD1, reconciliations, C-001, M-001 v1.0/v1.1 (waiting for a research
node), UNI-002, PATH-A (CYP-CONTROL). CYP-AS-RUN reference: project 36133827, backtest 6a217dae... (read only).

## Missing or incomplete records
* CTA-BASE-001 builds 1-7 source and all notebook outputs (replaced in place).
* CYP-AS-RUN: original diagnostics.py bytes, project settings, order-event stream (see S0 manifest).
* R13 futures test: ran, result never recorded.
* 85-page research-history document and thesis summary (delivered in another chat; not accessible here).
* CTA-BASE-002 per-trade exports were never saved; runtime statistics and QC orders are the record.
* In-browser derived sources for L1 parts 1/2 (output filter edits) and per-arm cfg files: reproducible from the
  committed templates plus the recorded settings; regeneration must be verified by checksum before being called
  identical.

## Tactical and discretionary (added 2026-12-01)
| ID | What | Status / verdict | Source (intake path) | QC |
|---|---|---|---|---|
| JP225 discretionary reconstruction (Nov 2026) | Bowen's 63 to 65 logged JP225 entries vs matched pool entries; frozen score H3c and rules H4, H6 on Dukascopy and his minute bars | REVIEWED read-only 2026-12-01: systematic surrogates all failed their own tests; his entries hit -0.5 ATR first more often (faded in holdout) and then reached +1 ATR more often (49% vs 28%, held in both halves); giveback and his actual P&L not measured; control matched on 3 features only | research/tactical/JP225-review.md; only surviving record is Colab notebook Untitled14.ipynb in Bowen's Drive. MISSING: the code packages, FROZEN_RULES.md, trade logs and written conclusions (local or Colab session files, not in Drive or the repo) | none (Colab). EXCLUDED from the systematic programme by mandate 2026-12-01c: no further reconstruction, replication or backtesting; must not influence hypotheses, construction or validation |
