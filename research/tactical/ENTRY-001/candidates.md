# ENTRY-001 candidates for a registered USD 1M native LEAN test (2026-12-01; not run here)

Trigger (Task 3 rule): PB long at the 4-hour horizon has entry value whose interval excludes zero in two of three
periods (2017-22 +0.129, 2023-26 +0.139 daily vol; 2010-16 -0.016). Strength of evidence: weak. With 72 event-horizon
pairs tested, about one such pair is expected by chance; the hourly data cover regular hours only; every historical
window is inspected. The candidate is worth one registered executable test plus a prospective record, nothing more.
No parameter below was chosen from results; all are the registered ENTRY-001 values or round numbers stated here.

## C1: next-morning recovery after a down move inside an uptrend (long), with its short mirror as a control arm
Mechanism. PB long (5-session drop of at least 2 daily vol against an established 12-month and 60-session uptrend,
first day) and LR long (3-session drop of at least 3 vol units with an abnormal range, then the first up close), both
measured on the regular-hours daily bar. Evidence: PB long 4h EV +0.067 [+0.002,+0.134]; LR long 4h +0.065
[-0.019,+0.145] (2017-22 +0.175*); LR long recovery after a -0.5 touch +9 points intraday (post-registration measure,
partly range expansion). Daily (1 to 60 sessions) EV of both is not significant: whatever exists lives in the first
regular-session hours after the event.

Economic story (conjecture). Who is on the other side: sellers who must act on the close or overnight regardless of
price (stop-outs, volatility-targeting and risk-parity deleveraging after a volatility jump, CTA speed signals flipping,
margin-driven selling). They demand liquidity late in the session or overnight; in a market with a positive risk premium
and an intact 12-month uptrend, liquidity providers and longer-horizon buyers step in at the next regular open, and the
discount is recovered within hours. Why it might persist: the sellers are constrained, not informed. When it fails: the
down move is information (a regime change, a policy shock), a deleveraging wave is still running (2008, March 2020,
2022 rates), or the uptrend is ending (late 12-month trends). Expected weakness in 2010-16 is consistent with the data
(no effect there); a reason could be less volatility-targeted capital then, which is a conjecture.

Natural horizon: the first 4 regular-session hours after the open. Not a CTA holding period; no winner management.

Proposed rule set (to be registered before any run; USD 1,000,000; standalone first):
* Universe: the hourly subset ES NQ NKD ZN ZB 6E 6J GC CL ZC (front contract, LAST_TRADING_DAY mapping, regular hours as
  in the evidence). Micros where the existing CE-002 harness maps them (MES, MNQ, MGC, MCL, M6E, MJY), parents otherwise.
* Signal: PB long or LR long as defined in registration.md, on the daily regular-hours bar (17:00 New York close for
  CME equity, energy and metals; each market's own regular close), computed after that bar closes.
* Entry: market order at the next regular-session open (first minute bar of the session).
* Exit: time exit at the close of the 4th regular-session hour. Protective stop at 1.0 daily vol (sd at the signal bar)
  below the entry price. No profit target in the primary arm (the evidence is an average drift, not a target hit rate).
* Size: risk 0.5% of capital per 1 daily vol unit: contracts = floor(5,000 / (sd x multiplier)); skip if 0 contracts.
  At most one open position per market; no pyramiding; no position held overnight.
* Arms: (A) long PB plus LR; (B) the registered short mirrors PB short and LR short (blow-off), same rules, expected
  null from ENTRY-001 (PB short 4h +0.016, LR short -0.064); (C) random-day placebo: same markets, same direction, same
  12-month sign and volatility tercile, on non-event days drawn with a fixed seed, to measure the environment's own
  4-hour drift in the executable setting.
* Costs: QC fee model, 1 tick slippage per side on top of the fill model, actual spreads of the minute data.
* Success criterion (stated now): arm A net Sharpe above arm C by a margin whose month-block interval excludes zero in
  2017-26, and positive net P&L after costs in 2023-26; otherwise archive. Then a frozen prospective shadow record,
  because the historical test is in-sample by construction.
* Shared book (only if standalone passes): add to the structural CTA's USD 1M book as an intraday overlay; it never holds
  overnight, so margin overlap is intraday only; measure netting with the CTA's same-market positions.

## Not candidates (stated so they are not picked up later)
* BO short 1-session continuation (+0.08 overall, significant only in 2010-16).
* Any daily-horizon setup at 5 to 60 sessions (no entry value beyond the environment in any period).
* Waiting for a setup after a 12-month flip (no gain; waiting for dips on new uptrends loses).
* Excursion differences after big moves (wider ranges both ways): risk, not edge.
