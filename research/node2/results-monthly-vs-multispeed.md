# Bottom-up comparison: USD 1M monthly strategy (CE-M1-R0) versus multi-speed (A2-D, BASE at 1M), 2026-11-30

Mandate 2026-11-30e section 3. Exploratory, inspected data, read-only use of existing backtests. Research node (project
40208954, node2.ipynb), QC data only. Code: research/node2/rr_orders.py (orders read inside the kernel) and
research/node2/mvm.py (run as committed at 83dbcfe). Mechanisms are described; none of the retrospective
characteristics below is proposed as a filter.

Runs: CE-M1-R0 = CE-002 CAP M1 at USD 1M (project 40220870, backtest 522d33a0e8bfdc14297edefce91b834a, 3,936 orders);
BASE = CE-002 CAP BASE at USD 1M (97c1268539613ba54c747b34418e5672, 22,360 orders, 22,354 filled); A2-D = BD2 at
USD 10M (42,447 orders). M1 and BASE trade the SAME monthly eligible sets at the same capital, so M1 versus BASE is the
clean monthly versus multi-speed comparison; A2-D differs in capital (10M) and universe (all 20 markets).
Ledger reproduction: A2-D 2,037 closed episodes +3,429,497 and 19 open (SB-009: 2,037, +3,429,741; difference is the fee
schedule). M1 total +1,504,652 against final equity minus capital +1,503,317. BASE total +144,690.
CE-M1-R1 and CE-M3-R1 (Track B) were not available to this session; mvm.py takes them through MVM_EXTRA = {key: (project,
backtest, orders, capital)} without code changes.

