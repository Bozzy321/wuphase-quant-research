# ENTRY-001 results: entry value against matched controls (2026-12-01)

Registration: registration.md (committed 93bf26f before any outcome), post-registration addition 1 (145c83b) and
amendment 2 (25ed965), both committed before any real-market outcome was computed. Code e1_core.py, e1_rep.py,
e1_perm.py, e1_hour.py at 8242110, run unchanged on the research node (QC project 40208954, notebook entry001.ipynb,
fresh kernel). Raw result tables: outputs/. QC data only, simulation only, no Object Store, no optimiser.

## What was measured, in one paragraph
Six setups were defined once, with round numbers, on daily bars of 20 futures (2010 to 2026-10): pullback in an
established trend (PB), 50-session range breakout (BO), volatility compression then expansion (CX), failed breakout
faded (FB), liquidation reversal (LR; the short version is the blow-off reversal) and accelerating repricing (AR).
Each event is entered at the next open (executable) and scored in units of the event-date daily volatility, net of 3
ticks round trip. Each event is compared with random entries in the same market, same direction, same sign of the
12-month move and same volatility tercile. Entry value (EV) = event outcome minus control outcome. 11,139 events
(AR is sparse, about 160 per side; the others 470 to 1,600), about 75 controls per event.

## A methodological result first (amendment 2)
The registered control design (same calendar year, K = 20 per event, averaged per event) manufactures entry value
on random walks. Same-year controls look ahead: control dates before an event have forward windows that run into the
event's own set-up, and years with many events of one direction are years that moved that way. On martingale
surrogates this gave about -2 vol units at 60 sessions for breakouts and +1.7 for failed-breakout fades: breakouts would
have "looked terrible" and fades "looked great" for purely mechanical reasons. Per-event averaging of controls whose
eligibility depends on the later path added about +1.3 for pullbacks. The corrected design (controls from the 252
sessions after the event, chosen with information known at the control date, pooled across events) has forward-return
bias within about +-0.1 vol units at 20 sessions and +-0.25 at 60 sessions on 10 martingale surrogates
(calib/null-calibration.txt). This matters beyond this study: CTA-ENTRY-FORM-001's same-year null and any future
"same year" control has the same look-ahead.

## Data facts that shape the reading
* QC's futures bars here are regular-hours bars (extended hours off): daily bars run from the regular open to 17:00 New
  York, and the hourly subset has about 8 bars a day. The entry is the next regular-session open, so the overnight
  session is skipped, and for NKD the Japanese session is not in the data at all (outputs/o_e1chk.txt). Hourly and
  daily entries are the same price.
* RTY starts 2017-07. Costs are large in vol units for ZT (3 ticks is about 0.2 daily vol), which is most of why the
  1-session baseline is negative.

## Baseline: being on the side of the 12-month trend
Always entering in the direction of the 12-month sign: F1 -0.06, F5 +0.00, F20 +0.23, F60 +0.72 vol units (2010-16
+0.84, 2017-22 +0.79, 2023-26 +0.40 at 60 sessions). The environment, not the entry, is where the value sits; it has
roughly halved in 2023-26 at 60 sessions.

## Daily entry value (vol units; month-block 95% interval; * excludes zero). Full tables: outputs/o_e1rep.txt
| event | n | EV 1d | EV 5d | EV 20d | EV 60d | periods with an interval excluding 0 (any horizon) |
|---|---|---|---|---|---|---|
| PB long | 1,315 | +0.02 [-0.04,+0.09] | +0.10 [-0.05,+0.27] | +0.19 [-0.23,+0.59] | +0.29 [-0.52,+1.06] | none |
| PB short | 1,068 | +0.02 [-0.02,+0.07] | +0.10 [-0.06,+0.28] | -0.13 [-0.56,+0.28] | -0.43 [-1.19,+0.35] | 17-22 at 1d (+0.07) only |
| BO long | 1,584 | +0.01 [-0.04,+0.05] | -0.02 [-0.17,+0.12] | +0.01 [-0.34,+0.35] | -0.01 [-0.71,+0.65] | none |
| BO short | 1,284 | +0.08 [+0.03,+0.13]* | +0.04 [-0.13,+0.22] | -0.10 [-0.52,+0.33] | -0.17 [-0.86,+0.53] | 10-16 at 1d only (17-22 +0.08 [-0.01,+0.18], 23-26 +0.06 [-0.03,+0.15]) |
| CX long | 461 | +0.02 [-0.05,+0.08] | -0.05 [-0.27,+0.19] | +0.28 [-0.24,+0.79] | +0.98 [-0.02,+2.03] | none |
| CX short | 528 | +0.03 [-0.04,+0.10] | -0.01 [-0.20,+0.18] | +0.15 [-0.36,+0.66] | -0.44 [-1.42,+0.49] | none |
| FB short (fade up-break) | 1,357 | -0.03 [-0.07,+0.01] | -0.04 [-0.18,+0.11] | +0.04 [-0.32,+0.39] | +0.25 [-0.49,+1.09] | none |
| FB long (fade down-break) | 1,116 | +0.01 [-0.04,+0.06] | +0.09 [-0.07,+0.26] | +0.30 [-0.08,+0.68] | +0.35 [-0.36,+1.06] | none |
| LR long | 925 | -0.01 [-0.08,+0.06] | +0.07 [-0.10,+0.24] | +0.19 [-0.19,+0.56] | +0.16 [-0.67,+0.94] | none |
| LR short (blow-off) | 858 | -0.01 [-0.08,+0.07] | -0.08 [-0.28,+0.14] | -0.25 [-0.65,+0.14] | -0.53 [-1.27,+0.22] | none |
| AR long | 157 | -0.07 [-0.25,+0.11] | +0.20 [-0.26,+0.73] | +0.24 [-0.51,+1.08] | -0.57 [-1.96,+0.88] | none |
| AR short | 164 | +0.05 [-0.12,+0.24] | -0.02 [-0.60,+0.57] | +0.24 [-0.68,+1.29] | +0.76 [-0.56,+2.10] | 23-26 at 1d (-0.28) only |

