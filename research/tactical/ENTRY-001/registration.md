# ENTRY-001 registration: entry value against matched controls (written 2026-12-01 before any event outcome)

Mandate 2026-12-01b, Bowen's entry note. Research node (QC project 40208954, R2-8), QC data only, simulation only.
Exploratory in the sense that every QC historical window for these markets has been inspected by earlier studies; but
no outcome of any event below has been computed before this file was committed, and no parameter below will be
changed after outcomes are seen. A degenerate definition (too few events) is reported as it is, not repaired.

Question. Separate ENTRY value from DIRECTION value: does committing at a given setup beat committing at a random
time in the same directional environment, in the same market and year, in the same direction?

## Data
* 20 markets: ES NQ RTY NKD ZT ZF ZN ZB 6E 6J 6B 6A GC SI HG CL NG ZW ZC ZS. QC continuous futures, same mapping as
  research/node2/wp_load.py (BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY, front contract), daily OHLC, history requested
  from 2008-01-01 to 2026-11-01 (whatever QC returns). Events dated 2010-01-01 to 2026-10-30 where all inputs exist.
* Hourly subset (fixed now, not chosen from results): ES NQ NKD ZN ZB 6E 6J GC CL ZC, hourly OHLC, same mapping,
  2010-2026, if QC hourly futures history loads in reasonable time (stated in results if not).
* Tick size = QC minimum price variation of the continuous symbol.

## Basic series (per market, Panama closes C, highs H, lows L, opens O)
* sd_t = sqrt(EWMA, alpha 1/61, of squared close changes) known at the close of t (as in wp_load). r_t = (C_t - C_{t-1}) / sd_{t-1}.
* TR_t = max(H_t, C_{t-1}) - min(L_t, C_{t-1}); ATRn_t = simple mean of TR over the n sessions ending at t.
* Z20_t = (r_{t-19} + ... + r_t) / sqrt(20). T12_t = sign(C_t - C_{t-252}). T60_t = sign(C_t - C_{t-60}).
* Volatility tercile V_t: percentile rank of sd_t within the trailing 252 sessions of sd (including t); V = 1 if rank
  < 1/3, 2 if < 2/3, else 3.

## Events (event bar = day t; one definition each; round numbers; refractory 10 sessions per market, type, direction)
* PB pullback within an established trend. d = T12_t, and sign(C_{t-5} - C_{t-65}) = d (60-session trend as of the
  start of the pullback). Condition: d x (C_t - C_{t-5}) / sd_t <= -2. Onset: condition true at t and false at t-1.
  Direction d (long = pullback in an uptrend, short = rally in a downtrend).
* BO range breakout. Long: C_t > max(H_{t-50..t-1}); short: C_t < min(L_{t-50..t-1}). Direction of the break.
* CX volatility compression then expansion. ATR20_{t-1} / ATR250_{t-1} <= 0.75 and TR_t >= 2 x ATR20_{t-1}.
  Direction sign(C_t - C_{t-1}).
* FB failed breakout. A BO long at some b in t-5..t-1 with level_b = max(H_{b-50..b-1}) and C_t < level_b (closed back
  inside): direction short (fade). Mirror: a BO short at b and C_t > min(L_{b-50..b-1}): direction long. Event = first
  such t after the breakout.
* LR liquidation reversal. Set-up day s: r_{s-2} + r_{s-1} + r_s <= -3 and max(TR_{s-2..s}) >= 2 x ATR20_{s-3}
  (onset: first day the set-up holds). Event = first t in s+1..s+5 with C_t > C_{t-1}: direction long. Mirror (blow-off
  reversal): sum >= +3 with the same range condition, first down close in s+1..s+5: direction short.
* AR accelerating repricing. Long: Z20_t - Z20_{t-5} >= 2 and Z20_t >= 1. Short: Z20_t - Z20_{t-5} <= -2 and Z20_t <= -1.
  Onset: condition true at t and false at t-1.

## Outcomes (direction d, vol unit u = sd_t at the event bar, entry = open of bar t+1, executable)
* Daily horizons h = 1, 5, 20, 60 sessions: forward return F_h = d x (C_{t+h} - O_{t+1}) / u (h = 1 is the close of the
  entry bar). MFE_h = best favourable excursion from the entry using highs/lows of bars t+1..t+h; MAE_h = worst adverse.
* Time to first +1 vol unit: first bar k in 1..60 whose high (long) or low (short) reaches entry + d x u; reported as
  the share reached within 1, 5, 20, 60 bars and the median among those reached.
* Continuation vs reversal: P(F_h > 0); and P(+1u touched before -1u within 60 bars) (both in the same bar counts 0.5,
  neither counts as missing).
* Hourly horizons (hourly subset): entry = open of the first hourly bar ending after the event daily bar's end time;
  1 h = close of that bar, 4 h = close of the 4th hourly bar (bars, not clock hours); MFE and MAE from those bars.
* Cost: 1 tick slippage plus half of a 1-tick spread = 1.5 ticks per side, 3 ticks round trip, in vol units
  (3 x tick / u), subtracted from every F_h (events and controls alike); 1.5 ticks subtracted from MFE and MAE.

## Controls (the crux)
For each event (market m, date t, direction d): eligible control dates t' are dates of the same market and calendar
year with T12_{t'} = T12_t, V_{t'} = V_t, all inputs available, and no event of the same type and direction in that
market within 5 sessions either side. Draw K = 20 without replacement (fewer if fewer eligible; event dropped and counted
if none), numpy seed 20261201, control direction = d, entry and outcomes exactly as for events.
* Entry value per event = event outcome minus the mean of its controls' outcomes, per horizon and metric.
* Baseline "always in trend direction": every eligible market-day, direction T12_t, same outcomes.
* Inference: mean entry value with a 95% interval from a block bootstrap that resamples calendar months of event dates
  (2,000 replicates, seed 20261201); a t statistic with standard errors clustered by event date (many markets share
  dates). Reported for all events and by period (event date 2010-16, 2017-22, 2023-26), long and short separately, by
  asset class. Persistence = interval excluding zero in a period. A 3-month block interval is shown for 20 and 60
  sessions as a sensitivity (overlapping outcomes).

