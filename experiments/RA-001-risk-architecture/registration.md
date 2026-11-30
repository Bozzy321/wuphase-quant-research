# RA-001 Portfolio risk architecture comparison (registered 2026-11-30, before any code or run)

Question: does sizing from the actual desired exposure hold portfolio risk where intended, and separate intentional
conviction changes from unintended concentration, better than the current sign-based IDM sizing?
Common to all arms: BASE forecasts (the frozen multi-speed forecast F without the A2-D lifecycle policy, so sizing is the
only difference), same 20 markets, same execution and costs, starting capital 1,000,000 (mandate), data 2009-06 to
2026-10 (all inspected; this is a design comparison, not validation), daily decisions with the 10% buffer.
Arms:
 R0 current: n_k = a_k F_k k / sigma_k with IDM = 1 / sqrt(x'Cx) on x = a_k sign(F_k) (cap 2.5).
 R1 actual-exposure volatility target: desired risk weights w_k = a_k F_k / sigma_k; scale all by one factor so that the
    ex-ante volatility of w (covariance from 252-session correlations and current sigma) equals 10% x mean(|F|) / 1.0,
    i.e. conviction may move total risk in proportion to average forecast strength, but correlation clustering may not.
 R2 risk budget: equal ex-ante risk contribution per asset class (within a class, a_k F_k / sigma_k), total scaled to
    10% x mean(|F|).
 R3 = R0 plus a portfolio estimated-risk cap: if ex-ante held risk exceeds 15% (1.5x nominal), scale all positions to
    15% that day. Safeguard only.
Measured, each arm: realised vol and its dispersion (63-session rolling realised vol: share of time outside 7 to 13%),
ex-ante held risk mean and p95, attribution of ex-ante risk changes into forecast-strength, correlation, volatility,
rounding and drift components, largest market and class risk shares, turnover, costs, margin, net return and Sharpe
(information), max drawdown, worst 21 days.
Decision rule (fixed now): an arm is preferred to R0 if its share of time outside 7-13% realised volatility is lower AND
its p95 ex-ante held risk is lower AND its net Sharpe is not more than 0.05 below R0's. R3 is judged only as a
safeguard: cost of the cap (Sharpe change) and how often it binds. Nothing is adopted for A2-D; a preferred
architecture becomes the risk layer for new candidates.
Mandatory daily checks in every arm: notional cap, margin, expiry and rolls.