Reading, bluntly:
1. No setup shows directional entry value beyond its environment at 5, 20 or 60 sessions, overall or in any period.
   The 20 and 60 session intervals are wide (about +-0.4 and +-0.8 vol units), so effects smaller than that cannot be
   excluded, but nothing of a size that would change a medium-term book is there.
2. The only overall daily signal is BO short at 1 session (+0.08, z 3.1): after a close below the 50-session low, the
   next regular session continues down a little more than a random day in the same environment. It is positive in all
   three periods but excludes zero only in 2010-16. 0.08 daily vol is about 0.1% on an equity index: evidence of a
   small next-day continuation after downside breaks, not of a tradable edge after realistic costs.
3. Excursions differ even where returns do not. Events that follow large moves (BO, LR short, AR, PB long) have larger
   favourable AND larger adverse excursions than controls (AR: MFE5 +0.88, MAE5 -0.41; LR short: MFE5 +0.21,
   MAE5 -0.36), and reach +1 vol unit sooner (AR +11 to +15 points within 5 sessions). That is the volatility
   following a big move, measured in units of a slower volatility estimate: a wider range, not an edge. CX shows the
   opposite (less adverse excursion at 20 sessions, MAE20 +0.43 and +0.45), consistent with compression persisting.
4. Asset class cells (outputs/o_e1rep.txt) are mostly within noise; one of 72 class cells at 20 sessions excludes zero
   (LR short in rates, -1.10), about what chance gives.

## Hourly horizons (subset ES NQ NKD ZN ZB 6E 6J GC CL ZC; entry at the next regular-session open)
| event | n | EV 1h | EV 4h | 4h by period (10-16 / 17-22 / 23-26) | MFE4h / MAE4h EV |
|---|---|---|---|---|---|
| PB long | 707 | +0.026 [-0.002,+0.053] | +0.067 [+0.002,+0.134]* | -0.016 / +0.129* / +0.139* | +0.128* / -0.065* |
| PB short | 499 | +0.011 | +0.016 | +0.026 / +0.034 / -0.024 | +0.042 / -0.015 |
| BO long | 899 | -0.000 | +0.011 | -0.021 / +0.053 / -0.001 | -0.010 / +0.047* |
| BO short | 609 | -0.013 | +0.029 | +0.049 / +0.020 / +0.011 | +0.100* / -0.067* |
| CX long | 197 | -0.001 | +0.005 | | |
| CX short | 262 | +0.015 | +0.011 | +0.095 / +0.021 / -0.159 | |
| FB short | 775 | +0.012 | -0.012 | | |
| FB long | 540 | -0.009 | +0.019 | | +0.063* / -0.035 |
| LR long | 497 | +0.008 | +0.065 [-0.019,+0.145] | +0.011 / +0.175* / -0.054 | +0.138* / -0.061* |
| LR short | 382 | +0.012 | -0.064 [-0.132,+0.014] | -0.008 / -0.103 / -0.091 | +0.052* / -0.093* |
| AR long / short | 78 / 77 | +0.014 / -0.062 | +0.053 / -0.083 | | wide ranges both ways |

Reading:
1. PB long at 4 hours is the one result that meets the Task 3 rule (interval excludes zero in two of three periods:
   2017-22 +0.129, 2023-26 +0.139; 2010-16 -0.016). LR long, the same "buy the down move in an uptrend" family, points
   the same way (+0.065 overall, +0.175 in 2017-22). The size is small: about 0.07 to 0.14 daily vol in the first four
   regular hours after the open, net of 3 ticks.
