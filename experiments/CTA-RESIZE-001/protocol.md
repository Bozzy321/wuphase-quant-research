# CTA-RESIZE-001 (confirmatory measurement) registered 2026-11-28 before any run
Question: why does daily discretionary resizing of established positions lower gross P&L relative to weekly?

## Part A: every executed resize (measurement copy of the FROZEN A2-D daily candidate and of the corrected base)
Event: an executed order in an established position (graduated, persistent) that keeps the sign and changes size;
opens, closes, reversals, mandatory exits and rolls are excluded and counted separately.
Recorded at the decision: market, date, position sign s, q before and after, the previous executed target state for
that market (t0) and today's (t). Origin: log decomposition of the target change
ln(n_t / n_t0) = ln(Fmag_t / Fmag_t0) [forecast / policy magnitude] + ln(sigma_t0 / sigma_t) [volatility]
 + ln(IDM_t / IDM_t0) [diversification] + ln(equity_t / equity_t0) [capital] + ln(alloc_t / alloc_t0) [class allocation]
 + ln(capratio_t / capratio_t0) [notional cap]; rounding and buffer = executed change minus target change.
The origin of an event is the component with the largest absolute contribution; shares are also reported.
Outcomes (point in time, daily price sigma at the decision as the unit): directional move s (P_t+h - P_t) / sigma_t for
h = 1, 3, 5, 10, 21 sessions, separately for increases and decreases. Change value against retaining the previous
exposure: (q_after - q_before) x multiplier x (P_t+h - P_t) minus the change's own cost (2 ticks + measured fee per
contract), summed by origin, direction and horizon.
Null and controls: (i) the same forward moves for established-position sessions with no executed change; (ii) matched
controls: same market and year, established, no change, prior 5-session directional return within 0.25 sigma of the
event's. Mean reversion is supported only if decreases are followed by moves in the position's direction beyond the
matched control (and increases by moves against it).
Inference: yearly means, t across years; events weighted equally and also by |delta q| dollars.

## Part B: paired portfolio attribution, daily against weekly (measurement copy of the FROZEN weekly challenger)
Each session the weekly copy also computes the daily target it skipped. Exposure gap = held - daily target (contracts)
for established positions. Gap P&L = gap x multiplier x next price change (common price path). Split by sign of the
gap relative to the position: weekly holds MORE than daily (daily would have reduced) or LESS (daily would have
restored). Also: average gross exposure and ex-ante portfolio risk ratio weekly / daily-target, and cost difference.
Reconciliation of the run-level difference (separately for base-weekly vs base and A2-D-weekly vs A2-D): gross
difference = gap P&L (exposure effect) + residual (path, compounding, portfolio interactions); net = gross - costs.
Final equity of each measurement copy must equal its frozen or recorded run, else invalid.
