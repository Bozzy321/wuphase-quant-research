# RA-001 amendment 1 (2026-11-30, before any code or run): units, definitions and reporting

1. Units (checked against the harness code). The risk estimate per market is sd_k = dollar volatility per contract
   (EWMA of daily dollar P&L per contract, multiplier included). The correlation matrix C comes from daily returns
   divided by the previous day's sd (unitless z), 252 sessions. Forecasts F are already in volatility units. So:
   contracts n_k = (dollar risk wanted for market k) / sd_k, and portfolio dollar volatility = sqrt(v' C v) with
   v_k = n_k x sd_k. Volatility enters once (in sd_k); forecasts are never divided by volatility again. This applies to
   every arm.
2. R1 actual-exposure targeting. Desired risk weights d_k = a_k x F_k (a_k = class-equal weights). Scale K chosen daily
   so that K x sqrt(d' C d) = 0.10 x equity / sqrt(252) x min(mean |F| over held markets, 2). Intentional conviction
   (average forecast strength) moves total risk; correlation clustering does not, because C is applied to the actual
   signed exposures. Reported decomposition per day: intended risk = 0.10 x min(mean|F|, 2); concentration factor =
   sqrt(d'Cd) / sqrt(sum d_k^2) (above 1 means correlated exposures; below 1 diversifying); held/intended ratio.
3. R2 equal risk contribution by class. Class block b_c = vector of d_k within class c. Find non-negative class scales
   s_c so each class has equal risk contribution s_c x b_c' C x / sqrt(x' C x), x = sum s_c b_c, by the standard
   iterative algorithm (100 iterations, tolerance 1e-6). Negative or zero contributions (a class hedging the rest):
   ERC with non-negative scales is then infeasible; fall back that day to inverse-volatility class scaling
   (s_c proportional to 1 / sqrt(b_c' C b_c)) and log it. Total scaled as in R1. Hedges are allowed and not removed.
4. R3 cap: safeguard only. Reported: share of days binding, Sharpe change, worst 21-session loss change. It is not
   expected to prevent realised losses; gaps and correlation jumps can exceed any ex-ante estimate.
5. Reporting added (all arms): intended risk vs held ex-ante risk (mean, correlation, p95 ratio); realised 63-session
   vol band share (registered criterion); worst day, worst 21 sessions, CVaR1; margin/equity mean and max; largest
   market and class risk share; contracts traded and costs. Starting capital 1,000,000 for every arm (harness CAPITAL
   switch); A2-D itself is not modified.
