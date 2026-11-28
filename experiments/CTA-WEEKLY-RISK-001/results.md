# CTA-WEEKLY-RISK-001 results (confirmatory, run 2026-11-28)

Native LEAN, QC project 40112505, discovery period 2009-06 to 2022-12-31 (yearly tests use 2010-2022, 13 years).
Code: R1 measurement copy (main_r1 ck 209622317, wplib_r1 ck 173602092) with the frozen A2-D logic; settings only.
W0 reproduces the frozen primary exactly (final 19,291,357); W1 reproduces the frozen challenger exactly (23,775,820).

## Portfolio results

| Run | CAGR | Real. vol | Sharpe | MaxDD | Ex-ante held mean / p95 | Daily-target ex-ante | Worst day / 5d / 21d | CVaR1 / CVaR5 | Margin/eq mean, max | Gross/eq mean | Top market risk share | Contracts | Final |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W0 A2-D daily (primary) | 4.96% | 12.18% | 0.45 | -21.5% | 10.03 / 15.10 | 9.92 | -5.83 / -9.54 / -9.77 | -3.12 / -1.84 | 6.2, 13.3 | 3.27 | 0.20 | 217,984 | 19,291,357 |
| W1 weekly (challenger) | 6.59% | 12.98% | 0.54 | -22.5% | 10.51 / 16.28 | 9.93 | -7.43 / -11.29 / -12.03 | -3.40 / -1.95 | 6.4, 14.1 | 3.34 | 0.22 | 193,664 | 23,775,820 |
| W2 weekly + ex-ante guard | 5.23% | 12.04% | 0.47 | -18.9% | 9.88 / 14.91 | 9.92 | -5.76 / -9.70 / -9.94 | -3.11 / -1.83 | 6.1, 13.1 | 3.24 | 0.21 | 187,913 | 19,970,234 |
| W3 Tuesday | 6.06% | 12.83% | 0.51 | -19.4% | 10.43 / 15.99 | 9.92 | -6.99 / -11.23 / -11.24 | -3.34 / -1.95 | 6.4, 13.9 | 3.33 | 0.22 | 190,965 | 22,221,451 |
| W4 Wednesday | 6.61% | 12.87% | 0.55 | -20.8% | 10.49 / 16.03 | 9.93 | -6.96 / -11.35 / -11.38 | -3.29 / -1.95 | 6.4, 13.7 | 3.34 | 0.22 | 199,753 | 23,846,134 |
| W5 Thursday | 6.24% | 13.15% | 0.51 | -21.9% | 10.56 / 16.41 | 9.93 | -6.91 / -11.98 / -12.13 | -3.46 / -2.01 | 6.4, 13.7 | 3.35 | 0.22 | 194,450 | 22,732,281 |
| W6 Friday | 5.86% | 13.09% | 0.49 | -19.8% | 10.63 / 16.34 | 9.92 | -5.83 / -10.43 / -10.64 | -3.40 / -1.98 | 6.5, 13.4 | 3.36 | 0.22 | 185,276 | 21,673,728 |

W2 guard fired on 449 sessions. Daily controls (invalidation, A2-D slow exits, cap breaches, rolls, expiry) were active
in every run (same code path as W0).

## Yearly differences against W0 (2010-2022)

| Comparison | Mean pp/yr | t | 2010-15 | 2016-22 | Years positive |
|---|---|---|---|---|---|
| W1 - W0 | +1.86 | +2.18 | +1.50 | +2.17 | 10/13 |
| W2 - W0 (matched ex-ante risk) | +0.29 | +1.06 | +0.12 | +0.44 | 10/13 |
| W1 - W2 | +1.57 | +2.00 | +1.38 | +1.73 | 11/13 |
| W3 - W0 | +1.21 | +2.02 | +0.73 | +1.61 | 9/13 |
| W4 - W0 | +1.81 | +3.41 | +2.18 | +1.49 | 12/13 |
| W5 - W0 | +1.46 | +2.26 | +2.15 | +0.87 | 10/13 |
| W6 - W0 | +1.01 | +2.12 | +1.22 | +0.83 | 9/13 |
| Base weekly - base daily (L3 Q5 vs C1) | +2.07 | +2.39 | +1.88 | +2.23 | 10/13 |
| W1 - W0, realised vol matched (yearly returns scaled by vol ratio, approximate) | +1.39 | +1.96 | | | |
| W2 - W0, realised vol matched | +0.36 | +1.27 | | | |

## Interpretation

1. Weekly execution is robust to the weekday chosen: all four fixed weekdays beat daily (+1.0 to +1.8 pp/yr, t 2.0 to
   3.4). The result is not a Monday artefact. No weekday is selected.
2. The registered test is comparable ex-ante risk. Under it (W2) the weekly gain falls to +0.29 pp/yr, t 1.06, not
   significant. W2 is the better risk profile of the two (drawdown -18.9% vs -21.5%, worst 21 days -9.9% vs -9.8%,
   similar CVaR), but its return advantage is not established.
3. The unguarded weekly portfolio runs about 5% more ex-ante risk on average (10.51% vs 10.03%) and fatter tails (worst
   day -7.4% vs -5.8%, worst 21 days -12.0% vs -9.8%).
4. The gain is not simply a higher average risk level: scaling W1 down to W0's realised vol still leaves about +1.4
   pp/yr (t 1.96). Combined with CTA-RESIZE-001 (weekly gap P&L: holding more than target +3.49M, holding less -0.68M),
   the mechanism is that between rebalances exposure drifts up in positions moving in favour and that drift pays.
   The guard removes it because the drift is exactly what pushes held ex-ante risk above the daily target.
5. Verdict: weekly execution is supported as an execution property and is cheaper (CTA-COST-STRESS-001), but under
   the selection rule fixed in CTA-FINAL-PROTOCOL (matched ex-ante risk, yearly t >= 2) the challenger does not
   displace A2-D. A deliberate "let favourable exposure drift" policy would be a new hypothesis, not a reading of this
   experiment, and is not run here (bounded discovery phase; escalated).

## Backtest ids (project 40112505)
W0 7a11ca01a3ea0ee2d1b149575e51a9d0, W1 a9634960cf02683492e860d8c5d2e84f, W2 c75e5de336ca08d6c25a76c5fccb5f12,
W3 475a324cd54d48108c2c78c71f933fc6, W4 94b553f92279b009f26f204ff02912bc, W5 69cceb033bdb8beb835ec2f9b0eb0f19,
W6 b91c4e3c62259ee6afb9f4165824f44f.
