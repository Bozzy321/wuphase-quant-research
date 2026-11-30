# CE-002 Capital-level portfolios (registered 2026-11-30, before any code or run)

Question: at 100k, 250k, 500k and 1M, which portfolios can be traded with QC's actual standard and micro contracts, and
what do margin, turnover, costs, realised risk and concentration look like natively?
Eligibility rule (point-in-time, applied at every monthly review, no performance input):
 1. Candidates: the 20 discovery markets, each represented by its finest QC-available contract (micro if QC has data:
    MES MNQ M2K M6E MJY M6B M6A MGC SIL MCL; otherwise the standard contract).
 2. Desired size at |F| = 1 under the arm's sizing with the trailing 252-session median dollar volatility per contract.
    A market is eligible if that size is at least 2 contracts.
 3. Diversification: keep at most two eligible markets per economic driver group (equity indices; rates; FX vs USD;
    precious metals; industrial metal; energy; grains). Within a group, prefer the market with the lowest dollar
    volatility per contract, then the earliest QC data start, then alphabetical (a fixed, non-performance order).
 4. Reallocation: class weights are recomputed over the eligible markets only (equal per class present, equal within
    class); IDM recomputed. Ineligible markets hold nothing; a market leaving eligibility is closed at the next review.
Arms: capital 100k, 250k, 500k, 1M with the rule above; reference: the full 20-market design at 1M (micros allowed,
no eligibility filter). Forecast: BASE multi-speed and, separately, M1 (12-month sign, monthly), both existing rules,
no new parameters. Execution and costs: harness model. Data 2010 to 2026-10 (inspected; diagnostic, not validation).
Measured: markets held over time, margin/equity mean and max, contracts and turnover, costs as % of equity, realised vol
vs target, largest risk share, rounding error, net return (information), drawdown.
Decision: a capital level is "viable" if median rounding error is below 0.25, margin/equity max is below 30%, realised
vol is within 7-13% for at least 80% of 63-session windows, and annual costs are below 1.5% of equity. Viability is an
implementation finding, not a performance claim.
