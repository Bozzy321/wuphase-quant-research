# FRONTIER-001 CTA compounding frontier, risk-control attribution, exceptional-winner lifecycle (registered 2026-12-01)

Mandate 2026-12-01d part A sections 1, 2, 3 and 5. Track B, native LEAN on QC data, simulation only. Registered before
any FRONTIER run. Not permission to raise live risk; frozen candidates and shadow records are not touched.

## Status of the evidence
The 2010-07 to 2026-10 history is inspected; CE-M1 was selected from 13 variants on it. Every number here is diagnostic
and selection biased. No vol target is selected on this history; the question is the shape of the frontier and what each
control does, not which setting had the best CAGR.

## Harness
New QC project "WuPhase FRONTIER-001 (research)". Files are derived by exact replacements (src/mk_fr.py, spec in
src/fr_spec.json) from CE-003 main.py (ck 183590917), RA-001 wpra.py (ck 46671746) and CE-003 wpc3.py (ck 39175186);
wplib.py (ck 173141160) and wpce.py (ck 34987195) unchanged; wpfr.py new. Read back and checksummed in QC.
Changes: (1) CLIP, TARGET_VOL, IDM_CAP, MAX_NOTIONAL and BUFFER come from wpcfg (FR_CLIP 2.0, FR_TV, FR_IDMCAP 2.5,
FR_NOTIONAL 2.0, FR_BUFFER 0.10 by default), and wpra's and wpc3's 0.10 target follows FR_TV; (2) the margin safeguard
below; (3) LEAN margin calls are counted (the default liquidation is kept); (4) an optional FX signal mask (data
sensitivity only); (5) reporting (FR log lines). wpce keeps TV 0.10 and IDM cap 2.5 inside the eligibility rule, so the
CE-002 eligible set (fixed USD 1M, point in time, monthly) is identical in every arm.
Check: FR M1-TV10 must reproduce CE-003 CE-M1-R0 (313b96f6: final 2,503,317, 3,936 orders) and FR B-TV10 must reproduce
CE-002 CAP BASE 1M (97c12685) exactly; any difference is explained before anything else is read.

## Signals (unchanged)
M1: CE-M1-R0 = CE-002 CAP M1 (12-month sign, decided and held monthly, R0 sizing, mandatory daily actions).
BASE: CE-002 CAP BASE 1M, the A2-D multi-speed blend (20/60/130/260, forecast cap 2) traded daily with the 10% buffer,
R0 sizing, on the same eligible set. (The frozen A2-D adds a graduation exit policy; see section 3.)

## Identical in every arm
USD 1,000,000; QC data 2009-06-01 to 2026-10-31, statistics from the first held day; execution, fees plus 1 tick
modelled slippage, whole contracts, micros as in CE-002, LEAN futures margin model, daily mandatory checks (rolls,
expiry, forced flat on unpriced rolls, notional cap, monthly hold overshoot rule for M1).
Margin and solvency safeguards, identical across vol targets and counterfactuals:
 S1 notional cap: at most 2 x equity notional per market (existing rule; switched off only in the NCX counterfactual).
 S2 margin limit (new, inert at 10%: CE-003 max margin/equity was 13.2 to 15.7%): if the initial margin of the rounded
    target book exceeds 50% of equity, every target is scaled by the same factor and resized that day (also inside the
    monthly hold). Initial margin per contract from LEAN's margin model; fallback 10% of notional (counted).
 S3 liquidation: LEAN's default margin call liquidation is kept; margin calls and invalid orders are counted. There is
    no drawdown stop: an equity path that reaches a 50% drawdown is reported as capital impairment, not stopped.

## 1. Compounding frontier
Arms M1-TV05, 10, 15, 20, 25, 30 and B-TV05 to B-TV30 (FR_TV 0.05 to 0.30); everything else as above. All reported,
none selected. Metrics (FR and C3 log lines, src/fr_stress.py from the monthly returns): net CAGR, vol, Sharpe (no risk
free), Calmar, max drawdown with peak, trough and recovery sessions, five largest drawdowns, longest underwater, worst
rolling 12/36/60-month returns, worst day, 21 and 63 sessions, monthly skewness, margin/equity mean and max, notional
cap and margin limit binding, realised versus target vol, costs and 2x/3x slippage stress.
Stress scenarios (defined now; impairment = a drawdown of 50% or more):
 B1 block bootstrap of the arm's own monthly net returns, 12-month blocks, 10,000 paths of 120 months and of the sample
    length, seed 1: P(max DD >= 50%), P(max DD >= 30%), P(ending below start), CAGR p5 and p50.
 B2 2x vol shock: as B1, but in each path one randomly placed 24-month window has every monthly deviation from the
    sample mean doubled.
 B3 correlation-to-one: each day, the ex-ante one-day loss if every held position moves 1 sd against the book together
    (sum of |contracts| x sd / equity); reported: mean, p95, max, the loss of a joint 3 sd day at the largest book and a
    joint 2 sd 21-session move at the p95 book.
 B4 2022 replay: the arm's own 2022 monthly path, and its sign-reversed path (moves as large as 2022 but against the
    book), each applied at the trough of the arm's historical maximum drawdown; reported: combined drawdown.
 B5 2008 replay: NOT run. QC history before 2009-06 is reserved untouched history (DD-006); spending it on a frontier
    diagnostic would destroy it. It is run only if the coordinator explicitly releases that window.
