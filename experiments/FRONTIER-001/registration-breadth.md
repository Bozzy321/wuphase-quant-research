# FRONTIER-001 breadth arm (registered 2026-12-01, before any breadth computation)

Coordinator request after the reset mandate 2026-12-01e: does breadth raise M1's Sharpe and survivable CAGR versus the
20-market M1 frontier? Research-node estimate (same method as results/research-node-estimate.md, src/fr_rn3.py),
labelled an estimate; native confirmation only if it changes the recommendation.

Unchanged: the M1 signal (sign of the 252-session change of the held-contract chain, decided at the first decision of
each month and held monthly with the 1.5x overshoot rule), CE-002 eligibility at fixed USD 1M and TV 0.10 (finest
contract, micro if it passes the CE-002 candidate test, at least 2 contracts at |F| = 1, at most 2 markets per economic
driver chosen by lowest dollar vol per contract), class weights, R0 IDM cap 2.5, notional cap 2x equity, whole
contracts, fees (2.47 standard, 0.62 micro) plus 1 tick, rolls charged, 2009-06-01 start, statistics from the first held
day, the same metrics and stress (B1, B2, B3, B4) as the 20-market estimate. Vol targets 10, 15 and 20% only.

Universe: every market passing the XS-002 mechanical liquidity rule point in time (registration-XS-002-003.md rule 3,
reviewed at the first decision of each month: at least 252 daily observations of the held-contract chain, median near
contract volume over the last 252 sessions at least 1,000, median next contract volume at least 100). Candidates: the
28 markets the XS-002 probe found ever eligible (addendum-XS-002-universe.md: ES NQ RTY ZT ZF ZN GE 6E BTC VX GC SI HG
CL NG ZW ZC ZS HE LE RB HO KE ZM ZL GF SB BZ), the other original markets (NKD ZB 6J 6B 6A, which must pass the same
test), and a market whose micro passes the test (the micro is then its contract; MBT added for BTC). A market that
passes the XS-002 test then goes through the CE-002 eligibility rule unchanged.
Chains: DI-001 held-contract construction (wp_data build) with the exchange listing cycles for the new markets (GE
quarterly; HE 2/4/5/6/7/8/10/12; LE even months; GF 1/3/4/5/8/9/10/11; KE 3/5/7/9/12; ZM and ZL 1/3/5/7/8/9/10/12; SB
3/5/7/10; RB HO BZ BTC MBT VX monthly) and the XS-002 roll timing (rates, grains, meats, metals, softs 5 business days
before the business day preceding the expiry month; energy, equity, fx, crypto, vol 5 business days before expiry).
This approximates XS-002 rule 4 (a 10%-of-largest-volume liquidity rule) with the exchange cycles: stated, not tested.
GE is excluded from 2023-04 (QC data stale from 2023-06-16, DI-001).
New classes for the class weights: livestock (HE LE GF), softs (SB), crypto (BTC), vol (VX); new drivers for the driver
cap: grains now includes KE ZM ZL, energy includes RB HO BZ, rates includes GE, plus livestock, softs, crypto, vol.

Reported: CAGR, vol, Sharpe, maxDD, Calmar, longest underwater, monthly skew, worst 12/36 months, costs, B1 to B4, the
mean number of active markets and drivers, against the 20-market M1 estimate at the same targets.
