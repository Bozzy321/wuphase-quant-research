# FRONTIER-001 results (native LEAN, completed 2026-12-01 23:52 Sydney)

Registered in registration.md (237d446, data basis and reset amendment 149e6f4, both before any result) and
registration-breadth.md (98141aa). Diagnostic on inspected, selection-biased history: statistics from the first held
day (2010-07) to 2026-10-30, USD 1,000,000 in every run, QC data, fees plus 1 tick, whole contracts, micros, LEAN margin
model. Not permission to raise live risk. Raw per-run summaries: results/native-raw.txt (every number below comes from
the FR and C3 log lines of the named backtest). Research-node estimates: results/research-node-*.md.

## Harness checks
QC project 40276281, main ck 184483926 (CE-003 main plus exact replacements, src/mk_fr.py), wpra 47059511, wpc3
39572479, wpfr 65271726, wplib 173141160, wpce 34987195. M1-TV10 (83f3cc7e) reproduces CE-003 CE-M1-R0 exactly (final
2,503,317, 3,936 orders), B-TV10 (740bff42) reproduces CE-002 CAP BASE exactly (final 1,143,776, 22,360 orders), M1-R1
(3abb7d2e) reproduces CE-003 CE-M1-R1 (final 2,922,929). The 50% margin limit never bound in any run (held margin/equity
max 39% at 30% vol), LEAN issued no margin call, no order was invalid, the margin model never fell back.

## 1. Compounding frontier (native)
Stress: B1 = P(drawdown >= 50% within 120 months), 12-month block bootstrap of the run's own monthly returns (10,000
paths, seed 1); B2 = same with one random 24-month window at twice the volatility; B4 = the historical maximum drawdown
followed by a sign-reversed 2022. B5 (2008) not run: reserved history (DD-006).

| arm | CAGR | vol | Sharpe | maxDD | Calmar | longest underwater | monthly skew | worst 12m | costs/yr | margin max | B1 | B2 | B4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 5% | +2.79 | 5.13 | 0.56 | -13.0 | 0.22 | 756 | -0.15 | -12.3 | 0.53 | 6.7 | 0.0 | 0.0 | -23.3 |
| M1 10% | +5.66 | 10.10 | 0.60 | -25.2 | 0.23 | 754 | +0.05 | -23.9 | 0.97 | 13.2 | 0.2 | 3.2 | -43.1 |
| M1 15% | +7.96 | 14.94 | 0.59 | -36.7 | 0.22 | 1,253 | +0.01 | -33.6 | 1.38 | 19.8 | 2.5 | 17.2 | -57.9 |
| M1 20% | +10.19 | 19.81 | 0.59 | -47.0 | 0.22 | 1,282 | +0.02 | -43.2 | 1.77 | 26.4 | 10.0 | 37.0 | -68.7 |
| M1 25% | +11.70 | 24.54 | 0.57 | -55.6 | 0.21 | 1,322 | +0.04 | -51.4 | 2.16 | 32.6 | 23.6 | 56.5 | -76.7 |
| M1 30% | +12.99 | 29.16 | 0.57 | -64.9 | 0.20 | 1,334 | +0.04 | -58.3 | 2.53 | 39.2 | 39.2 | 71.2 | -83.5 |
| BASE 5% | +0.49 | 6.79 | 0.11 | -21.4 | 0.02 | 2,809 | +0.47 | -9.1 | 1.23 | 7.7 | 0.0 | 0.0 | -32.2 |
| BASE 10% | +0.66 | 13.25 | 0.12 | -34.7 | 0.02 | 2,707 | +0.59 | -18.0 | 2.22 | 14.4 | 5.1 | 21.2 | -51.9 |
| BASE 15% | +0.81 | 19.56 | 0.14 | -45.0 | 0.02 | 2,656 | +0.56 | -25.4 | 3.08 | 21.1 | 24.8 | 56.8 | -64.6 |
| BASE 20% | +0.01 | 25.62 | 0.13 | -55.0 | 0.00 | 2,845 | +0.55 | -32.6 | 3.91 | 25.7 | 54.1 | 81.3 | -74.1 |
| BASE 25% | -1.93 | 31.46 | 0.10 | -66.6 | -0.03 | 2,849 | +0.61 | -39.5 | 4.71 | 31.8 | 78.7 | 93.5 | -81.9 |
| BASE 30% | -3.63 | 37.14 | 0.09 | -75.9 | -0.05 | 4,055 | +0.66 | -44.9 | 5.51 | 39.3 | 91.6 | 98.2 | -87.9 |