2. Multiple testing: 12 event sides x 6 horizons x 3 periods. If nothing were there, roughly one event-horizon pair
   would show two significant periods by chance (about 72 pairs x 0.0075). PB long 4h is therefore a candidate for an
   independent test, not evidence of an edge. The daily 1-session EV of the same events is not significant
   (+0.02), so whatever is there fades by the close or lives only in the morning.
3. Post-registration addition 1 (JP225 note). Daily: no event shows an elevated chance of touching -0.5 first (PB long
   is LOWER, -4 points) and no elevated recovery after -0.5 (R1A +1 to +2 points, the size of the estimator bias in the
   null calibration). Hourly (24 regular-hours bars): LR long R1Ah +9 points [+4,+14], in 2017-22 (+8) and 2023-26 (+16),
   and +18 for NKD alone; N05h is not elevated (-3). So the recovery leg after a liquidation shows up intraday, the
   "adverse first" leg does not. Part of R1Ah is likely the wider post-shock range (hourly R1A was not calibrated on
   surrogates; daily R1A had about +1.7 points of bias for LR long). The NKD figures cover US hours only. This is
   consistent with the JP225 review's "reach +1 more often" finding, not with its "hit -0.5 first more often" finding.

## Permission, not obligation (12-month sign flips, wait up to 20 sessions for the first setup; outputs/o_e1perm.txt)
440 flips (217 long, 223 short). Immediate entry earned +0.27 [-0.59,+1.14] vol units to flip+60 and +0.08 to flip+120:
new 12-month trends on average barely paid at all, so there was little to time.
* Waiting for ANY setup (came 83% of the time): wait minus immediate +0.04 [-0.36,+0.46] at 60 sessions, +0.09 at 120.
  No value in waiting, no cost either.
* Waiting for a breakout (came 54%): +0.39 [-0.15,+0.95] and +0.44 [-0.44,+1.39], positive in all periods at 60 sessions
  but never significant. Mechanism: flips that never got a breakout were false (immediate entry lost -3.30 on them);
  when the breakout came, waiting gave up about 2 vol units of the move (+3.30 immediate vs +1.22 waiting).
* Waiting for a dip on a NEW uptrend costs: long side, wait minus immediate at 60 sessions, PB -1.05 [-2.09,-0.04],
  FB -1.14 [-2.29,-0.02], LR -1.13 [-2.27,-0.03]. The dip usually does not come (70 to 90% of flips) and the trend
  leaves without you. On the short side, waiting is neutral to slightly positive (not significant).
Answer to "permission, not obligation": on this evidence a new 12-month direction does not become a better trade by
waiting for a setup; confirmation by breakout is the only variant that leans positive, and only as a false-flip filter.

## Conclusions (evidence vs conjecture)
Evidence:
* At 1 to 60 sessions, none of the six representative setups adds directional value beyond being in the same
  directional environment at a random time, in any period. Being on the right side of the 12-month trend carries the
  value (F60 +0.72 vol units), and it fell to +0.40 in 2023-26.
* The setups mainly change the range that follows (larger after big moves, smaller after compression), not the
  direction.
* Waiting for a setup after a new 12-month trend adds nothing on average; waiting for a dip on new uptrends loses.
* Same-year random controls are look-ahead biased and must not be used (amendment 2).
Conjecture (needs an independent test):
* A next-morning recovery after a pullback or liquidation in an uptrend (PB long and LR long, first 4 regular hours),
  2017-26. Small, candidate only: candidates.md.
* A small next-session continuation after downside breakouts (BO short 1d), not consistent across periods.

## Addendum (2026-12-01, after the coordinator's request): hourly null calibration of the JP225 measurement
calib/e1_null_calib_hourly.py runs the unchanged e1_core, e1_rep and e1_hour code on 10 martingale surrogates with
GARCH-type volatility, an overnight gap and 8 regular-hours bars per day (calib/null-calibration-hourly.txt). On data
where no recovery can exist, the intraday R1Ah measure shows +8.6 points (sd across seeds 3.7) for LR long, +12.2 for LR
short and +2.5 for PB long; N05h is near zero; the 1h and 4h forward-return entry values are near zero (PB long F4h
+0.005, sd 0.016). Consequences:
* The LR long "recovery after touching -0.5" (+9 points, NKD +18) is fully explained by volatility clustering after a
  shock (wider ranges make both touches likelier). It is NOT evidence for the JP225-style recovery. Withdrawn.
* PB long R1Ah (+4 real vs +2.5 null) is within noise.
* The PB long 4-hour forward-return result (+0.067) is not an artefact of this kind (null bias about zero); it remains
  the weak candidate tested natively in research/tactical/C1-morning-recovery.