## Fixed definitions (stated before running)
R = entry contracts (parent equivalent, micros mapped to their parent) x multiplier x EWMA daily sigma at the decision.
Trend state at entry, point in time, relative to the trade direction s: S = sign(250-session sum of r), F = sign(20-session
sum): established (S = s, F = s), emerging (S != s, F = s), correction (S = s, F != s), counter (both against). Horizon
agreement = how many of TS20, TS60, TS130, TS260 equal s. Repeated attempt = same market and direction re-entered within
28 days of a losing exit. Giveback and capture from close-to-close Panama marks of the actual position path.
Opportunity windows: 120-session windows every 20 sessions, |sum r| / sqrt(120) >= 2, same-direction overlaps merged and
any opposite overlap trimmed, so no market-day is counted twice: 99 windows, 16,440 market-days (87 in 2010-22, 12 in
2023-26). Directional alignment = share of window days positioned in the move's direction. Size-weighted capture =
strategy USD marks inside windows / (move in vol units x the strategy's own average dollar risk per held market-day).

## Episodes and payoff shape
| | A2-D 10-22 | A2-D 23-26 | BASE 10-22 | BASE 23-26 | M1 10-22 | M1 23-26 |
|---|---|---|---|---|---|---|
| episodes (per year) | 1,362 (108) | 694 (181) | 1,399 (111) | 605 (158) | 179 (14) | 66 (17) |
| P&L, % of capital a year | +8.76M, +6.97% | -3.13M, -8.18% | +310k, +2.47% | -166k, -4.32% | +1,152k, +9.16% | +353k, +9.21% |
| win rate | 16% | 13% | 14% | 15% | 45% | 39% |
| mean / median P&L per R | +2.6 / -1.92 | +0.8 / -1.79 | +0.9 / -1.66 | +1.2 / -1.62 | +3.9 / -0.59 | +1.7 / -1.41 |
| mean winner / loser (R) | +56.6 / -7.7 | +50.2 / -6.2 | +35.7 / -4.8 | +35.1 / -4.7 | +17.4 / -7.3 | +12.9 / -5.6 |
| top 10% of episodes earn | 26.96M | 7.41M | 2.50M | 0.64M | 1.78M | 0.82M |
| capture (sum P&L / sum MFE) | +0.12 | -0.14 | +0.05 | -0.09 | +0.21 | +0.16 |
| winners' giveback per R | 53.2 | 32.4 | 28.8 | 25.8 | 9.7 | 7.1 |
| long P&L (n) | +6,516k (687) | -242k (358) | +453k (701) | +10k (298) | +786k (93) | +417k (35) |
| short P&L (n) | +2,248k (675) | -2,890k (336) | -143k (698) | -176k (307) | +366k (86) | -64k (31) |
M1 is a different payoff shape, not a slower copy: about one tenth of the episodes, a 39-45% win rate instead of 13-16%,
smaller winners in R (12.9 to 17.4 against 35 to 57) and far less giveback per R. Its edge is paid by a much higher hit
rate rather than by a fat winner tail; the top decile still earns more than the whole book in 2010-22. M1 is the only
one of the three that was profitable in 2023-26, and its 2023-26 short book was roughly flat (-64k) where the two
multi-speed books lost on shorts.

## Why we traded (point in time at entry)
| state at entry | A2-D 10-22 | A2-D 23-26 | BASE 10-22 | BASE 23-26 | M1 10-22 | M1 23-26 |
|---|---|---|---|---|---|---|
| established | n448 +7,447k +5.5R 18% | n235 -2,566k -2.9R 12% | n362 +518k +2.8R 15% | n164 -148k -1.6R 14% | n100 +506k +2.8R 44% | n38 +252k +2.4R 39% |
| emerging | n481 +2,172k +0.1R 18% | n240 -494k +1.5R 15% | n497 -154k -1.3R 14% | n225 -119k +0.4R 16% | n32 +549k +10.4R 53% | n6 +99k +4.8R 83% |
| correction | n269 -1,012k +1.6R 7% | n120 -170k +2.5R 9% | n411 -42k +0.5R 13% | n157 +109k +1.6R 15% | n33 +150k +3.3R 42% | n16 -206k -4.2R 12% |
| counter | n164 +156k +3.6R 17% | n99 +99k +6.1R 13% | n129 -12k +5.7R 17% | n59 -7k +11.2R 12% | n14 -54k -2.3R 43% | n6 +209k +10.2R 67% |
Horizon agreement at entry (n, P&L, mean R): A2-D 0: 24 -131k; 1: 202 -847k; 2: 832 +2,655k; 3: 834 +1,406k; 4: 164
+2,548k. BASE 0: 29 -3k; 1: 202 -89k; 2: 890 +202k; 3: 760 -87k; 4: 123 +123k. M1 0: 15 -56k; 1: 33 +691k +13.9R;
2: 40 -28k; 3: 66 -21k; 4: 91 +919k +4.2R.
Mechanism: the multi-speed books enter mostly on mixed horizon states (2 or 3 of 4 agreeing) and their established-trend
entries carried 2010-22 and failed in 2023-26 (A2-D established -2.57M, BASE -148k). M1's established entries kept paying
in 2023-26 (+252k, 39% win). Its 2023-26 loss bucket is entries during corrections inside slow trends (n16, -206k, 12%
win), the case where a 12-month sign is late. Small cells (n below 20) are anecdotes.

## Repeated attempts and expenditure
| | repeated attempts within 28 days of a loss | P&L of them | losing ones cost | share of all closed losses |
|---|---|---|---|---|
| A2-D | 1,243 (61% of closed) | +2,149k | -13,609k | 47% |
| BASE | 1,276 (64%) | +4k | -1,804k | 60% |
| M1 | 17 (7%) | -201k | -262k | 12% |
Monthly holds remove most whipsaw re-entry; the multi-speed books spend most of their loss budget on re-entries (see
results-H-PAYOFF-002 for the opportunity-level view).

## Opportunity windows: participation, alignment and capture
| | aligned / flat / opposite (day weighted) | windows never positioned | USD inside / outside windows | size-weighted capture 10-22, 23-26, all | directional capture |
|---|---|---|---|---|---|
| A2-D | 85% / 1% / 14% | 0 of 99 | +34,041k / -18,450k | +0.96, +1.40, +1.01 | +0.86 |
| BASE | 40% / 54% / 6% | 48 | +2,738k / -1,671k | +0.52, +0.70, +0.54 | +0.43 |
| M1 | 38% / 53% / 9% | 48 | +2,437k / -324k | +0.25, +0.61, +0.29 | +0.39 |
(i) Directional alignment: when positioned, M1 is on the right side about as often as BASE; the large flat share of both
is participation, not timing: about 9 markets are in the eligible set at 1M against 20 for A2-D (48 of the 99 windows
were in markets or months outside the set; 31 of them in markets M1 traded at some other time). (ii) Size-weighted
capture: A2-D earns about one full average-risk move per window because it is larger than average inside trends (risk
rises with the trend), BASE about half and M1 about 0.3 (0.6 in 2023-26). The main difference between M1 and the
multi-speed books is outside the windows: M1 loses only -0.32M there against -1.67M for BASE on the same markets and
-18.5M for A2-D. M1's advantage is lower cost of being wrong between large moves, not more capture of them.

## Participation, classes, long and short
Markets held per day: A2-D 18.9; BASE 8.6 (8.4 in 2010-22, 9.4 in 2023-26); M1 9.1 (8.9, 9.8). Long share of held
market-days 52% / 53% / 53%. Held share by class, M1: equity 42%, rates 50%, FX 49%, metals 34%, energy 48%, ags 51%.
Never or almost never eligible at 1M: 6J, ZN, ZB (0 episodes), ZS (2), NQ (1 in M1), NKD (4).
P&L by class, long / short (k): M1 equity +689/-73, rates +93/+399, FX -175/+75, metals +230/-230, energy +159/+30, ags
+207/+101. BASE equity +327/-148, rates +0/+192, FX -275/-44, metals +138/-137, energy +130/-12, ags +144/-171. A2-D
equity +3,876/-2,280, rates +507/+2,059, FX -2,737/+2,332, metals +2,943/-1,570, energy +623/+270, ags +1,061/-1,452.

## Reading
1. On the same eligible markets and capital, the monthly forecast beats the multi-speed forecast through fewer, cheaper
   mistakes (7% repeated attempts against 64%, losses outside opportunity windows 0.3M against 1.7M) and a higher hit
   rate, while capturing a SMALLER share of the large moves (0.29 against 0.54 average-risk moves per window).
2. In 2023-26 the multi-speed books lost on established-trend entries and on shorts; M1 did not. This is consistent with
   faster horizons being whipsawed by short-lived moves while a 12-month sign held through; it is one path of inspected
   data and M1 was selected from 13 variants on it (SB-005), so it is a mechanism description, not evidence of an edge.
3. Participation is the binding limit at 1M for both CE books (about 9 of 20 markets), not timing; any comparison of
   capture against A2-D must keep that apart.
4. The marks basis overstates fills for every book (M1 marks +2.11M against fills +1.50M); see
   results-residual-reconciliation.md for why.

## Addendum 2026-12-01: CE-003 R1 candidates and conditional measures
Runs (Track B, project 40226658, USD 1M): CE-M1-R1 71ba983d119089f209f74994c69e3d16 (4,124 orders, total +1,924,538,
final equity 2,922,929), CE-M3-R1 6c822e19e4226466cada5cfaa68792a5 (4,923 orders, +1,747,324). Same mvm.py code
(mvm_ext.py adds them); outputs o_mvm5 and o_mvm2.
| | CE-M1-R0 | CE-M1-R1 | CE-M3-R1 |
|---|---|---|---|
| episodes closed / open | 235 / 10 | 236 / 10 | 234 / 10 |
| average dollar risk per held market-day | 2,682 | 3,216 (+20%) | 3,102 (+16%) |
| 2010-22: n, P&L, %/yr, win, mean R | 179, +1,152k, +9.16%, 45%, +3.9 | 180, +1,434k, +11.40%, 45%, +3.6 | 177, +1,363k, +10.83%, 46%, +4.3 |
| 2023-26: n, P&L, %/yr, win, mean R | 66, +353k, +9.21%, 39%, +1.7 | 66, +491k, +12.81%, 38%, +1.6 | 67, +384k, +10.03%, 39%, +1.2 |
| winners / losers (R), 2010-22 | +17.4 / -7.3 | +17.0 / -7.4 | +18.5 / -7.7 |
| capture 2010-22 / 2023-26 | 0.21 / 0.16 | 0.22 / 0.17 | 0.22 / 0.14 |
| repeated attempts (cost of losing ones) | 17 (-262k) | 17 (-303k) | 17 (-294k) |
| 2023-26 long / short P&L | +417k / -64k | +572k / -81k | +494k / -110k |
| 2023-26 correction entries | n16 -206k | n16 -278k | n16 -284k |
| opportunity windows: size-weighted capture all | 0.29 | 0.30 | 0.30 |
| marks inside / outside windows | +2,437k / -324k | +2,956k / -379k | +2,847k / -436k |
The three candidates make the same decisions (same episode counts, same states, same markets, same alignment) and differ
in size: R1 carries about 20% more dollar risk per position and earns correspondingly more in dollars, with the same
outcomes per unit of risk (mean R, win rates, capture unchanged). At the trade level there is no evidence of extra
alpha from R1; it is more exposure (consistent with Track B's finding that R0 and R1 differ by the IDM cap). M3-R1's daily
resizing changes little at the episode level (slightly more turnover, 4,923 orders against 4,124).

Conditional measures (mvm2.py): alignment and capture only over windows in which each book held the market at some point.
| | windows positioned | aligned / flat / opposite | size-weighted capture | directional capture |
|---|---|---|---|---|
| A2-D | 99 | 85 / 1 / 14% | 1.01 | 0.86 |
| BASE | 51 | 77 / 11 / 12% | 1.02 | 0.82 |
| M1 (R0; R1 and M3-R1 identical shares) | 51 | 73 / 9 / 18% | 0.56 (R1 0.56) | 0.74 |
On the markets it actually holds, BASE captures about one average-risk move per window, as A2-D does; M1 captures about
half of that and spends more window days on the wrong side (18%), the price of a 12-month signal that turns late. In
2023-26 (7 positioned windows) M1 was 92% aligned with capture 1.16 (R1 1.28).
Same market-days: marks per unit of each book's own average dollar risk on the market-days M1 held a position: A2-D
2010-22 +804, 2023-26 -212; BASE +762, -107; M1 +699, +89. On M1's own markets and days the multi-speed books earned a
little more than M1 in 2010-22 and lost in 2023-26 where M1 gained; A2-D's extra 2010-22 earnings (+1,713 on all its
days) came from the markets and days outside M1's set.

## Reading after the addendum
The monthly book's advantage over the multi-speed book on the same markets is concentrated in 2023-26 and in the cost
of being wrong between large moves; in 2010-22, on the same market-days, the faster book captured more of the big
moves. R1 and M3-R1 scale M1's exposure; they do not change what it trades or how well.