Worst day / 21 / 63 sessions (%), M1: 5% -2.2/-5.8/-7.7; 10% -3.9/-9.6/-15.5; 15% -5.6/-13.9/-20.4; 20% -7.5/-18.0/-25.3;
25% -9.1/-21.5/-30.2; 30% -10.7/-24.8/-35.7. Correlation-to-one (B3), loss of a joint 3 sd day at the largest book: M1
4.9, 9.7, 14.7, 19.7, 24.4, 29.5%. Recovery after the maximum drawdown trough: M1 386 to 481 sessions; BASE 308 to 2,067.
Final wealth from USD 1M, M1: 1.58M, 2.50M, 3.58M, 5.04M, 6.31M, 7.63M; BASE: 1.10M, 1.14M, 1.18M, 1.05M, 0.75M, 0.56M.
Realised/target vol: M1 0.97 to 1.03; BASE 1.26 to 1.36 (BASE runs about 30% above its target at every level).
Native results are weaker than the research-node estimate (M1 Sharpe 0.57 to 0.60 against 0.69 to 0.74): next-open fills
and roll costs; the shape of both frontiers is the same.

## 2. Risk-control attribution, M1 at 10% (native, ex-ante risk re-matched where it moved more than 3%)
| arm | TV | ex-ante held % | CAGR | Sharpe | maxDD | Calmar | longest uw | skew | B1 | B2 | top 5% spells: share of positive P&L, kept |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline R0 | 0.10 | 9.05 | +5.66 | 0.60 | -25.2 | 0.23 | 754 | +0.05 | 0.2 | 3.2 | 0.33, 0.84 |
| IDM cap off, re-matched | 0.0919 | 9.06 | +5.89 | 0.62 | -23.3 | 0.25 | 1,122 | +0.05 | 0.1 | 2.6 | 0.34, 0.85 |
| R1 sizing (unmatched, +9% risk) | 0.10 | 9.84 | +6.64 | 0.64 | -24.9 | 0.27 | 1,240 | +0.07 | 0.1 | 3.7 | 0.34, n/a |
| notional cap off (risk within 3%) | 0.10 | 9.18 | +5.47 | 0.57 | -24.6 | 0.22 | 756 | -0.06 | 0.1 | 3.5 | 0.33, 0.85 |
| overshoot rule off, re-matched | 0.0800 | 9.10 | +4.65 | 0.49 | -34.4 | 0.14 | 1,373 | -0.12 | 0.8 | 6.8 | 0.34, 0.85 |
| R1 sizing at 15% | 0.15 | 14.52 | +9.11 | 0.62 | -36.6 | 0.25 | 1,243 | +0.08 | 2.7 | 19.6 | n/a |
Unmatched overshoot-off run (TV 0.10): held risk 11.3% (25% above the baseline), maxDD -42.0%, Sharpe 0.50.
BASE controls were measured only in the research-node estimate (results/research-node-controls.md): the forecast cap is
protective, the IDM cap costs about 0.2 points, nothing rescues BASE.

Reading. No control suppresses exceptional winners: the top 5% of holding spells earn a third of the positive spell P&L
and keep 84 to 85% of their peak in every arm. The IDM cap is the one control that costs return without buying
survival (at equal ex-ante risk, removing it adds about 0.2 to 0.3 points of CAGR, Sharpe 0.60 to 0.62, Calmar 0.23 to
0.25, same bootstrap survival; R1 at unit forecasts is R0 without the cap). The notional cap is neutral and is kept as
the solvency safeguard. The 1.5x overshoot rule is the control that buys survival: without it the monthly hold carries
stale size into volatility spikes, held risk rises 25%, and at matched risk Sharpe falls 0.60 to 0.49, maximum drawdown
deepens from -25% to -34% and the 2x vol shock impairment risk doubles (3.2% to 6.8%). This reverses the estimate,
which had found it neutral; the native result governs.

