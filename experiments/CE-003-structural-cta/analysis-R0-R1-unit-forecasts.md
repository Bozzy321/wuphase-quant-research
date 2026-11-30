# Are R0 and R1 equivalent at unit forecasts? (written 2026-11-30 before any CE-003 run)

Setting: the M1 forecast is F_k = sign of the 252-session change, so |F_k| = 1 for every live market (0 only if the
price is exactly unchanged over 252 sessions). a_k are class-equal weights over the frozen eligible set, sd_k the
EWMA dollar volatility per contract, C the 252-session correlation of z returns, E current equity, TV = 10%.

R0 (harness): n_k = a_k F_k x TV E / sqrt(252) x IDM / sd_k, with IDM = min(2.5, 1 / sqrt(x'Cx)) and x_k = a_k sign(F_k).
R1 (RA-001 amendment 1): d_k = a_k F_k, K = TV E / sqrt(252) x min(mean |F|, 2) / sqrt(d'Cd), n_k = K d_k / sd_k.

With |F_k| = 1 for all k: x = d, mean |F| = 1, so R1's K equals TV E / sqrt(252) / sqrt(x'Cx), and R0's scale equals
TV E / sqrt(252) x min(2.5, 1 / sqrt(x'Cx)). The two target vectors are identical except when 1 / sqrt(x'Cx) > 2.5,
where R0 is capped and R1 is not; then every R1 target is larger by the same factor (1 / sqrt(x'Cx)) / 2.5. The sign
based IDM of R0 is not an approximation at unit forecasts: the signs ARE the exposures. R1's gain in RA-001 came from
BASE forecasts of varying strength, where R0's IDM ignores magnitudes; that mechanism is absent here.

Where the implementations can still differ (by construction of the code, checked line by line):
1. IDM cap: R0 caps at 2.5, R1 has no cap. This is the only systematic difference. It binds when the signed book is
   strongly diversifying or hedged (for example long bonds and short equities with negative correlation, or many
   classes with low correlation). Expected: binding on some share of days, raising R1's gross exposure on exactly those
   days.
2. Zero forecasts: if some F_k = 0, mean |F| < 1 scales R1 down while R0 is unchanged. Practically never (exact
   unchanged price over 252 sessions).
3. Missing risk or correlation: R0 computes its IDM over all keys (a market without a volatility estimate still enters
   x) and uses IDM 1 when C is unavailable; R1 drops markets without a volatility estimate and uses the identity matrix
   when C is unavailable. Only in the first months of data or for a newly added contract.
4. Not different: correlation (same C), driver cap and eligibility (arm independent by construction: sign free IDM at
   the fixed registered capital), notional cap (same clip), whole contract rounding (same rule; it only amplifies an
   upstream difference, and a target near a half contract can round differently after a tiny one), the 1.5x overshoot
   rule and the monthly hold (both compare held contracts with the rounded target, so they act differently only when
   targets differ), the 10% buffer (it uses the |F| = 1 position, which differs only through item 1).
5. Path dependence: once one order differs, equity differs, and every later target differs by the equity ratio even
   when items 1 to 3 are silent. Day by day differences are therefore measured counterfactually on the same state
   (both targets from the same book, forecasts, C, sd and equity), and the realised runs are compared separately.

Prediction: CE-M1-R1 equals CE-M1-R0 on every day where the IDM cap does not bind; on capped days R1 holds more
contracts. Any other source of difference would be a code finding to explain.
