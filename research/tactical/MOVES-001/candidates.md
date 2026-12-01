# MOVES-001 candidate: cross-asset propagation (PROPX), 2026-12-01

Status: exploratory candidate from inspected 2010-2026 data. It met the pre-stated rule (two of three periods, size,
both surrogates) only on the FX v3 data (FX before 2017-03 dropped after the serial-expiry defect was found). Not
evidence of an edge until the registered test below is run. Nothing here was run natively.

## What was measured
State (fixed at 35987f7): leader |z20| >= 1.5 and the follower's own |z20| < 1, z20 = sum of the last 20 risk-normalised
daily returns / sqrt(20). Rates leg: ZT, ZF, ZB follow CL with direction D = -sign(CL z20). FX leg: 6E, 6J, 6B, 6A follow
ZN with D = sign(ZN z20). Outcome: next-open entry in D, net of 3 ticks, against pooled forward-window matched controls.
Result (v3): F20 +1.90 vol units [+1.04, +2.72], F60 +3.19 [+1.76, +4.59]; 2010-16 +1.52* (rates leg only), 2017-22 +2.54*,
2023-26 +0.79 (not significant). Rates leg F20 +2.22, F60 +3.98; FX leg (2018 on) +1.44, +1.93. N1 z +4.4, N2 z +4.3.
Long and short both positive. 75 distinct rate triggers, 35 FX triggers. 2022, 2018, 2017 carry 77% of the excess.

## Mechanism
Who is on the other side: holders and dealers of US rate futures whose pricing is anchored to the policy path and to
realised inflation prints, not to commodity prices. Oil feeds headline inflation and inflation expectations with a lag of
one to three monthly CPI releases; rates reprice when data and policy communication confirm what oil already showed.
Real-money and liability-driven bond holders rebalance slowly; trend followers in rates do not act until the rate market
itself moves (the state requires that it has not). The FX leg is the same idea one step on: the dollar follows US yield
changes with a lag as carry and hedging positions adjust.
Why it exists: information diffuses gradually across asset classes and the investors who would arbitrage it hold one asset
class each (slow-moving capital, segmented mandates).
When it fails: (1) policy pinned at the zero bound or on explicit hold, when yields cannot follow inflation news (2010,
2011, 2020 are negative years; H-POLICYANCHOR-001); (2) oil moves driven by demand collapse or supply shocks that the bond
market reads as growth news rather than inflation news (2016, 2025 negative); (3) when the link is crowded or already
priced (2023-26 weaker). It is a macro regime effect with few independent episodes, so a long losing stretch is likely.

## How it would change exposure
A separate directional sleeve, not a scaling of structural CTA risk: the effect is in a direction set by another market
and lives over 20 to 60 sessions when the follower's own trend signal is quiet, so the structural CTA is usually flat or
small in that market at the time. Positions: constant risk per trigger, held 40 sessions (between the two measured
horizons; one round number chosen now, no search), no stop inside the hold, exit early only if the follower's own z20
moves beyond 1.5 against D. Netted with the CTA inside the shared USD 1M book (mandate s9).
Scale, from the reported numbers only: at 1 risk unit (USD 1,000 per daily sd) on every ON market-day, +8.8k a year at
the 20-session horizon. Per trigger, +1.9 vol units at 20 sessions and +3.2 at 60 sessions; at about 6.5 triggers a year
over the three rate markets plus the FX leg, and 2 risk units per position, that is roughly +25k to +40k a year gross of
the costs already in the outcome, i.e. 2.5% to 4% on USD 1M. This arithmetic assumes the in-sample effect persists; the
2023-26 rate (+0.79) would cut it by more than half.

## Proposed registered USD 1M native test (not run)
1. Registration before any run: the state, legs, directions, 40-session hold, early exit, sizing (each position's
   ex-ante daily risk = 0.25% of equity, whole contracts, micro contracts where QC has them for the FX leg, ZT with its
   notional cap noted), costs as the harness (spread, 1 tick slippage, QC fees, roll costs), USD 1,000,000 start.
2. Native LEAN backtest 2010-2026 on the QC 20-market data, with FX data before 2017-03 excluded for the FX leg (the
   defect), as an executability and cost check only. It is in-sample and cannot confirm the effect.
3. Controls with the same capital: (a) the same trades in direction -D (mirror); (b) random-date trades in the same
   markets with the same count, hold and risk; (c) the sleeve combined with CE-M1-R0 in one shared USD 1M book versus
   CE-M1-R0 alone.
4. Independent evidence, registered as confirmatory before looking: other followers and leaders the study never touched
   (SOFR or fed funds futures following CL; Brent instead of WTI as leader; Bund or other non-US rate futures if QC
   carries them), and the prospective shadow record from registration onward. The pre-stated criterion: mirror and random
   controls beaten with a month-block interval excluding zero on the confirmatory set, net of costs at 1x and 2x.
5. Also measure the FX data defect's reach before using any pre-2017 FX result again.
