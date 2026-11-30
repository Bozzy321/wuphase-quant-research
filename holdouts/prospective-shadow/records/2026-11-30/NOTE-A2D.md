# Record note, 2026-11-30 A2D (first operational record; manual run of the scheduled procedure)
* Information available at the timestamp: QC data through 2026-11-27 14:45 (the last US session before the run);
  decision state as of the 2026-11-27 19:00 New York decision. Recorded 2026-11-30 03:07 UTC. No later information.
* Reporting defect found in this record (shadow harness v1): the "life" and "age" fields read "-" and 0 for every market
  because the end-of-run report executes after the strategy closes its trade records. "stage" can therefore be stale.
  Positions, targets, forecasts, volatility, prices, equity, margin, ex-ante risk and costs are correct. Trading is not
  affected. Fixed in shadow harness v2 (state captured at decision time), verified trade-identical before use.
* Base and weekly diagnostic records are not taken today (v2 harness first); diagnostics start with the next run.
* BASE and WEEKLY diagnostic records were taken the same day with shadow harness v2 (after the A2D record), so the
  first diagnostic records exist from 2026-11-30.
* Diagnostic observation (weekly, not a selection input): held positions sit far above daily targets in several
  established positions (ZT -135 vs -67, ZF -102 vs -44, ZC -147 vs -64, ZB -23 vs -11), and held ex-ante risk is 18.76%
  against the 10% target. This shows directly the uncontrolled exposure drift behind the weekly challenger's historical
  gain (CTA-WEEKLY-RISK-001), and supports keeping it archived.
