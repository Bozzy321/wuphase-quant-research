# C1 combined book with CE-M1-R0 (amendment 3), read 2026-12-01 22:10 Sydney

Backtest 23e4a37b0107f2acb9c530144e40a325, project 40273524, launched 17:14 Sydney, status Completed (read once after
the QuantConnect suspension lifted). Shared USD 1M book: CE-M1-R0 unchanged with first claim on capital, C1 unchanged,
C1 entries skipped above 50% margin use, separate ledgers. Statistics from the algorithm's own C1S lines.

| | CAGR | Sharpe | max DD | worst 21 sessions |
|---|---|---|---|---|
| COMBO 2010-26 | +4.32% | 0.45 | -19.8% (Calmar 0.22, 855-session drawdown) | -11.2% |
| COMBO 2010-16 / 2017-22 | +2.88% / +7.49% | 0.34 / 0.68 | -17.1% / -19.8% | -11.2% / -8.1% |
| CE sleeve inside the book 2010-16 / 2017-22 / 2023-26 | +4.82% / +5.76% / +1.38% | 0.54 / 0.57 / 0.19 | -14.8% / -18.8% / -14.1% | -10.3% / -8.0% / -7.3% |
| CE-M1-R0 alone (522d33a0, chart) 2010-16 / 2017-22 / 2023-26 | +5.73% / +6.88% / +4.05% | | -24.9% overall | |

C1 sleeve: 1,027 trades, net -12,865 after 28,908 fees, risk per trade 4,548, 52% winners. In CE's 90 losing months
(CE -3,076,203) C1 made +5,307 in total and was positive in 42; monthly correlation CE vs C1 -0.03. Margin skips 0,
peak total margin 13.9%; C1 entries where CE held the same direction 153, opposite 5; errors 0.

Reading:
* C1 lost money inside the combined book (-12.9k) and gave no meaningful help in CE's losing months.
* The CE sleeve inside the combined book does NOT reproduce CE-M1-R0 alone (for example 2023-26 +1.38% vs +4.05%).
  The harness had to rebuild CE's daily bars from minute bars on 31,425 occasions because QC stops delivering daily
  bars for a contract once minute data is subscribed; that changes CE's inputs and fills. So this run is not a clean
  measure of combination effects, and the combined book underperforms CE alone (Sharpe 0.45 vs 0.59) partly for that
  reason. Mixing daily and minute strategies on the same contracts in one LEAN algorithm needs a different design.
* Verdict: C1 archived (in-sample pass, economically marginal standalone, negative in the combined book). No rescue.
