# XS-001: independent return sources at USD 1M, standalone and combined with trend (registered 2026-12-01, before any code is run)

Mandate 2026-12-01 s2, s5, s6. Track D. Native LEAN on QC's own futures data. No optimiser, no Object Store, no
parameter search: every number below is fixed here, taken from a published rule or from an existing WuPhase
registration, and is not changed after results are seen. Status of evidence: QC 2009-2026 history is already inspected
for trend; for carry and relative value it has not been used by WuPhase before, but it is still in-sample history, so
results are diagnostic, not validation.

## Common harness (QC project "WuPhase XS-001 independent sources (research)", main.py plus xcfg.py per arm)
* Capital USD 1,000,000; IB brokerage model, margin account; QC fees; slippage 1 tick per contract per side (harness
  TickSlip, same for rolls). Data START 2009-06-01, END 2026-10-31; statistics from 2010-07-01 for every arm.
* Universe: the 20 discovery markets ES NQ RTY NKD ZT ZF ZN ZB 6E 6J 6B 6A GC SI HG CL NG ZW ZC ZS. Each market is
  traded in its finest candidate contract under CE-002 amendment 1 item 1 (micro MES MNQ M2K M6E MJY M6B M6A MGC SIL MCL
  if its listed month start plus 63 sessions has passed, it has at least 63 own daily bars and the median daily volume
  of its target contract over the prior 63 sessions is at least 1,000; otherwise the standard contract), reviewed at the
  first decision of each month. Signals and risk always come from the standard contract; a micro's size uses the
  notional ratio of the two target contracts (CE-002 rule).
* Contract selection and rolls: harness rule (cycle months, roll 5 business days before expiry, or before first notice
  for physical delivery classes; never roll into an unpriced contract; forced flat at the roll date if still unpriced).
* Price series per market stitched from the contract the roll rule selects (harness DATAFIX). Risk: EWMA variance of
  daily dollar returns per contract with weight 1/61 (harness A_BASE), used after 60 observations. Correlation: 252
  sessions of vol-standardised returns (missing as 0), identity before 60 rows.
* Sleeve sizing (RA-001 R1 form): for a sleeve with signed risk-unit vector d, scale K = TV_s x equity / sqrt(252) /
  sqrt(d'Cd); contracts n_k = K d_k / sd_k. Sleeves in one arm are netted per market before rounding.
* Risk allocation: total target volatility 10%. With N sleeves each sleeve gets TV_s = 10% / sqrt(N) (equal risk
  budgets, sized as if the sleeves were uncorrelated; realised volatility is reported, not re-targeted).
* Daily mandatory checks: rolls and expiry; per-market notional at most 2 x equity (harness MAX_NOTIONAL); portfolio
  ex-ante volatility of the target book above 1.5 x the arm's total target scales the whole book down to the target
  (harness 1.5x rule); estimated margin after trading above 40% of equity scales the whole book down to 40%. Cash
  reserve: equity minus margin used, reported (mean and minimum share); QC pays no interest on idle cash.
* Trading: whole contracts (round to nearest); trade a market when |target - held| > max(10% of |target|, 0.5
  contract) (harness buffer), on a sign change, or when a check forces it.

## Sleeves
* T12 (trend reference inside the harness): 12-month sign (sign of the 252-session change), frozen at the first
  decision of each month (H-SLOWFREQ M1 signal), class-equal weights over the six classes (equity, rates, fx, metals,
  energy, ags), equal within class, all 20 markets (no CE eligibility filter: CE-002 eligibility is defined for a whole
  capital, not a sleeve). This is the REF M1 design, not CE-M1-R0; CE-M1-R0 (QC project 40226658, backtest
  6acf7bd5c4aeeabc6726b119bfc68349) is the external trend reference for correlations and trend-loss months, and the
  T12 to CE-M1-R0 daily correlation is reported so the reader can judge the proxy.
* CXS (carry, cross-sectional, primary carry arm; Koijen et al. 2018): daily carry per market = (P_near - P_next) /
  P_next x 365 / days between the two expiries, near = the contract the roll rule selects, next = the following cycle
  contract, both with a close in the last 5 sessions. Signal = mean of the last 252 daily carry values (the paper's
  carry 1-12, which removes seasonality; at least 126 values required) divided by the market's annualised volatility in
  percent of price (risk-adjusted carry, because positions are in risk units). Carry classes: equity (4), rates (4), fx
  (4), commodities (8). At the first decision of each month, within each class with at least 2 markets: weight = rank -
  mean rank, each class vector normalised to unit ex-ante volatility (d_c'Cd_c = 1), classes summed with equal weight.
* CTS (carry, time series, secondary): sign of the same 12-month mean carry (raw, not risk-adjusted), monthly, class
  equal over the four carry classes, equal within class.
* RV (relative value, Gatev, Goetzmann and Rouwenhorst 2006 in risk units): pairs fixed for economic reasons
  (relative-value/economics.md): ZT/ZF, ZF/ZN, ZN/ZB, ZC/ZW, ZS/ZC, GC/SI, 6E/6B. Spread index S = cumulative sum of
  (z_a - z_b), z = daily dollar return / prior EWMA dollar volatility. Z = (S - mean) / sd over the last 252 values.
  Open long spread (long a, short b) when Z <= -2, short spread when Z >= 2; close when Z crosses 0 or after 126
  sessions; reopen allowed when the rule fires again. Each open pair targets daily dollar volatility
  TV_s x equity / sqrt(252) / sqrt(7) with equal-volatility legs: leg size u / sd per leg, u = pair target /
  max(0.25, sqrt(2 - 2 rho_ab)) using the 252-session correlation. Decided daily.
* Value (5-year reversal): not run (value/economics.md: too few independent observations on QC data).

## Arms (all USD 1M, one run each)
| arm | sleeves | per-sleeve target |
|---|---|---|
| S-T12 | T12 | 10% |
| S-CXS | CXS | 10% |
| S-CTS | CTS | 10% |
| S-RV | RV | 10% |
| B-TC | T12 + CXS | 7.07% each |
| B-TCR | T12 + CXS + RV | 5.77% each |
The combined books are the primary combination evidence; standalone returns are never added.

## Reported
Net CAGR, volatility, Sharpe (no cash yield), max drawdown, longest underwater spell, by period (2010-12, 2013-16,
2017-19, 2020-22, 2023-26) and full; costs per year (fees plus modelled slippage), contracts per year; margin/equity
mean and max, cash reserve mean and minimum; rounding (median |round(n) - n| / |n| and share of nonzero targets that
round to zero); risk-check events. Correlation of daily and monthly returns with CE-M1-R0 and with S-T12: full sample,
by period, rolling 252 sessions (min, median, max), and downside correlation (months when CE-M1-R0 lost); mean monthly
return in CE-M1-R0's losing months; crisis windows as in CE-003 (August 2011, July to December 2014, August 2015,
October to December 2018, February to April 2020, calendar 2022, April 2025). Combined books against S-T12 at the same
total target: CAGR, Sharpe, drawdown depth and recovery.

## How results are read
No arm is adopted on this history. A source is "worth a prospective record" only if it is positive net of costs over
the full window, its correlation with CE-M1-R0 is below 0.3 in every period, and the combined book improves Sharpe over
S-T12 without a deeper max drawdown. These are reading rules, not parameters: nothing is re-run to meet them.