## 3. Exceptional-winner lifecycle (short; only what bears on the controls)
M1 at 10% (FR changes line): inside the top 5% spells, reductions driven by volatility scaling (36) or re-rounding
without a factor move (37) were followed by forward moves in the trade direction of +4.4 and +7.0 vol units over 20
sessions, the same as holding days (+4.3): the cuts did not anticipate the end of the move, and the contracts removed
would have earned about USD 2.1M more to spell end. Across all other spells volatility-driven reductions were neutral
(+0.6 vs +0.3 vol units at 60 sessions). So vol scaling inside winners is neither prescient nor harmful on average; the
cost is concentrated in the few largest trends, which no control here can identify in advance, and removing the
overshoot rule (which makes most of those cuts) costs more in survival than it returns.
BASE at 10%: its exits and resizes are forecast-driven (about 13,000 changes) and its positions lose on average after
them. In MOVES-001 major moves BASE earns more than M1 (+3.27M against +2.60M in move spans) but loses -3.15M on
ordinary days against M1's -1.09M: its problem is the bleed between trends, not winner participation. The A2-D policy
run (A2D-TV10) was not run natively after the reset; A2-D's lifecycle stands as in HORIZON-001.

## 4. Answers and recommendation
Higher exposure compounds an efficient stream and magnifies an inefficient one. M1's Sharpe (0.57 to 0.60) and Calmar
(0.20 to 0.23) barely move from 5% to 30% vol, costs stay at 0.5 to 2.5% a year, and its CAGR rises from +2.8% to +13.0%.
BASE (Sharpe 0.09 to 0.14, costs up to 5.5% a year, realised vol 30% above target) peaks at +0.8% near 15% vol and loses
money from 20%: leverage turns its inefficiency into ruin (P(50% drawdown in ten years) 54% at 20%).
For M1 survival is the binding constraint, not compounding. P(50% drawdown within ten years) is 0.2% at 10%, 2.5% at
15%, 10% at 20%; under the 2x vol shock 3.2%, 17%, 37%. A reversed 2022 after the worst drawdown takes 10% to -43%, 15%
to -58%, 20% to -69%. Underwater spells exceed 1,250 sessions (five years) from 15% upward.
Controls that suppress upside without buying survival: the IDM cap (remove it, i.e. use R1). Controls that buy
survival: the overshoot rule (keep). Neutral safeguards: notional cap and margin limit (keep; free insurance).
Recommended architecture on this evidence: M1 (12-month sign, monthly decision and hold), R1 sizing (no IDM cap), 1.5x
overshoot rule, 2x notional cap, 50% margin limit, at a 10% vol target. Native: CAGR +6.6%, Sharpe 0.64, maxDD -24.9%,
P(50% drawdown in ten years) 0.1% (3.7% under the 2x vol shock), reversed-2022 stress -44.5%, margin max 15.7%. 15% is
the ceiling for a reader willing to accept a one-in-five chance of halving under a volatility shock (R1 at 15%: CAGR
+9.1%, maxDD -36.6%, B1 2.7%, B2 19.6%, five-year underwater spell). The survival boundary sits between 10 and 15%;
12% is an interpolation, not a tested setting.
The 15 to 25% CAGR objective is not reachable on this stream: even 30% vol gives +13.0% with a 39% plain and 71%
shocked probability of halving. It needs a stream with more return per unit of risk. Breadth under the CE-002 rules at
USD 1M did not supply it (results/research-node-breadth.md: whole-contract granularity keeps the book at about 9 markets
and Sharpe fell to 0.51 in the estimate), so the next lever is capital per market or finer contracts, or new information,
not more leverage.

## Proposed LOG entries (not written to research/hypotheses/LOG.md)
* FRONTIER-001 (native): M1 risk-adjusted return flat from 5 to 30% vol (Sharpe 0.57 to 0.60); CAGR +2.8 to +13.0%;
  P(50% DD in 10y) 0.2/2.5/10/24/39% at 10/15/20/25/30% (2x vol shock 3/17/37/57/71%). BASE: CAGR peaks +0.8% at 15%,
  negative from 20%. Leverage compounds M1, magnifies BASE's inefficiency.
* FRONTIER-001 controls (native, matched risk): IDM cap costs about 0.25 points CAGR without survival benefit (use R1);
  1.5x overshoot rule buys survival (off: Sharpe 0.60 to 0.49, maxDD -25 to -34%); notional cap neutral. No control
  suppresses exceptional winners (top 5% spells keep 84 to 85% of peak in every arm).
* FRONTIER-001 breadth (estimate): XS-002 universe under CE-002 eligibility at USD 1M does not raise M1 Sharpe (0.74 to
  0.51); granularity, not the market list, caps independent bets at USD 1M.
