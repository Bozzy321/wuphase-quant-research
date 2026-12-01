# SIMPLE-001 results (2026-12-01)

Plain answer, from the research-node estimate (results-node.md). The native LEAN confirmation did not run (see Status).

1. **Does the simple 100-session breakout with a 4 x ATR stop compound materially better than CE-M1-R0? No.** The arm
   chosen by the registered rule (the highest risk per trade whose bootstrap probability of a 50% drawdown in 5 years is
   below 5%) is universe B at 1.0%. It compounds at 5.41% a year with 15.6% vol, Sharpe 0.42, max drawdown -37.5%. CE-M1-R0
   gives 5.63% with 10.1% vol, Sharpe 0.59, max drawdown -25.2%. At the same vol, CE-M1-R0 scaled by returns would give
   about 8%. The registered bar was 8.63% with the 50% drawdown probability below 5%; no arm meets both.
2. **At what risk?** CAGR rises about linearly with risk per trade, but Sharpe stays between 0.25 and 0.43:
   * B at 2% reaches 9.1% a year, but only with a -64% drawdown and a 23.5% chance of a 50% drawdown within 5 years.
   * A at 2% reaches 6.0% with a -64.5% drawdown.
   * 2023 to 2026-10 is flat or negative in every arm, and no arm at 1% or 2% has recovered its 2022 peak.
   Leverage magnifies a stream that is not efficient enough. It does not turn it into 15 to 25%.
3. **Does breadth help? Partly.** B beats A on Sharpe at all four risk levels (0.42 to 0.43 against 0.25 to 0.34) and
   on the 50% drawdown probability at 1% (0.02% against 0.23%). But B is a different mix of markets, not a larger set:
   18 commodities, no NKD, ZB, 6J, 6B or 6A. So the gain is partly composition, not breadth alone.
4. **The philosophy shows up in the numbers.** Payoff ratio is 1.8 to 2.1 with 38 to 41% winners. Monthly skew is
   positive (0.6 to 1.5). The top 5% of trades carry 1.8 to 5.8 times the net total, so the other 95% lose in
   aggregate. This is the intended winner-dependent profile; the winners are simply not large enough here to beat the
   monthly 12-month-sign book.
5. **Verdict under the registration: failed.** No parameter changes. The line stops here. The combined book (COMBO)
   was not run, because the native queue never started.

## Table (research-node estimate, net, USD 1M, 2010-07 to 2026-10)
| arm | CAGR | vol | Sharpe | Calmar | max DD | P(DD 50% in 5y) | P(end below start, 5y) | trades/yr | win / payoff | costs/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| A 0.25% | 0.66% | 2.8% | 0.25 | 0.08 | -8.4% | 0.0% | 26.9% | 39 | 39% / 1.82 | 0.18% |
| A 0.5% | 1.60% | 7.3% | 0.25 | 0.09 | -18.7% | 0.0% | 30.4% | 57 | 38% / 1.88 | 0.48% |
| A 1.0% | 3.90% | 16.6% | 0.31 | 0.10 | -38.5% | 0.23% | 28.1% | 62 | 38% / 1.86 | 1.06% |
| A 2.0% | 6.04% | 34.3% | 0.34 | 0.09 | -64.5% | 31.3% | 33.3% | 63 | 38% / 1.78 | 2.20% |
| B 0.25% | 0.92% | 2.2% | 0.42 | 0.22 | -4.2% | 0.0% | 16.9% | 32 | 41% / 1.90 | 0.25% |
| B 0.5% | 2.66% | 6.6% | 0.43 | 0.19 | -14.0% | 0.0% | 21.1% | 55 | 38% / 2.09 | 0.62% |
| **B 1.0% (S\*)** | **5.41%** | **15.6%** | **0.42** | **0.14** | **-37.5%** | **0.02%** | **25.4%** | 65 | 38% / 2.00 | 1.37% |
| B 2.0% | 9.09% | 32.3% | 0.43 | 0.14 | -64.0% | 23.5% | 31.0% | 66 | 38% / 1.92 | 2.84% |
| CE-M1-R0 (native, CE-002) | 5.63% | 10.1% | 0.59 | 0.22 | -25.2% | | | | | 0.97% |
| CE-M1-R0 at 15.6% vol (returns scaling, approximate) | about 8% | 15.6% | 0.59 | about 0.22 | about -37% | | | | | |

The full metrics, periods and per-market P&L are in results-node.md and results/node-estimate-raw.txt. That covers
worst rolling 1/3/5-year returns, drawdown duration, longest underwater, skew, top 5% share and margin use.

## Status and caveats
* **Native LEAN.** The harness is in src/ (main.py checksum 106693656, s1stats.py checksum 27169388, configs in
  s1cfgs.json). It was uploaded and compiled in a new QC project, 40276828, but never ran: the single backtest node was
  busy for the whole session, and every backtests/create was refused with "no spare nodes". There are no SIMPLE-001
  backtests, so nothing was added to infrastructure/qc_backtests_register.tsv. The native queue was cut to SMOKE,
  S-B-100 and COMBO (amendment-2). All QC activity was then stopped on the coordinator's instruction, after Bowen's QC
  account was suspended at 19:03 Sydney (see below).
* **Research-node estimate.** These are approximations, not native fills:
  * fixed fees per contract side;
  * margin approximated as 5 x ATR per contract;
  * fixed listed cycles for the broad markets;
  * SB failed to load, so B ran on 27 markets.
  It runs on the clean held-contract chain (DI-001), so there is no FX mask (amendment-1).
* **Account suspension.** QC suspended the account at 19:03 Sydney, citing simple001.ipynb's exec of s1n_stats.py. The
  facts were reported to the coordinator:
  * the files were plain, readable copies of repo files;
  * they were uploaded through the files API from raw.githubusercontent.com at fixed commits;
  * the kernel exec'd them from the project.
  The project 40208954 files created by this work are s1_node.py, s1n_stats.py, s1_wp_data.py, s1_save.py,
  simple001.ipynb, and the outputs s1n_out.py, s1n_part00 to 08.py and s1n_parts.py.
