# CTA-WEEKLY-RISK-001 (confirmatory) registered 2026-11-28 before any run
Native LEAN, discovery period only. Reported for each run: realised vol, ex-ante portfolio vol (daily, from positions,
sigma and the 252-session correlation), max drawdown, worst day / 5 days / month, 1% and 5% daily CVaR, largest market
share of ex-ante risk, QC margin used / equity (mean, max), gross notional / equity, turnover and costs.
Runs (all from the frozen weekly challenger code, new settings only):
W1 frozen weekly (reference, unchanged).
W2 weekly + ex-ante risk guard: if the portfolio's ex-ante vol exceeds the ex-ante vol of the daily-target portfolio by
   more than 10% (the frozen buffer fraction), established positions are rebalanced that day. Keeps ex-ante risk
   consistent with daily sizing while allowing weekly execution.
W3-W6 robustness only: fixed rebalance weekday Tuesday, Wednesday, Thursday, Friday (first decision on or after that
   weekday each week). No weekday is selected from these results.
Daily controls verified active in every run: invalidation exits, A2-D slow exits, cap breaches, rolls, expiry checks.
