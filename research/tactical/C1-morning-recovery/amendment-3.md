# C1 amendment 3: risk budgets for the shared USD 1M book with CE-M1-R0 (2026-12-01, before any combined run)

Triggered by the registered pass of arm A (results.md). Fixed now, before building or running the combined test.
* One QC algorithm, one account, USD 1,000,000, 2010-01-01 to 2026-10-31.
* Structural sleeve: CE-M1-R0 exactly as CE-002 CAP M1 at USD 1M (project 40220870, backtest
  522d33a0e8bfdc14297edefce91b834a): same eligibility, sizing (its own volatility target), monthly decisions, contracts.
  It has first claim on capital and margin; nothing in it changes.
* Tactical sleeve: C1 arm A rules unchanged (0.5% of USD 1M per 1 sd per trade, open C1 risk at most 2.5% of equity,
  intraday only). Additional shared-book rule: a C1 entry is skipped (counted) if total margin used after the entry would
  exceed 50% of equity.
* Netting: both sleeves trade through the same account; when C1 trades a contract the structural sleeve holds, the
  account position nets; each sleeve's P&L is attributed from its own fills (sleeve ledgers), and the netted fills and
  saved commissions are reported.
* Reported: combined vs CE-M1-R0 alone (CAGR, Sharpe, max drawdown, Calmar), C1 sleeve P&L in the months CE-M1-R0 lost,
  correlation of monthly sleeve P&L by period, aggregate risk (sum of sleeve sd risk) and max margin.
* No success threshold is set for the combined run: it measures contribution and interaction; the decision on C1 rests
  on the prospective record.
