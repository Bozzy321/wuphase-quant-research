# POLICY-001 combined runs with CE-M1-R1 (registered 2026-12-02, before any run)

A combined run is made only for a policy strategy whose standalone result meets its registered decision rule.

* Book: one USD 1,000,000 account. CE-M1-R1 runs exactly as registered (CE-003 harness, project 40226658 code copied
  unchanged into a new project, its own 10% ex-ante risk target computed on total equity). The policy sleeve runs at
  its standalone registered risk (POL-PFD 8% per event sleeve; POL-PRE 1% daily per event; POL-DIV 10%), also on total
  equity. No rescaling of either for diversification; aggregate ex-ante risk is reported, not targeted.
* Netting: where both books hold the same market, the orders are netted per contract (one position per contract).
* Shared margin: one account; the policy sleeve's margin cap (40% of equity) is applied to the combined margin.
* Comparison: combined against CE-M1-R1 alone (backtest 07066909 / 71ba983d, same window), net CAGR, Sharpe, max DD,
  Calmar, worst periods, by period, correlation including in CE-M1-R1's losing months.
