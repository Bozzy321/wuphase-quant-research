# CTA-ENTRY-FORM-001 stage 1 results (EXPLORATORY, run 2026-11-28)

Environment per amendment 1: no-trade measurement inside a native LEAN backtest (R2 copy, main_r2 ck 210266245,
wplib_r2 ck 196834516, eflib as committed in src/), QC project 40112505, backtest e7c114a01b4c612c3cabc2866b508eb5.
Trading in the run is the corrected base and reproduced it exactly (final 15,853,016), so the measurement did not alter
trading. 20 discovery markets, events 2010-2022 only (first 261 sessions of each market are warm-up), no reserved data.
Units: monthly vol at the event (U = daily price sigma x sqrt 21). Null: same market, same year mean forward move signed
by the event direction. Excess t: across yearly means (13 years). Cost: 2 sides x (2 ticks + fee), in U.

| Representation | n | Per mkt-yr | MAE21 mean / p25 | Fwd 21 / 63 / 130 / 260 | Excess 63 (t) | Excess 130 (t) | Excess 260 (t) | MFE260 median | Cost | Net 63 | Overlap with E0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E0 forecast sign change (current entry) | 3078 | 12.2 | -0.62 / -0.96 | +0.011 / +0.006 / +0.034 / +0.048 | -0.012 (-0.42) | -0.004 (-0.19) | -0.017 (-0.87) | 2.18 | 0.021 | -0.016 | 1.00 |
| E1 breakout 60 (flip) | 659 | 2.6 | -0.65 / -0.98 | +0.015 / +0.002 / +0.098 / +0.082 | -0.066 (-0.50) | -0.013 (-0.10) | -0.128 (-1.32) | 2.28 | 0.021 | -0.019 | 0.73 |
| E2 emerging TSMOM 60 | 386 | 1.5 | -0.64 / -1.01 | +0.081 / +0.041 / +0.211 / +0.289 | -0.065 (-0.39) | -0.091 (-0.61) | -0.176 (-1.14) | 2.12 | 0.020 | +0.021 | 0.57 |
| E3 EMA 16 x 64 | 1175 | 4.7 | -0.64 / -0.97 | -0.006 / -0.011 / +0.048 / +0.092 | -0.041 (-0.55) | -0.028 (-0.38) | -0.036 (-0.57) | 2.25 | 0.022 | -0.033 | 0.79 |
| E4 recovery in trend | 674 | 2.7 | -0.64 / -1.00 | +0.077 / +0.229 / +0.483 / +0.676 | -0.324 (-4.24) | -0.435 (-5.02) | -0.607 (-5.26) | 2.41 | 0.020 | +0.209 | 0.37 |

Excess at 63 sessions by asset class (n):
E0: ags -0.01 (494), energy +0.02 (343), equity -0.07 (477), fx -0.00 (566), metals -0.01 (542), rates -0.02 (566).
E1: ags -0.05 (102), energy +0.07 (71), equity -0.33 (115), fx -0.05 (120), metals -0.04 (115), rates +0.03 (120).
E2: ags +0.05 (55), energy -0.16 (45), equity -0.51 (61), fx -0.31 (84), metals -0.19 (69), rates +0.59 (64).
E3: ags +0.00 (208), energy +0.04 (122), equity -0.23 (191), fx -0.06 (233), metals -0.06 (176), rates -0.01 (214).
E4: ags -0.46 (100), energy -0.32 (65), equity -0.20 (103), fx -0.22 (140), metals -0.35 (98), rates -0.27 (149).

## Observations

1. No representation, including the current one (E0), has positive timing value against a random-date entry in the
   same market, year and direction. Every excess figure is at or below zero. The initial adverse excursion is the same
   for all of them (about -0.64 U on average over 21 sessions; a quarter of entries go at least 1 U against).
2. E1, E2, E3: excess not distinguishable from zero, net 63-session move at or below costs, and 57-79% of their events
   fall within 10 sessions of an E0 event. They add no remaining opportunity beyond the forecast entry.
3. E4 has the largest raw forward move (+0.23 U at 63, +0.68 U at 260, net +0.21 U after costs) and the least overlap
   with E0 (0.37). But its raw move is directional, not timing: in the same market-year, a random entry in the same
   direction earned about +0.55 U at 63 and +1.28 U at 260. E4's timing is significantly worse than random (t -4.2 to
   -5.3), consistently across all six asset classes. Buying the recovery after a 1 U pullback inside an agreed
   f130/f260 trend arrives late relative to the move it belongs to.
4. E4's direction rule is essentially A2-D's direction rule (sign of the slow forecasts). The directional value it
   shows is already harvested by A2-D's persistent exposure, which holds through pullbacks instead of re-timing them.
   This agrees with CTA-RESIZE-001 (reductions are not followed by mean reversion) and CTA-LIFE-ATTR-002 (value sits
   in continuation beyond 60 sessions).
5. Caveat on the null: it uses the whole calendar year, including sessions after the event, so it is a benchmark for
   timing given direction, not an ex-ante tradable policy. That is the registered intent ("random-date entries matched
   by market, year and direction") and is why raw and excess figures are both reported.

## Decision under the protocol
Stage 2 requires a representation that adds remaining opportunity net of costs beyond the forecast entry. None does on
timing; E4's only advantage is directional and already contained in A2-D. Stage 2 is not run. E1 to E4 are archived as
negative exploratory results. Entry timing is not where the remaining edge lies in this programme.