## Permission, not obligation (fixed window W = 20 sessions)
Flip event: T12_t != T12_{t-1}, T12_t != 0, and no other flip in t-20..t-1 in that market. New direction d = T12_t.
* Immediate: enter at O_{t+1} in direction d.
* Wait for setup X (each of PB, BO, CX, FB, LR, AR in direction d, and ANY = the first of them): enter at the open after
  the first X event with date in t..t+20; if none occurs, no position (return 0, the opportunity cost is counted).
* Common exit at the close of t+60 and, separately, t+120. Returns in vol units of sd_t, net of round-trip cost.
* Reported: mean (wait minus immediate) with month-block interval; share of flips where X occurred; for flips without X,
  what the immediate entry earned (cost of waiting for a setup that never came).

## Task 2: our own entries (stated before running)
Episodes from research/node2/mvm.py ledger(), unchanged: A2-D = BD2 (project 40112505, backtest
76eab85bc8554c0d0298fba1cfc7f102, USD 10M) and CE-M1-R0 (project 40220870, backtest 522d33a0e8bfdc14297edefce91b834a,
USD 1M). Each episode entry is an "event" at its decision date d0 in its direction s; the same matched controls and
outcomes (entry at the next open) give its timing value at 1, 5, 20, 60 sessions, by strategy, side and period.
Loss attribution for closed losing episodes that never became meaningfully favourable (MFE < 1R on the ledger's marks),
holding length k = sessions from d0 to d1, capped at 60, at least 1; e_k = event forward return over k, c_k = mean of the
matched controls over k; first matching rule wins:
1. execution: the ledger's mark P&L of the episode (close-to-close marks of the actual position path) >= 0 while the fill
   P&L < 0 (loss created by fills, roll spreads or fees);
2. direction: c_k <= 0 (random timing in that direction and environment also lost over the holding period);
3. timing: c_k > 0 and e_k < c_k (environment right, our entry worse than random timing);
4. sizing: e_k >= c_k > 0 and the episode was resized to at least 2 x its entry size;
5. management: e_k >= c_k > 0 otherwise (the market moved our way from entry to exit but the position path lost).
Dollar losses and counts per category, by strategy, side and period.

## Post-registration addition 1 (2026-12-01, after the coordinator's JP225 note, before any outcome was computed)
Not part of the original registration; no registered definition changes. One extra measurement, reported ONLY for the
PB and LR events (both directions) against the same matched controls: N05 = P(-0.5 vol unit touched before +0.5 vol
unit), both in the same bar counts 0.5; R1A = P(+1 vol unit reached in a bar strictly after the bar that first touched
-0.5 vol unit), conditional on -0.5 being touched; and the unconditional joint share. Daily bars: within 60 bars of
entry. Hourly subset (ES NQ NKD ZN ZB 6E 6J GC CL ZC): within 24 hourly bars of the hourly entry. Units and entry as in
the registration (vol unit = event-date daily sigma).

## Amendment 2 (2026-12-01, found on synthetic data BEFORE any real-market outcome was computed): control construction
A null check of the registered control design on martingale surrogates (random walks, where no entry can have value)
showed that it manufactures entry value of the same order as the effects we are looking for:
* Same-calendar-year controls use future information. A control date earlier in the year than the event has a forward
  window that runs into the event's own set-up (the rise into a breakout, the drop into a pullback); and years with many
  events in one direction are years that moved that way. On random walks, same-year controls (even pooled) gave entry
  values of about -2 vol units for BO and +1.7 for FB at 60 sessions.
* Averaging each event's own K controls separately is a ratio estimator whose denominator depends on the future path:
  if price falls after a control date, later dates lose their 12m sign match, so the falling dates get more weight. On
  random walks this gave about +1.3 vol units at 60 sessions for PB.
Correction (the minimum change that removes both, no parameter chosen from outcomes):
* Controls for an event at t are ALL dates t' in t+6 .. t+252 (the year after the event) in the same market with the
  same 12m sign and volatility tercile at t' as the event had at t, excluding event days of the same type and direction
  and the 5 sessions after them (past-only exclusion; the "5 sessions either side" rule looked ahead).
* Controls are pooled: entry value of a group = mean event outcome minus (sum of all control outcomes / number of control
  outcomes) over the group's events. Every control's weight is then known at its own date. K = 20 random draws are
  replaced by all eligible dates (the exact form of the inverse-probability weighting that K draws would need).
* The month-block bootstrap resamples event months together with their controls; it nests dates in months, so it also
  clusters by date. A separate date-clustered t is replaced by z = estimate / bootstrap standard deviation.
* Calibration: calib/e1_null_calib.py runs the full machinery on 10 martingale surrogates (Student t(4), GARCH-type
  volatility); calib/null-calibration.txt. Bias of forward-return entry value is within about +-0.1 (F20) and +-0.25 (F60)
  for every event with n above 900; the conditional R1A measure has a bias of about +1 to +2 points (about +6 for AR).
  Results are read against this table.
* Task 2: timing value of our entries uses the same forward-window pooled controls. For the per-episode loss attribution,
  c_k = mean outcome over k sessions of ALL valid days in the same market, direction, 12m sign, vol tercile and period
  (2010-16, 2017-22, 2023-26), a large pool with negligible ratio bias, instead of the episode's own K controls.
