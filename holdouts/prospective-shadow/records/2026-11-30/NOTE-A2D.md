# Record note, 2026-11-30 A2D (first operational record; manual run of the scheduled procedure)
* Information available at the timestamp: QC data through 2026-11-27 14:45 (the last US session before the run);
  decision state as of the 2026-11-27 19:00 New York decision. Recorded 2026-11-30 03:07 UTC. No later information.
* Reporting defect found in this record (shadow harness v1): the "life" and "age" fields read "-" and 0 for every market
  because the end-of-run report executes after the strategy closes its trade records. "stage" can therefore be stale.
  Positions, targets, forecasts, volatility, prices, equity, margin, ex-ante risk and costs are correct. Trading is not
  affected. Fixed in shadow harness v2 (state captured at decision time), verified trade-identical before use.
* Base and weekly diagnostic records are not taken today (v2 harness first); diagnostics start with the next run.
