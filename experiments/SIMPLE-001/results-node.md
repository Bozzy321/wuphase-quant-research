# SIMPLE-001 research-node estimate (2026-12-01, not native LEAN)

Bowen's instruction (18:32 via the coordinator): run the registered system now as a research-node simulation while the
single backtest node is busy. Script experiments/SIMPLE-001/node/s1_node.py (commit 688082b) in QC project 40208954,
notebook simple001.ipynb, on the clean held-contract chain (research/data-layer/wp_data.py, uploaded as s1_wp_data.py,
ck 39365168). Raw lines: results/node-estimate-raw.txt. The registered rules are unchanged (100-session close breakout,
4 x ATR(20) ratcheting stop, fixed fraction risk, floor to whole contracts, 50% margin and 20 x r open-risk ceilings,
alphabetical same-day order, GE cut 2023-04, statistics 2010-07-01 to 2026-10-30, USD 1M, same bootstrap).

Approximations, all stated before the numbers were read: fills at the stitched next open; fees USD 2.00 per standard and
0.50 per micro contract side plus 1 tick, rolls charged both sides; micros (MES MNQ M2K M6E M6B M6A MGC SIL MCL MBT) from
listing plus 63 business days without the volume test (MJY never, as CE-002 found); margin = 5 x ATR(20) x dollars per
point per contract; universe B eligibility from held and next cycle contract volumes with broad markets on fixed listed
cycles instead of the XS-002 liquidity rule. SB failed to load (QC history returned no close column), so B ran on 27
markets. RTY data start 2017-07, BTC 2017-12, VX 2011-01.

| arm | CAGR | vol | Sharpe | Calmar | max DD (peak to trough) | longest underwater (sessions) | worst 1y / 3y / 5y | monthly skew | trades/yr | win | payoff | top 5% share of P&L | costs/yr | margin mean / max | P(DD 50% in 5y) | P(end below start, 5y) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N-A-025 | 0.66% | 2.81% | 0.25 | 0.08 | -8.4% (2022-09 to 2025-08) | 1,179 | -4.8 / -7.9 / -2.0 | 0.65 | 39 | 39% | 1.82 | 286% | 0.18% | 1.6 / 6.3% | 0.0% | 26.9% |
| N-A-050 | 1.60% | 7.28% | 0.25 | 0.09 | -18.7% | 1,506 | -11.8 / -17.6 / -10.3 | 0.66 | 57 | 38% | 1.88 | 331% | 0.48% | 4.6 / 14.6% | 0.0% | 30.4% |
| N-A-100 | 3.90% | 16.60% | 0.31 | 0.10 | -38.5% | 1,518 | -24.5 / -35.9 / -26.2 | 0.71 | 62 | 38% | 1.86 | 356% | 1.06% | 10.8 / 33.1% | 0.23% | 28.1% |
| N-A-200 | 6.04% | 34.34% | 0.34 | 0.09 | -64.5% | 1,535 | -44.9 / -61.2 / -53.4 | 0.71 | 63 | 38% | 1.78 | 576% | 2.20% | 22.7 / 56.3% | 31.3% | 33.3% |
| N-B-025 | 0.92% | 2.23% | 0.42 | 0.22 | -4.2% (2014-10 to 2017-09) | 1,184 | -2.7 / -3.4 / -0.4 | 0.62 | 32 | 41% | 1.90 | 180% | 0.25% | 1.5 / 4.7% | 0.0% | 16.9% |
| N-B-050 | 2.66% | 6.58% | 0.43 | 0.19 | -14.0% (2022-03 to 2025-06) | 1,521 | -7.9 / -12.2 / -12.0 | 0.92 | 55 | 38% | 2.09 | 213% | 0.62% | 4.8 / 16.0% | 0.0% | 21.1% |
| N-B-100 | 5.41% | 15.63% | 0.42 | 0.14 | -37.5% | 1,327 | -19.4 / -31.1 / -24.9 | 1.43 | 65 | 38% | 2.00 | 253% | 1.37% | 11.8 / 35.1% | 0.02% | 25.4% |
| N-B-200 | 9.09% | 32.30% | 0.43 | 0.14 | -64.0% | 1,521 | -39.5 / -56.3 / -50.8 | 1.55 | 66 | 38% | 1.92 | 338% | 2.84% | 25.2 / 66.3% | 23.5% | 31.0% |
| CE-M1-R0 (native, published) | 5.63% | 10.10% | 0.59 | 0.22 | -25.2% | | | | | | | | 0.97% | 6.1 / 13.2% | | |
| CE-M1-R0 scaled to 15.63% vol (returns scaling, approximate) | about 8.0% | 15.63% | 0.59 | about 0.22 | about -37% | | | | | | | | | | | |

By period (CAGR / vol / Sharpe / max DD):
| arm | 2010-07 to 2016 | 2017 to 2022 | 2023 to 2026-10 |
|---|---|---|---|
| N-A-100 | +4.9 / 14.9 / 0.40 / -30.3 | +10.2 / 17.8 / 0.64 / -18.6 | -6.8 / 17.2 / -0.32 / -35.4 |
| N-A-200 | +8.5 / 31.8 / 0.42 / -55.2 | +18.6 / 35.6 / 0.66 / -37.0 | -14.4 / 36.3 / -0.24 / -60.6 |
| N-B-100 | +4.5 / 13.3 / 0.40 / -22.4 | +9.6 / 16.9 / 0.63 / -19.9 | +0.7 / 17.2 / 0.13 / -27.4 |
| N-B-200 | +7.8 / 28.4 / 0.41 / -44.1 | +17.3 / 34.3 / 0.64 / -37.6 | -0.5 / 35.2 / 0.16 / -52.0 |

Reading (estimate only; the native runs decide):
* Selection rule applied as registered: highest r with P(DD 50%) below 5% is 1.0% in both universes; B has the lower
  probability (0.02% versus 0.23%), so S* = B at 1.0%: CAGR 5.41%, vol 15.6%, Sharpe 0.42, max DD -37.5%.
* Does it compound materially better than CE-M1-R0? No. S* is below CE-M1-R0's 5.63% (the registered bar is 8.63%) at
  1.5 times the volatility, and CE-M1-R0 scaled to the same vol would compound at about 8%. The only arm above 8.63% is
  B at 2% (9.1%), with a -64% drawdown and a 23.5% bootstrap chance of a 50% drawdown in 5 years.
* Higher risk raises CAGR roughly linearly while Sharpe stays 0.25 to 0.43, so the stream is not efficient enough for
  leverage to produce 15 to 25%: 2023 to 2026 is flat to negative in every arm and the 2022-09 (A) or 2022-03 (B) peak
  has not been recovered.
* The asymmetry is real: payoff 1.8 to 2.1 with 38 to 41% winners, positive monthly skew (0.6 to 1.5), and the top 5% of
  trades carry 1.8 to 5.8 times the net total (the rest lose in aggregate).
* Breadth: B beats A on Sharpe at all four levels (0.42 to 0.43 versus 0.25 to 0.34) and on the bootstrap at 1%, but B
  is a different mix (more commodities, no NKD ZB 6J 6B 6A), not simply more markets.
