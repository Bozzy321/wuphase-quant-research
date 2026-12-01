# MOVES-001: where large directional moves start (definitions, committed before any outcome is computed)

Mandate 2026-12-01c section 4. Question: what is different, point in time, about the periods in which large directional
moves start and develop, and does any of it raise the chance that a move starts or change the forward return of a
trend-direction position? Research node (project 40208954, own notebook moves001.ipynb), QC data only, simulation only,
no Object Store, no optimiser. Exploratory: the 2010-2026 history is inspected, so nothing here is a validation. JP225
discretionary research is excluded. Every constant below is a round number fixed now; nothing is searched. Archived
ideas are not retested (path efficiency, fast/slow disagreement, entry strength filters, the six ENTRY-001 setups, carry
level).

## Data
20 markets (ES NQ RTY NKD, ZT ZF ZN ZB, 6E 6J 6B 6A, GC SI HG, CL NG, ZW ZC ZS), QC continuous futures, daily regular-hours
bars 2008-01 to 2026-10-30, LAST_TRADING_DAY mapping. Prices: BACKWARDS_PANAMA_CANAL depth 0 (OHLC, as e1_core eload).
Term structure: RAW closes of depth 0 (front) and depth 1 (next). Volume: trade-bar volume of depth 0 plus depth 1.
Open interest: QC OpenInterest data of depth 0 plus depth 1. A roll day is a day on which the RAW front close change
differs from the Panama close change by more than half a tick. If a field is not returned by QC for a market, that market
is dropped from that variable only and the drop is reported.
sd_t = EWMA (alpha 1/61) of squared close changes including day t; r_t = (C_t - C_{t-1}) / sd_{t-1} (wp_load).
Periods by the date of the observation: 2010-16, 2017-22, 2023-26. Analysis dates 2010-01-01 to 2026-10-30.

## 1. Large-move episodes (price only, fixed rule)
z60(t) = sum of r over sessions t+1 .. t+60, divided by sqrt(60). A date qualifies in direction d = sign(z60) if
|z60| >= 2 (a 60-session move of at least 2 standard deviations of a 60-session sum, about 15.5 daily sd).
Same-direction qualifying dates no more than 20 sessions apart are merged into one episode. Episode start t_s = first
qualifying date of the merged run (the move develops from the close of t_s); development window = t_s+1 .. t_s+60;
episode span = t_s+1 .. (last qualifying date)+60. For P&L attribution a day belongs to the earliest episode whose span
contains it (no day counted twice); days in no span are "ordinary days".
Start character, on the development window, move M = d x sum r (t_s+1 .. t_s+60):
 J3 = largest d x (sum of r over any 3 consecutive sessions in the window) / M.
 ABRUPT if J3 >= 0.5 (one 3-session repricing carries at least half of the 60-session move); GRADUAL if J3 < 0.25
 (no 3-session block carries more than a quarter); MIXED otherwise. Also reported: share of M in the first 5 sessions,
 and whether the largest block starts within the first 10 sessions (jump start).
Reported: episodes per market-year by type and period, long and short, by class; the same on the surrogates below.
CTA capture: (i) A2-D actual (BD2, project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102, position path from the
unchanged research/node2/mvm.py ledger, marks basis, divided by 10 for USD 1M) if the order read completes in the kernel;
(ii) always, the mechanical A2-D blend proxy: F_t = clip(1.5676 x mean of f_h, +-2), f_h = (C_t - C_{t-h}) / (sd_t sqrt h),
h = 20, 60, 130, 260; daily P&L = F_{t-1} r_t minus |F_t/sd_t - F_{t-1}/sd_{t-1}| x (1.5 ticks + fee/multiplier) (fee 2.15
equity index, 2.47 otherwise; rolls not charged). Per episode type: P&L in the 20 sessions before t_s, in the development
window, over the span; alignment sign(F_{t_s}) = d; P&L per year on ordinary days. Money: the proxy book is scaled so
that its full-sample daily P&L sd equals USD 6,325 (10% a year on USD 1M).

## 2. State variables (measured at the close of t from data up to t; ON or OFF; each with its reason)
z20_t = sum r over t-19 .. t / sqrt(20). rv_k = root mean square of close changes over the last k sessions.
S1 VOLUP (volatility rising from a low base): rv60 at or below the lowest third of its own trailing 252-session values and
   rv10 / rv60 >= 1.5. Reason: positions and hedges built in calm markets are re-priced when an information shock ends a
   quiet regime (vol-targeting and option-hedging flows amplify the first leg). Non-directional.
S2 VOLDN (volatility falling): rv10 / rv60 <= 2/3. Reason: contrast; after a shock is absorbed, risk is re-added and
   ranges compress, which should make new large moves less likely. Non-directional.
S3 PROPC (propagation within the class): a majority of the market's class peers with data (2 of 3; 1 of 2) have
   |z20| >= 1.5 with the same sign D, no peer has |z20| >= 1.5 with sign -D, and the market's own |z20| < 1.
   Peers: equity indices among themselves (breadth), rates among themselves, FX among themselves, metals among
   themselves, ags among themselves; energy has no class peer (CL and NG are not linked in the needed sense).
   Reason: information reaches related markets at different speeds (gradual diffusion; slow-moving capital).
   Directional (D).
