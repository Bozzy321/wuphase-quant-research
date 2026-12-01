# HORIZON-001: forecast-horizon consistency (definitions, committed before any outcome is computed)

Mandate 2026-12-01c sections 3, 5 and 7. Research node (project 40208954, own notebook horizon001.ipynb), QC data only,
simulation only, no Object Store, no optimiser. Read-only use of existing backtests. Exploratory: the 2010-2026 history
is inspected and A2-D was developed on it, so nothing here is a validation. JP225 discretionary research is excluded.
Every number below is fixed now; nothing is searched. Where a rule needs a constant it is a round number or an existing
registered value (harness, RA-001, ENTRY-001), named at its point of use.

## Populations (common entries)
* A2-D: BD2, project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102 (USD 10M), episodes from the unchanged
  research/node2/mvm.py ledger (flat to flat or sign flip; P&L = fills minus fees; open episodes marked at their own
  contracts' last close).
* CE-M1-R0: project 40220870, backtest 522d33a0e8bfdc14297edefce91b834a (USD 1M).
* BASE: CE-002 CAP BASE, project 40220870, backtest 97c1268539613ba54c747b34418e5672 (USD 1M), if the order read
  completes; same treatment.

## Data and units
20 markets, QC continuous futures (BACKWARDS_PANAMA_CANAL, LAST_TRADING_DAY), daily OHLC as ENTRY-001 (e1_core eload).
sd_t = EWMA (alpha 1/61) of squared close changes, including day t (harness definition). Vol unit = price move / sd at
the reference date. Decision at the close of bar t (bar t0 = last bar on or before the episode decision date d0;
t1 = last bar on or before the exit decision date d1); execution at the next open O[t+1].
Periods: 2010-16, 2017-22, 2023-26 (to 2026-10-30).

## Point-in-time forecast reconstruction (harness formulas)
f_h = (C_t - C_{t-h}) / (sd_t sqrt h), h = 20, 60, 130, 260 bars of that market. F = clip(1.5676 x mean f_h, +-2) (the
A2-D blend). Fs = clip(1.3566 x mean(f130, f260), +-2) (A2-D slow forecast). T12 = sign(C_t - C_{t-252}) (the 12-month
thesis; M1's forecast). Component contribution to the blend in the trade direction s: c_h = s x 1.5676 / 4 x f_h.
Reconstruction fidelity is reported (share of entries with sign(F_t0) = s for A2-D and BASE, sign(T12_t0) = s for M1).

## Question 1: what generated the thesis, how long that information predicts, what closed the position
Entry thesis (A2-D, BASE): carrier = component with the largest c_h (fast f20, medium f60, slow f130 or f260); number of
components agreeing with s; whether T12 = s. M1: the thesis is T12.
Predictive horizon of each piece of information: baseline over all valid market-days 2010-2026, direction = sign of the
signal (f20, f60, f130, f260, F, Fs, T12), outcome = d x (C[t+k] - O[t+1]) / sd_t minus 3 ticks / sd_t, k = 1, 5, 20,
60, 120. Mean and month-block bootstrap 95% interval (2,000 reps, seed 20261201), by period. This is ENTRY-001's
environment baseline extended to each component.
Exit cause, first match (A2-D):
 E1 FORCED: an order tagged "forced" for that market at the exit decision date.
 E2 STRUCTURAL (A2-D mandatory slow exit): reconstructed graduation before t1 (first bar with age >= 21 bars and
    s (C - C_t0) / (sd_t0 sqrt 21) >= 1) and sign(Fs_t1) != s.
 E3 BLEND SIGN: sign(F_t1) != s. Driver = the component with the most negative change c_h(t1) - c_h(t0), reported as
    fast (20), medium (60) or slow (130, 260).
 E4/E5/E6 (sign(F_t1) = s): reconstructed target n = a x FP x 0.10 / sqrt(252) x TPV x IDM / (sd x multiplier), where
    FP is the policy forecast (for a graduated A2-D position FP = s max(|F| if F agrees, 0.5)), a = class weight
    1 / (classes x markets in class) over markets with a forecast, IDM = min(2.5, 1 / sqrt(x'Cx)) with x = a x sign(held
    position, else F) and C the correlation of the last 252 daily normalised returns (union calendar, missing = 0),
    TPV = capital plus cumulative close-to-close marks of the strategy's own book scaled so the end value equals the
    ledger total. Calibrated prediction n_c(t1) = q0 x n(t1) / n(t0).
    E6 UNEXPLAINED if |n_c(t1)| >= 1 (the reconstruction says the position should still hold at least one contract).
    Otherwise the fall of ln|n| from t0 to t1 is split into the forecast part ln(|FP_t1| / |FP_t0|) and the scale part
    ln(S_t1 / S_t0), S = a x IDM x TPV / (sd x multiplier): E4 FORECAST FADE if the forecast part is the more negative,
    else E5 RISK RESCALE, which is split further by its largest negative piece (IDM, volatility, class weight, capital).
 BASE: the same without E2. M1: E1, then E2' STRUCTURAL if T12_t1 != s, else E5' RISK, ROUNDING OR ELIGIBILITY.
Slow thesis at exit: T12_t1 = s (and sign(Fs_t1) = s, reported).
After exit: post_k = s (C[t1+k] - O[t1+1]) / sd_t1 (gross), k = 5, 20, 60. Exit value EV_k = post_k minus the pooled
matched control (ENTRY-001 amendment 2: same market, direction s, T12 and volatility tercile at the control date, all
bars t1+6 .. t1+252, pooled). EV > 0 means the market continued in the old direction more than at a random date in the
same environment: the exit gave up value.

## Question 2: same entries, different management
Common to all families: entry at O[t0+1]; 1 risk unit = USD 1,000 per entry-date daily sd (exposure e = 1 at entry; a
USD 1M book at 10% vol has 6.3 such units of daily risk); fractional contracts for every family; decisions at the close,
execution at the next open; daily P&L = e_old (O_t - C_{t-1}) + e_new (C_t - O_t) in USD per price point x 1,000 /
sd_t0. Costs, identical for every family: 1.5 ticks plus the QC fee per contract (2.15 equity index, 2.47 otherwise)
per side on every change of exposure, and each held position pays 2 sides x |e| at a rate of (contract months a year)
/ 252 per held session for rolls. Open positions at 2026-10-30 are marked there.
 (a) ACTUAL: e_t = q_t / q0 from the strategy's actual position path (parent-equivalent contracts) until its exit.
 (b) FIXED HORIZON: e = 1 for H sessions (exit decided at the close of t0 + H), H = 5, 20, 60, 120, all reported.
 (c) STRUCTURAL INVALIDATION: e = 1 until the first close t >= t0 with T12_t != s (exit at the next open). Entries with
     T12_t0 != s therefore hold one session; (c) is also reported on the T12-aligned subset.
 (d) INDEPENDENT PORTFOLIO RISK: exit as (c); size e_t = (sd_t0 / sd_t) x g_t, g_t = min(1, 9.45 / sigma_t), sigma_t =
     sqrt(x'Cx) of all open (d) positions (x = net current-vol risk units per market, C = 252-session correlation,
     refreshed every 21 sessions); 9.45 units = 15% annual on USD 1M (RA-001 R3 safeguard level); 10% buffer (a
     position is resized only when |target - held| > 0.1, the harness's buffer).
Reported, per family and period of the P&L date: net and gross USD a year, costs, risk-unit sessions a year, net USD
per 1,000 risk-unit sessions, annualised vol and Sharpe of the daily aggregate series, max drawdown; difference against
(a) with a month-block bootstrap 95% interval for the annual P&L difference and the Sharpe difference; per-episode
mean net vol units by entry period. No minimum holding period is searched; the horizons are fixed above.
Dominance (fixed now): a family dominates (a) if its net Sharpe exceeds (a)'s in all three periods and the full-sample
Sharpe-difference interval excludes zero. Only then is a native USD 1M test described (not run).
Multiple comparisons: 7 alternatives x 3 periods x up to 3 populations; about 3 of 63 intervals exclude zero by chance.

## Question 3: attribution (closed episodes; open episodes reported separately)
Per episode (vol units at entry size unless stated): La = actual path marks, Lc = constant entry-size marks over the
same holding period, MFE = best cumulative mark of the actual path (>= 0), m60 = s (C[t0+60] - O[t0+1]) / sd_t0 (the
market's move over the thesis horizon H* = 60 sessions, ENTRY-001's horizon of clear trend value), maxq/q0.
Losers (fill P&L < 0), first match:
 L1 execution friction: actual path gross marks >= 0.
 L2 excessive exposure: maxq >= 2 q0 and Lc > 0.5 La (at constant entry size the loss would be less than half).
 L3 profit giveback: MFE >= 1.
 L4 incorrect direction: m60 <= -1.
 L5 economically unattractive opportunity: -1 < m60 < 1 (no meaningful move either way over the thesis horizon).
 m60 >= 1 (the thesis paid over 60 sessions and the trade still lost):
 L6 poor entry timing: the close path from entry reached -1 before +1 and before the exit.
 L7 premature exit: closed by a non-forecast cause (E1, E2, E5, E6 or M1's E5').
 L8 incompatible holding horizon: closed by the forecast (E3, E4; M1 E2').
 Overlay R repeated expenditure on an unresolved opportunity: same market and direction re-entered within 28 calendar
 days of a losing episode (mvm rep flag) and m60 < 1; cross-tabulated with L1-L8, not a separate first-match bucket.
Winners (fill P&L > 0), first match: W1 large-move capture (at least half of the held days inside a same-direction
mvm opportunity window: |120-session move| >= 2 vol units, fixed rule); W2 environment-supported (pooled matched control
over the episode's own holding length > 0); W3 idiosyncratic (otherwise). For each: capture = final marks / available
move (best s (C - O[t0+1]) / sd_t0 over max(holding, 60) sessions), giveback = MFE - final, exit cause, slow thesis at
exit, post-exit move. Missed opportunities and flat periods: share of opportunity-window days flat or opposite, and
P&L inside versus outside the windows, for (a) and each family. No winner characteristic is turned into a filter.

## Question 4: method checks
 S1 synthetic random walks (no market data; run locally like ENTRY-001's calibration): 20 markets, Student t(4)
    innovations with GARCH(1,1) volatility and a class factor (within-class correlation about 0.3), opens = previous
    close plus noise. 10 seeds.
 S2 real-data block bootstrap (node): per market daily increments (O - C_prev, H - O, L - O, C - O in units of the
    previous sd) resampled in calendar-month blocks, the same months for every market (cross-market dependence and
    within-month dynamics kept, trends longer than a month destroyed). 10 seeds.
 On each surrogate: mechanical entries at every sign change of F (from 2010), (a') mechanical blend management (hold
 while sign(F) = s; once graduated, while sign(Fs) = s: the A2-D rule without sizing), (b), (c), (d) as above, gross
 and net. Reported: family minus (a') annual P&L and Sharpe with intervals, share of intervals excluding zero, and the
 exit value EV_20 and EV_60 of (a') exits. A method that shows systematic differences or exit value on S1 can
 manufacture them. The same mechanical entries are also run on real data (S3) for reference, and (a') is run on the
 actual A2-D entries to show how far the mechanical rule is from actual management.
Dependence: daily aggregate series absorb overlapping episodes; intervals are month-block bootstraps (clusters by date
and month, cross-market dependence kept). Effect sizes are given in USD a year and vol units next to the intervals.
