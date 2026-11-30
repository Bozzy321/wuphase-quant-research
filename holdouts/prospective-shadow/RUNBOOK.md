# Prospective shadow record: runbook (operational from 2026-12-01)

What it is: a daily, append-only record of what the frozen strategies would hold, made from the latest QuantConnect data
before the next outcome is known. Simulation only: QC backtests, no broker, no orders, no live capital.

Strategies: A2D (frozen primary, the evaluated record), BASE (corrected base, diagnostic only), WEEKLY (archived weekly
challenger, diagnostic only). Diagnostic records are never selection alternatives.

Code: QC project 40209177 "WuPhase Shadow A2D-v1 (prospective record)" holds the shadow harness
(src/main_sh.py ck 212662339, src/wplib_sh.py ck 181627307). The shadow harness is the evaluation harness plus a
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
