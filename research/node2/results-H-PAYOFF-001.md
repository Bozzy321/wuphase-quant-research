# H-PAYOFF-001 probe and scale: research node results (2026-11-30, Research Node 2)

Simplified blend-sign model, NOT the A2-D lifecycle. Direction = sign of BLEND20-260 per market, episode = run of constant
sign, 20 discovery markets, equal risk average, risk units, cost 0.02 per unit of |position change|, statistics from
2011-07-01. Fixed fractions from cell22 (1/3, 2/3, 1 at 1 and 2 vol units of episode progress); no threshold search.
Code: research/cta/SB-009-a2d-payoff/cell22.py (run as committed) and research/node2/h_payoff_rs.py (point-in-time
risk scaling, episode economics, abrupt repricings). Loader research/node2/wp_load.py. Kernel: research node in project
40208954 (new small notebook node2.ipynb; the old research.ipynb was not run).

## 1. cell22 as committed (no risk scaling)
| Arm | net SR | 2011-22 | 2023-26 | turnover/day | worst year | years positive |
|---|---|---|---|---|---|---|
| FULL | +0.53 | +0.88 | -0.63 | 0.1063 | -5.86 | 56% |
| FIX13 | +0.53 | +0.88 | -0.63 | 0.0354 | -1.95 | 56% |
| FIX23 | +0.53 | +0.88 | -0.63 | 0.0709 | -3.90 | 56% |
| PROBE | +0.52 | +0.84 | -0.56 | 0.0589 | -4.75 | 62% |
PROBE minus FULL at full-sample equal volatility: -0.20 risk units a year, t -0.24 (descriptive). Note: cell22 prints the
label "PROBE minus FULL" also after FIX13 and FIX23; those lines are FIX minus FULL and are zero by construction.

## 2. Point-in-time risk scaling (portfolio scalar from trailing 63-session realised vol, known at the close)
| Arm | net SR | 2011-22 | 2023-26 | mean abs position | turnover/day | worst month | worst quarter | scalar median / max |
|---|---|---|---|---|---|---|---|---|
| FULL | +0.60 | +0.94 | -0.51 | 0.828 | 0.1207 | -2.94 | -5.93 | 1.02 / 1.84 |
| FIX13 | +0.60 | +0.94 | -0.51 | 0.828 | 0.1207 | -2.94 | -5.93 | 3.07 / 5.53 |
| FIX23 | +0.60 | +0.94 | -0.51 | 0.828 | 0.1207 | -2.94 | -5.93 | 1.54 / 2.76 |
| PROBE | +0.60 | +0.92 | -0.42 | 0.767 | 0.0786 | -3.06 | -5.41 | 1.13 / 2.21 |
Annualised volatility of every scaled arm is 5.56 to 5.57 (target 5.0; units choice only). Worst month and quarter are in
the same units, so FULL's worst month is about 0.53 of a year's volatility. PROBE minus FULL, scaled: -0.010 risk units a
year, t -0.03 daily, -0.04 monthly. FIX13 and FIX23 become identical to FULL once risk is matched point in time: holding a
constant fraction is only leverage.
Unscaled for reference: FULL mean abs position 0.803, worst month -3.34, quarter -4.49; PROBE 0.670, -2.97, -4.35.

## 3. Episode economics on common FULL reference populations (7,890 episodes)
| | FULL-losing episodes, per year | per unit of arm vol | FULL top 5% winners retained (per unit vol) |
|---|---|---|---|
| raw FULL | -12.22 | -2.26 | 1.00 |
| raw PROBE | -7.86 | -1.60 | 0.83 (0.91) |
| scaled FULL | -12.90 | -2.32 | 1.00 |
| scaled PROBE | -9.35 | -1.68 | 0.93 (0.93) |
At equal point-in-time risk the probe cuts the cost of the episodes that fail under FULL by about 27% per unit of risk,
and keeps about 93% of the top 5% winners. The saving and the lost winner participation cancel: net Sharpe is unchanged.

## 4. Abrupt repricings (fixed rule: a market day with |r| >= 4; 323 events, 256 in 2011-22, 67 in 2023-26)
Summed P&L per unit of arm annual vol: scaled FULL +1.08 on the event day and +0.67 over the next 20 sessions (total
+1.75); scaled PROBE +0.73 and +0.85 (total +1.58). Raw: FULL +1.60 / +0.17, PROBE +1.28 / +0.26. Trend positions
were on average on the right side of 4-sigma days; the probe has less on at the shock (smaller young positions) and
participates slightly more afterwards. No sign that either arm is damaged by abrupt repricings in aggregate.
AQR fixed episodes (scaled, per unit of annual vol): 2011-07..10 FULL +0.72, PROBE +0.64; 2020-02..04 +1.40, +1.43;
2022 +1.89, +1.77; 2023-01..2026-10 -1.89, -1.60.

## Reading
1. Probe and scale does what it is built to do mechanically: about 35% less turnover and about 27% lower cost of failed
   attempts per unit of risk. It does NOT improve risk-adjusted return: winners are entered smaller too, and at matched
   point-in-time risk the two effects cancel (difference t -0.03).
2. 2023-26 is less bad under the probe (-0.42 against -0.51 scaled), but the gap is small, inside noise, and consistent
   with the same trade-off rather than a regime-specific benefit.
3. The only robust benefit is turnover. At the flat 0.02 cost used here that is worth little; at contract level with
   rounding and roll costs (H-GRAN-001) it could matter, which would have to be shown natively at USD 1,000,000.
Status: H-PAYOFF-001 TESTED-NEGATIVE for risk-adjusted return in the simplified blend-sign model; turnover reduction
recorded. Not a test of the A2-D lifecycle.
