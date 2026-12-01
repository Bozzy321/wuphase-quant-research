# FRONTIER-001 results (status 2026-12-01 20:40 Sydney)

Registered in registration.md (237d446, amended 149e6f4 before any result) and registration-breadth.md (98141aa).
Diagnostic on inspected, selection-biased history (2010-07 to 2026-10). USD 1M in every arm. No live risk implied.

## What exists
* Research-node ESTIMATE of the frontier, both signal families, 5 to 30% (results/research-node-estimate.md).
* Research-node ESTIMATE of one-at-a-time control removals at matched ex-ante risk (results/research-node-controls.md).
* Native LEAN harness built and checksummed in QC project 40276281 (main ck 184483926, wpra 47059511, wpc3 39572479,
  wpfr 65271726, wplib 173141160, wpce 34987195; cfgs src/fr_cfgs.json). No native backtest has run yet: the
  organisation's single backtest node was held by other sessions, then QC suspended the account at 19:03 Sydney.
* Breadth arm: registered; its research-node run was started at about 19:00 and its output has not been read. A
  rules-compliant importable version is ready (src/fr_breadth.py, bdc7ec0).

## Answers (on the estimate; native runs to confirm)
1. Higher exposure compounds an efficient stream and magnifies an inefficient one. M1 (12-month sign, monthly) keeps
   Sharpe 0.69 to 0.74 and Calmar about 0.3 at every vol target, with costs 0.3 to 1.5% a year, so its CAGR rises almost
   in proportion: +3.4, +7.0, +9.6, +12.1, +14.7, +16.8% at 5 to 30%. BASE (multi-speed, daily) has Sharpe 0.18 and
   costs 1 to 4.7% a year; its CAGR peaks near 15% vol (+1.8%) and turns negative at 25% (volatility drag plus costs).
2. The limit for M1 is survival. Probability of a 50% drawdown within ten years (12-month block bootstrap / with a 24
   month 2x vol shock): 10% vol 0% / 1%; 15% 0.7% / 10%; 20% 4% / 28%; 25% 11% / 45%; 30% 23% / 60%. A reversed 2022
   after the worst historical drawdown takes 15% vol to -54% and 20% to -65%. Max drawdown -32% at 15%, -42% at 20%,
   with a 750-session underwater spell either way (2018 to 2020).
3. Controls (M1, matched risk): none suppresses exceptional winners (top 5% spells earn about 48% of positive spell P&L
   and keep about 80% of their peak in every arm). The IDM cap is the one control that costs return without buying
   survival: removing it (identical to R1 at unit forecasts) adds about +0.4 points of CAGR at equal ex-ante risk,
   Sharpe 0.74 to 0.77, Calmar 0.33 to 0.36, same bootstrap survival. The notional cap, the 1.5x overshoot rule and the
   monthly hold are neutral (keep the notional cap: it is the solvency safeguard and removing it slightly hurts). For
   BASE the forecast cap is protective (off: Sharpe 0.18 to 0.09); no control rescues BASE.
4. Recommendation (to be confirmed natively): the strongest survivable architecture on this evidence is M1 at a 15%
   vol target, R1 sizing (no IDM cap) with the notional cap, monthly hold and margin limit kept: estimated CAGR about
   +10% net, max drawdown about -32%, 50% drawdown risk within ten years about 1% (10% under a 2x vol shock). 20% is the
   ceiling (CAGR about +12%, but 28% impairment risk under the vol shock). 15 to 25% a year is not reachable on this
   stream without an unacceptable impairment risk; it needs a stream with more Sharpe per unit of risk (breadth, new
   information), not more leverage. Drop BASE as a compounding engine.

## Proposed LOG entries (not written to research/hypotheses/LOG.md)
* FRONTIER-001 (estimate): M1 risk-adjusted return flat from 5 to 30% vol; CAGR scales with risk; survival binds at
  15 to 20%. BASE: leverage magnifies an inefficient stream (CAGR peaks near 15% vol). Native confirmation pending.
* FRONTIER-001 controls (estimate): IDM cap costs about 0.4 points of CAGR at matched risk without survival benefit;
  notional cap, overshoot rule, monthly hold neutral; BASE forecast cap protective.
