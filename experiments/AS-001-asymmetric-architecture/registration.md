# AS-001 Asymmetric exposure, profit recycling and capital preservation (registered 2026-11-30, before any run)

Question: should long and short exposure do different jobs (longs for capital growth, shorts for protection and
selective bearish opportunity), and can partial profit-taking or recycling improve compounding without destroying the
winner tail? Judged at the portfolio level, not by standalone profitability of each sleeve.

## Stage 1: research node (exploratory, risk units, 20 markets, 2010-2026, inspected)
Common direction source: the BLEND20-260 sign (same as H-PAYOFF-001), plus the 12-month sign for a slow variant.
All arms scaled to the same point-in-time ex-ante portfolio risk (trailing 63-session realised covariance, lagged),
not full-sample matching. Costs 0.02 per unit of risk turnover; drift, carry and financing reported separately where
the data allow (carry from QC futures term structure is a later step and is labelled absent here).
Arms (fixed now; 80/20 is a representative hypothesis, not optimised, and not a claim about any manager):
 A0 symmetric: longs and shorts with equal risk weight (current design).
 A1 long-only with flat: shorts replaced by zero.
 A2 80/20: total risk split 80% to long signals and 20% to short signals (each side scaled to its budget daily).
 A3 conditional protective shorts: shorts only in equity indices and only when the portfolio's long exposure is above
    half its budget; size up to 20% of risk (protection, not a bearish bet).
 A4 dynamic defensive: as A1, but long risk halved while the equity-index slow direction is down (cash otherwise).
Profit policies (applied to A0 and A2 only, fixed): P0 uncapped; P1 take one third off when an episode's open profit
reaches 3 entry-volatility units, keep the core; P2 trailing reduction: halve size after a giveback of 2 units from the
episode peak, exit at 4; P3 = P1 with released risk redistributed to other open positions; P4 = P1 with released risk
held as cash. Thresholds are round numbers fixed here, not searched.
Measures: CAGR, max drawdown, Calmar, downside volatility, longest recovery, rolling 3/5-year returns, worst month and
quarter, crisis episodes from the fixed AQR episode list, turnover, and for shorts: contribution to portfolio covariance,
return in the worst 5% of months for the long sleeve, and drawdown recovery speed. Profit policies: maximum favourable
excursion captured, giveback, winner participation (share of the top 5% episodes' P&L retained), opportunity cost.
Key comparison: does any short sleeve (A0's shorts, A3) improve portfolio compounding versus simply holding less gross
exposure (A1 at the same realised drawdown)?
## Stage 2 (only if Stage 1 shows a portfolio-level benefit beyond reduced exposure): native LEAN at 1,000,000, whole
contracts, harness execution and costs, registered separately before running. A2-D is not modified.