Data basis (DD-008/008b): DATAFIX = True. The harness builds its signal and risk series from the contract its own roll
rule holds (CYCLE months, roll 5 business days before last trade or first notice), not from QC's continuous series. The
data-integrity session (research/data-layer/, commit fa2908b) found these held-contract signals clean in all 34 markets
audited and found that DD-008 does not touch this harness, so the frontier is run once on them; the FX mask (FR_FXMASK,
arms -FXM) is built but not run. No QC continuous setting is clean everywhere, so none is used.
Amendment (coordinator, 2026-12-01 after the reset mandate 2026-12-01e, before any result): judge complete systems;
keep the lifecycle part short (only what bears on which controls to keep); end with one recommended risk level and
control set, stated with its stress results.

## 2. Risk-control attribution (one control at a time, ex-ante risk re-matched)
Baselines M1-TV10 and B-TV10. Counterfactuals: M1-IDMX and B-IDMX (IDM cap off), M1-NCX and B-NCX (notional cap off;
margin limit kept), B-FCX (forecast cap off), M1-OVX (overshoot rule off: no resize inside the month unless mandatory),
M1-HD (monthly hold replaced by daily rescaling with the 10% buffer), B-BUF0 (rebalance buffer 0: trade whenever the
rounded target changes), M1-R1 and B-R1 (R1 sizing instead of R0). The forecast cap does not exist for M1 (sign), the
overshoot rule does not exist for BASE (daily). Re-matching rule: if a counterfactual's mean ex-ante held risk differs
from its baseline's by more than 3% (relative), it is rerun once with FR_TV = 0.10 x H_base / H_cf (4 decimals); that
rerun is the comparison; no further iteration. Also reported: each arm's monthly returns scaled to the baseline's
realised vol (hindsight, a reporting device).
Measured: exceptional-winner participation (the arm's own top 5% holding spells by P&L: share of positive spell P&L,
kept share = final / peak P&L, giveback; and P&L inside the largest 5% of MOVES-001 move episodes, a window set fixed
by prices and identical in every arm), monthly skewness, capture in major moves (MOVES-001 definitions: 60-session
moves of at least 2 sd, merged within 20 sessions, span to last qualifying date + 60; P&L in spans by direction, in the
development window, on ordinary days; alignment at start and +20), losses in bad periods (C3 crisis windows, worst
rolling 12 months), concentration (C3 conc), survival (B1 to B3) and recovery (drawdown durations).

## 3. Exceptional-winner lifecycle
Runs M1-TV10, B-TV10 and A2D-TV10 (POLICY "A2D", A2-D's registered policy parameters, on the same eligible set at
USD 1M; this is A2-D's rule at 1M, not the frozen BD2 run at USD 10M). For the five largest long and five largest short
holding spells of each: dates, P&L and peak, the most profitable stretch (maximum-gain contiguous window), position risk
(|contracts| x sd / equity, annualised) at entry, stretch start, stretch mean, stretch end and exit, classified rise
(end >= 1.25 x start), fall (<= 0.8 x) or hold; every change in contracts attributed to its main driver (largest log
change since the previous change among forecast, volatility, class weight, portfolio scale (IDM or R1 scalar), notional
cap, margin limit; "hold/round" if none moved by 2%; "signal" if the market lost its forecast or eligibility). Remaining
opportunity: forward move in the trade direction 20 and 60 sessions after every reduction and increase, in vol units,
against holding days of the same spells (control), and the dollar result to spell end of the contracts removed or added;
for the top 5% spells and for all others. No profit target or holding limit is introduced anywhere.

## 4. Answer
Plain statement of whether higher exposure improves geometric compounding after costs or magnifies an inefficient
stream, which controls suppress upside without buying survival, and a robust choice framed by the stress results, not
by the best historical CAGR. Proposed LOG entries go in results.md (LOG.md is not edited here).
