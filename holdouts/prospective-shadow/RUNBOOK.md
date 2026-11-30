# Prospective shadow record: runbook (operational from 2026-12-01)

What it is: a daily, append-only record of what the frozen strategies would hold, made from the latest QuantConnect data
before the next outcome is known. Simulation only: QC backtests, no broker, no orders, no live capital.

Strategies: A2D (frozen primary, the evaluated record), BASE (corrected base, diagnostic only), WEEKLY (archived weekly
challenger, diagnostic only). Diagnostic records are never selection alternatives.

Code: QC project 40209177 "WuPhase Shadow A2D-v1 (prospective record)" holds the shadow harness
(v2 from 2026-11-30: src/main_sh.py ck 212992778, src/wplib_sh.py ck 181956176; v1 kept as src/*_v1.py). The shadow harness is the evaluation harness plus a
reporting-only state record (OUT = 8) and is trade-identical to it. runner.js verifies both checksums before every run
and stops on a mismatch. Only wpcfg.py changes daily (strategy and end date).

Daily procedure (scheduled task, weekdays after the US close, Sydney time):
1. Open quantconnect.com in a new browser tab (signed in). Paste runner.js into the page; `await __SH.verify()`.
2. For A2D, then BASE, then WEEKLY: `await __SH.start(S)`; poll `await __SH.poll()` until complete; read every chunk
   with `__SH.chunk(i)`; join them and save with `python3 save_record.py <Sydney date> < chunks.txt`.
   If the backtest node is busy, wait and retry (up to 30 minutes); never stop other running backtests.
3. Commit records/<date>/ and push. Records are never edited or overwritten (save_record.py refuses).
4. A failure is recorded as records/<date>/FAILED-<strategy>.md with the reason; the gap stays visible.

Rules: read only the SH runtime statistics (state and today's equity); do not read or report performance statistics;
do not touch any other QC project; no ObjectStore; no live deployment. The record is not consulted for research or
for changing the candidate. Scoring follows evaluation-protocol.md (no earlier than 12 months after the first record).
Each daily run re-simulates history deterministically; the SH eq6 line lets later analysis check continuity between
consecutive records (a mismatch means a data revision and is reported, not repaired).

First operational record: the first date a record is saved by this procedure. Nothing before it is prospective, and
no earlier state is reconstructed.

## Harness versions
* v1 (main ck 212662339, wplib ck 181627307): used for the first record only (2026-11-30 A2D). Lifecycle fields empty
  because the end-of-run report ran after trade records were closed.
* v2 (main ck 212992778, wplib ck 181956176): lifecycle captured at decision time (established or young, age, progress in
  entry volatility units, side, A2-D stage). Verified trade-identical to v1 on 2026-11-30: same equity path for the last
  six decisions and the same positions and targets (QC backtest e175202785da5d95345f41939ef0b1ff vs 2331c3318eb9cc4b42fa27ff6a45ead5).
* Chunk size 850 characters (the 1,400 in the first draft exceeded what a browser call returns in one piece).
* Timestamps: "data through" is the time of the last QC bar used; "decision" is the strategy decision it reflects; recorded_utc
  is when the record was taken. A record always reflects the last completed US session before the run.
* Missed runs are not back-filled: a day without a record stays a gap (the next record shows the then-current state).
* From 2026-12-01: after saving, run `python3 holdouts/prospective-shadow/check_gaps.py` and commit records/LOG.md with
  the day's records. Integrity and scoring rules: INTEGRITY.md.

## Harness v3 and the H-SLOWFREQ-001 W2 arms (from 2026-11-30)
* M1 (12-month sign, monthly decisions, monthly hold with mandatory daily checks) and D1 (same signal, daily) are
  recorded daily as the registered prospective window W2 of H-SLOWFREQ-001. Diagnostic for A2-D; never a selection
  alternative to it.
* They run in a separate QC project 40216607 with shadow harness v3 (src/main_sh3.py ck 176875752, wplib unchanged
  ck 181956176). A2D, BASE and WEEKLY stay on project 40209177 with harness v2, untouched.
* Order each day: A2D, BASE, WEEKLY, M1, D1. runner.js verifies the files of the project each strategy uses.
