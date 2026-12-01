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

## Native confirmation: cancelled (2026-12-01)
Native LEAN confirmation was not run. The single backtest node was busy all session; every backtests/create from project
40276828 was refused ("no spare nodes"), so no SIMPLE-001 backtest exists. On the coordinator's instruction the native
SMOKE, S-B-100 and COMBO runs are cancelled. Two reasons: Bowen's QC account was suspended, and the research-node verdict
is already clear (no arm compounds materially better than CE-M1-R0). This estimate is therefore the SIMPLE-001 result. The
combined book (COMBO), CE-P and CE-VS were never run.

## QC account suspension facts (reported to the coordinator)
* QC suspended Bowen's account at 19:03 Sydney until 20:02 Sydney. Its message cited a notebook that "execs
  s1n_stats.py, which is missing from the project", saying that file's compute()/lines() code still ran.
* I created s1n_stats.py in project 40208954 with files/create at about 07:37 UTC. It is a plain, readable copy of
  src/s1stats.py at commit 63802cd (7,602 characters, checksum 27169388) and was read back and matched. Nothing was
  encoded, compressed or minified. The browser fetched every file text from raw.githubusercontent.com (this public repo,
  fixed commits) and uploaded it as a project file; the kernel loaded nothing from outside the project.
* simple001.ipynb was created through the files API with one cell, exec(open('s1_node.py').read()), run with the
  Foundation-Py-Default kernel. s1_node.py (11,792 characters, checksum 38507549, commit 688082b) exec'd s1_wp_data.py
  and s1n_stats.py from the project. A second, typed cell ran exec(open('s1_save.py').read()), a 7-line plain script
  that saved the output in parts with api.add_project_file.
* Files created in 40208954: s1_node.py, s1n_stats.py, s1_wp_data.py (a plain copy of research/data-layer/wp_data.py,
  checksum 39365168; the project's own wp_data.py was left untouched), s1_save.py and simple001.ipynb. The kernel wrote
  s1n_out.py, s1n_part00.py to s1n_part08.py, and s1n_parts.py. No other file was edited or deleted.
* Files in 40276828 (new project): main.py (harness, checksum 106693656), s1stats.py, s1cfg.py. There was one SMOKE
  compile, and repeated backtests/create attempts that were all refused. All loops were stopped when the stop order
  arrived (tab closed).
* A possible cause, not verified: the IDE's workspace had not yet synced the API-created files when it scanned (its
  terminal had flagged s1n_stats.py for missing imports), while the kernel could read them.
* From now on, work follows infrastructure/QC-USAGE-RULES.md.