S4 PROPX (propagation across classes, the mandate's examples): leader |z20| >= 1.5 and the market's own |z20| < 1.
   FX futures (6E 6J 6B 6A) led by ZN with D = sign(ZN z20) (lower US yields weaken the dollar); ZT ZF ZB led by CL with
   D = -sign(CL z20) (oil feeds inflation expectations and yields). Directional (D).
S5 CORRHI (correlation regime, portfolio level): mean pairwise correlation of daily r across the 20 markets over the last
   60 sessions (union calendar, missing = 0) in the top third of its own trailing 756-session values. Reason
   (invested-without-return): loss quarters had high correlation and few trends; one common factor moving everything
   leaves few independent large moves. Same value for all markets on a date. Non-directional.
S6 TSCHG (term-structure change): s_t = ln(front / next) RAW closes (annualised by the expiry gap if QC returns the
   expiries, else not annualised); dS20_t = s_t - s_{t-20}, undefined if a roll day falls in t-19 .. t; ON if
   |dS20_t| >= 1.5 x the standard deviation of dS20 over the previous 252 sessions; D = sign(dS20) (rising backwardation:
   long). Reason: a tightening (loosening) of the front relative to deferred contracts signals a physical shortage
   (glut) in commodities or a change in rate expectations in financials, ahead of the outright price. This is a change,
   not the carry level (archived). Directional (D).
S7 VOLEXP (volume expansion): mean volume over the last 10 sessions >= 1.5 x mean volume over the 250 sessions before
   them. Reason: participation arrives before or with repricing (new information traded by new participants).
   Non-directional.
S8 OIEXP (open interest expansion): total open interest up >= 10% over the last 20 sessions (no roll-day exclusion, as
   depth 0 plus depth 1 spans the roll). Reason: new positions, not position transfer, are being committed.
   Non-directional.

## 3. Outcomes and comparisons
For each ON market-day t (valid: sd, T12 = sign(C_t - C_{t-252}) not 0, vol tercile V of sd in its trailing 252 values,
next open exists), direction of the position: T12 for non-directional states, D for directional states.
 PS = 1 if an episode in the position direction starts at t_s in t .. t+19 (move develops within the next 20 sessions);
 PA = 1 if an episode in either direction starts in t .. t+19 (reported, not used for the candidate rule);
 F20, F60 = d x (C[t+h] - O[t+1]) / sd_t minus 3 ticks / sd_t (ENTRY-001 outcome; next-open entry, net).
Matched control (ENTRY-001 amendment 2): all OFF days of the same market in t+6 .. t+252 with the same T12 and V at the
control date, controls scored in the same position direction rule as the ON day (T12 for non-directional states; for
directional states the control direction is the ON day's D, so EV measures the state, not the direction), pooled with
weight 1 per (ON day, control) pair. EV = mean ON outcome minus pooled control outcome. For directional states the
direction-only effect (ON days in D versus ON days in T12) is also printed for reading only.
Inference: calendar-month block bootstrap (2,000 reps, seed 20261201) over months of the ON day, all markets of a month
together (clusters by date and month). Cells: all, each period, long and short. Effect sizes in vol units (F20, F60) and
percentage points (PS); money: USD per ON market-day at 1 risk unit (USD 1,000 per daily sd) and USD a year if 1 risk unit
were added on every ON market-day (EV_F20 / 20 x ON market-days a year x 1,000).
Number of tests: 8 states x 3 outcomes (PS, F20, F60) x 3 periods = 72 period cells for the candidate rule, plus full
sample and long/short cells (288 in all). At 5% about 3.6 period cells exclude zero by chance; two of three periods for
one state-outcome pair (24 pairs) happens by chance about 24 x 3 x 0.05^2 = 0.18 times if cells were independent.

## 4. Surrogates (METHOD-NULL-SIM; the same code end to end)
N1 random walks with volatility clustering (local, no market data): 20 markets, business days 2008 to 2026-10, Student
   t(4) innovations, GARCH(1,1) (0.02, 0.08, 0.90), class factor (within-class correlation about 0.3), opens = previous
   close plus noise; log volume = 0.5 ln h_t plus AR(1) noise (0.9, sd 0.2); open interest a log random walk (sd 0.02);
   term spread an AR(1) (0.98, sd 0.001), no rolls. 20 seeds. Any EV here is method bias or noise.
N2 calendar-month block bootstrap of real days (node): per market daily vectors (open gap, high, low, close in units of
   the previous sd; volume divided by its previous 250-session mean; daily log change of open interest; daily change of
   the spread with roll days as a flag) resampled in calendar-month blocks, the same months for all markets
   (cross-market dependence and within-month dynamics kept, longer dependence destroyed); prices and series rebuilt,
   states recomputed. 10 seeds. Interpretation: a 20-session effect living inside a month is partly reproduced here, so
   this check is conservative for very short effects.
A real EV survives a surrogate if it lies outside the surrogate mean +- 2 sd across seeds. Episode type frequencies are
reported on both surrogates.

## 5. Candidate rule (fixed now)
A state-outcome pair is a candidate if (a) its month-block interval excludes zero with the same sign in at least two of
the three periods, (b) the size is economically meaningful: |EV_F20| >= 0.10 or |EV_F60| >= 0.25 vol units, or
|EV_PS| >= 2 percentage points and at least 25% of the control rate, (c) the full-sample EV survives N1 and N2.
Only then candidates.md (mechanism, exposure change, a proposed registered USD 1M native test, not run).
