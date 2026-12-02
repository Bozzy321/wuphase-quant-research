# POL-PFD: post-FOMC announcement drift in Treasury futures (registered 2026-12-02, before any run)

Programme WuPhase POLICY-001 (mandate 2026-12-02). Simulation only. Registered before any backtest or research-node
look at FOMC-conditioned returns; parameters are round numbers taken from the source paper and fixed for the round.

## 30-second story
When the Fed surprises, the 2-year yield jumps on the day, but the rest of the curve keeps moving the same way for
weeks. Brooks, Katz and Lustig (NBER WP 25127, 2018/2019) show the drift builds over about 50 trading days after a
scheduled FOMC decision: retail bond fund investors extrapolate the new short-rate path slowly, redeem or buy funds for
weeks, and dealers with inelastic demand absorb that supply only as yields keep moving. We take the side of the
announcement day move and hold it for the 50 days the paper documents.

## Rules
* Opportunity: slow repricing of Treasury yields after scheduled FOMC decisions.
* Events: the 143 scheduled decision days 2009 to 2026 in src/fomc.py (federalreserve.gov calendars), plus Sunday
  2020-03-15, which replaced the cancelled 17-18 March 2020 meeting (treated as the March 2020 decision).
* Signal: change in the 2-year Treasury par yield (QC USTreasuryYieldCurveRate, quotes taken about 15:30 New York,
  after every statement release at 12:30, 14:00 or 14:15) from the prior session to the first session on or after the
  decision day. The paper sorts on the fed funds futures surprise, which QC does not carry; the 2-year change is the
  mandated market proxy for the same news. Yield up: short; yield down: long; unchanged: no position.
* Entry: next session open after the yield row for the event session is in the algorithm (order at 19:00 New York,
  daily bars). The delay between event session and entry is logged.
* Instruments: ZT, ZF, ZN, equal risk (one third of the sleeve budget each), contract chain by the DATAFIX roll rule
  (nearest quarterly contract, rolled 5 business days before first notice).
* Risk: each event opens a sleeve of 8% annualised volatility of current equity (8%/3 per instrument, ex ante, from a
  61-session EWMA of held-contract dollar moves). Sleeves overlap (about 1.6 active on average), so the book runs at
  roughly 10% when sleeves agree and nets to zero when they disagree. Positions are recomputed daily, rounded to whole
  contracts, traded only when the change exceeds max(10% of target, 0.5 contract) or the sign changes. Caps: notional
  2x equity per market, margin 40% of equity.
* Exit: each sleeve closes after 50 sessions (order at the 19:00 decision of its 50th session, filled next open).
  No stops, no signal exits.
* Costs: QC Interactive Brokers fee model, plus 1 tick slippage per contract on every fill, realistic open fills.
* Capital USD 1,000,000; dates 2009-07-01 to 2026-11-30; statistics from 2010-01-04.
* Reporting: net and gross CAGR, Sharpe, max DD, Calmar, worst periods, trades and contracts per year, costs, by
  period 2010-16, 2017-22, 2023-26, monthly returns for correlation with CE-M1-R1 (its monthly series in
  experiments/CE-003-structural-cta/results/CE-M1-R1-07066909.txt), event hit rate and P&L by event sign.

## Decision rule (fixed in advance)
Standalone is "meaningfully positive" if net Sharpe is at least 0.3 over the full window and net P&L is positive in at
least two of the three periods. Only then one combined run with CE-M1-R1 (risk budgets in combined-registration.md).
