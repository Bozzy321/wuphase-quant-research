# FRONTIER-001 research-node ESTIMATE, control removals (2026-12-01, src/fr_rn2.py at 9040d1d, o_fr002)

One control removed at a time from the 10% baselines; "@" rows are the single re-matched rerun (TV = 0.10 x H_base /
H_cf, rule in registration.md section 2). H = mean ex-ante held risk. B1 / B2 = P(drawdown >= 50% within 120 months),
plain bootstrap / with the 2x vol shock (numpy, 4,000 paths, seed 1; part 1 used 10,000 paths in JS, so B2 differs by
a few tenths). top5 = share of positive spell P&L earned by the arm's own top 5% holding spells; kept = their final /
peak P&L. Estimate method and approximations as research-node-estimate.md.

| arm | TV | H % | CAGR | vol | Sharpe | maxDD | Calmar | longest uw | skew | worst 12m | costs | B1 | B2 | top5 | kept |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 baseline | 0.10 | 9.03 | +6.96 | 9.76 | 0.74 | -21.3 | 0.33 | 562 | +0.11 | -20.2 | 0.56 | 0.0 | 0.8 | 0.48 | 0.80 |
| M1 IDM cap off | 0.10 | 9.82 | +7.86 | 10.61 | 0.77 | -23.4 | 0.34 | 561 | +0.13 | -22.5 | 0.63 | 0.1 | 1.8 | 0.49 | 0.80 |
| M1 IDM cap off @ | 0.092 | 9.06 | +7.33 | 9.77 | 0.77 | -20.4 | 0.36 | 553 | +0.17 | -19.5 | 0.58 | 0.0 | 0.8 | 0.49 | 0.81 |
| M1 notional cap off | 0.10 | 9.16 | +6.54 | 9.91 | 0.69 | -22.1 | 0.30 | 562 | +0.11 | -21.4 | 0.61 | 0.0 | 1.1 | 0.48 | 0.79 |
| M1 overshoot rule off | 0.10 | 9.07 | +6.72 | 9.85 | 0.71 | -21.4 | 0.31 | 549 | +0.08 | -20.6 | 0.56 | 0.0 | 0.9 | 0.48 | 0.79 |
| M1 daily resizing (no monthly hold) | 0.10 | 9.00 | +6.68 | 9.54 | 0.73 | -21.6 | 0.31 | 562 | +0.13 | -20.8 | 0.58 | 0.0 | 0.9 | 0.48 | 0.79 |
| M1 R1 sizing | 0.10 | 9.82 | +7.86 | 10.61 | 0.77 | -23.4 | 0.34 | 561 | +0.13 | -22.5 | 0.63 | 0.1 | 1.8 | 0.49 | 0.80 |
| M1 R1 sizing @ | 0.092 | 9.06 | +7.33 | 9.77 | 0.77 | -20.4 | 0.36 | 553 | +0.17 | -19.5 | 0.58 | 0.0 | 0.8 | 0.49 | 0.81 |
| BASE baseline | 0.10 | 10.43 | +1.52 | 12.77 | 0.18 | -29.7 | 0.05 | 1,532 | +0.62 | -16.5 | 1.88 | 0.9 | 9.6 | 0.96 | 0.58 |
| BASE forecast cap off | 0.10 | 11.24 | +0.48 | 14.82 | 0.11 | -34.4 | 0.01 | 1,060 | +0.82 | -18.6 | 2.05 | 2.4 | 15.2 | 0.96 | 0.53 |
| BASE forecast cap off @ | 0.093 | 10.47 | +0.35 | 13.81 | 0.09 | -32.3 | 0.01 | 1,060 | +0.83 | -17.9 | 1.93 | 1.6 | 12.2 | 0.96 | 0.54 |
| BASE IDM cap off | 0.10 | 11.14 | +1.94 | 13.52 | 0.21 | -30.1 | 0.06 | 1,528 | +0.76 | -16.7 | 2.10 | 1.3 | 12.2 | 0.95 | 0.59 |
| BASE IDM cap off @ | 0.094 | 10.46 | +1.71 | 12.69 | 0.20 | -28.9 | 0.06 | 1,528 | +0.71 | -16.2 | 1.99 | 1.1 | 10.8 | 0.95 | 0.58 |
| BASE notional cap off | 0.10 | 10.76 | +1.37 | 13.17 | 0.17 | -30.3 | 0.05 | 2,618 | +0.75 | -16.5 | 2.14 | 1.5 | 12.9 | 0.96 | 0.58 |
| BASE notional cap off @ | 0.097 | 10.43 | +1.53 | 12.75 | 0.18 | -29.7 | 0.05 | 2,616 | +0.75 | -15.9 | 2.07 | 1.1 | 10.4 | 0.96 | 0.58 |
| BASE buffer 0 | 0.10 | 10.44 | +1.38 | 12.76 | 0.17 | -30.7 | 0.04 | 1,528 | +0.65 | -16.9 | 1.97 | 1.1 | 10.4 | 0.96 | 0.57 |
| BASE R1 sizing | 0.10 | 9.29 | +1.22 | 11.41 | 0.16 | -29.0 | 0.04 | 1,323 | +0.69 | -15.5 | 1.76 | 0.4 | 6.7 | 0.95 | 0.59 |
| BASE R1 sizing @ | 0.112 | 10.37 | +1.44 | 12.77 | 0.18 | -32.0 | 0.04 | 1,086 | +0.73 | -16.9 | 1.93 | 1.2 | 11.1 | 0.95 | n/a |

Reading (estimate). For M1 every control is close to neutral at matched risk. The IDM cap is the only one with a
visible cost: removing it (identical to R1 at unit forecasts, as CE-003 found natively) adds about +0.4 points of CAGR
at the same ex-ante risk (Sharpe 0.74 to 0.77, Calmar 0.33 to 0.36, same survival), i.e. the cap trims exposure on the
days the signed book is most diversified. The notional cap costs nothing and, removed, slightly hurts (it limits the
low-vol rate positions). The overshoot rule and the monthly hold neither suppress winners nor buy survival: winner
participation (top 5% spells about 48% of positive spell P&L, 80% of their peak kept) is the same in every M1 arm.
For BASE no control changes the verdict: the forecast cap is protective (removing it lowers Sharpe 0.18 to 0.09 and
raises the 50% drawdown risk), the IDM cap costs about +0.2 points, the buffer saves costs. BASE's top 5% spells earn
96% of its positive spell P&L but keep only 58% of their peak: its problem is the stream, not a control.
