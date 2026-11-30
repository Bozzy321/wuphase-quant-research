# XS-002 broad carry and XS-003 DV01-neutral curve RV (registered 2026-12-01, before any code or probe is run)

New registered tests, not rescues: XS-001's negative results stand unchanged (H-CARRY-001, H-RV-001, H-COMBO-001,
H-CURVE-NOTIONAL-001). Everything not stated here is exactly as in registration.md (XS-001): capital USD 1M, QC data,
dates (2009-06-01 to 2026-10-31, statistics from 2010-07-01), fees and 1-tick slippage, EWMA risk (1/61), 252-session
correlation, R1-form sleeve sizing, equal risk budgets (10% / sqrt(N)), 1.5x ex-ante check, 40% margin cap, harness
buffer, rolls, micro rule, monthly carry decisions, carry definition (near versus next, annualised, 252-value mean,
126 minimum, 5-session staleness), CXS (risk-adjusted carry, demeaned ranks within class, classes at unit ex-ante risk)
and CTS (sign of raw mean carry, class equal). The trend sleeve T12 is unchanged (the original 20 markets).

## XS-002 universe rule (mechanical, fixed before any data is looked at)
1. Candidates: every future in QC's documented AlgoSeek US Futures list
   (https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-futures.md, read 2026-12-01), minus:
   (a) instruments whose description contains " vs. ", "Spread", "Crack" (they are price differences, not markets);
   (b) commodity index futures (AW, GD: aggregates of listed markets); (c) execution variants of a listed market:
   micros and E-minis of a listed standard (MES MNQ M2K MYM M6E M6B M6A MJY MCD MSF M6C M6S M6J MGC SIL PAM MCL MBT MET,
   E7, J7), TAS and BTIC variants (MGT, MIB, MRB), micro yield futures (2YY 5YY 10Y 30Y); (d) declared duplicates of
   the same underlying price, keeping the first named: NG over HH and HP; CL over CSX; SB over YO; NKD over NIY; LBR
   over LBS. Micros listed in (c) are used for execution under the XS-001 micro rule (parent mapping MES/ES, MNQ/NQ,
   M2K/RTY, MYM/YM, M6E/6E, M6B/6B, M6A/6A, MJY/6J, MCD/6C, MSF/6S, MGC/GC, SIL/SI, PAM/PA, MCL/CL, MBT/BTC, MET/ETH).
2. Classes (carry classes): fx = Currencies except BTC and ETH; crypto = BTC, ETH; rates = Financials; equity =
   Indices except VX; vol = VX; comm = Energy, Grains, Meats, Metals, Softs, Forestry. A class enters CXS only when it
   has at least 2 eligible markets (unchanged rule).
3. Point-in-time eligibility, reviewed at the first decision of each month: at least 252 stitched daily observations;
   median daily volume of the near contract over the last 252 sessions at least 1,000 contracts; median daily volume of
   the next contract over the same sessions at least 100 ("actively traded next contract"); at least 126 carry values.
   No return or P&L enters. A market leaves when it fails and is closed at the next decision.
4. Contracts: the 20 original markets keep their exchange cycles (XS-001). Every other market uses a liquidity rule
   because its cycle was not specified in advance: among contracts not past the roll date, ordered by expiry, a
   contract is "liquid" if its median volume over its last 21 bars is at least 10% of the largest such median in the
   chain; near = the first liquid contract, next = the following liquid contract. Roll timing: rates, grains, meats,
   metals, softs and forestry roll 5 business days before the business day preceding the first day of the expiry
   month; energy, equity, fx, crypto and vol roll 5 business days before expiry.
5. Before the strategy arms run, one probe run (ARM PROBE, no sleeves, no positions) logs for every candidate only the
   months in which it was eligible and its class. The resulting list and counts by class are committed as an addendum
   before any XS-002 arm is launched. No return statistic is computed or read in the probe.
6. Code check: arm CHK-T12 runs the new harness with the XS-001 S-T12 configuration; it must reproduce XS-001 S-T12
   (final equity 1,956,288) before the arms are read.

XS-002 arms (one run each): X2-S-CXS (CXS broad), X2-S-CTS (CTS broad), X2-B-TC (T12 + CXS broad, 7.07% each),
X2-B-TCT (T12 + CTS broad, 7.07% each). Reported as XS-001, plus a split of the full window at 2017-01-01 to answer
whether breadth changes the 2017 onward result, and the mean number of eligible markets by class.

## XS-003 curve relative value, DV01-neutral (one run, arm X3-RVD)
* Pairs: ZT/ZF, ZF/ZN, ZN/ZB. Signal and position rule exactly XS-001 RV (cumulative spread of vol-standardised
  returns, 252-session z-score, open at |Z| >= 2, close at the zero crossing or after 126 sessions).
* Sizing: DV01 per contract estimated each day as the absolute slope of the market's daily dollar change per contract
  on the daily change (basis points) of a fixed Treasury par yield from QC's US Treasury Yield Curve dataset over the
  last 252 common sessions (ZT on 2-year, ZF on 5-year, ZN on 7-year, ZB on 20-year: fixed approximations of the
  cheapest-to-deliver maturities). An open pair holds n_a = s u / DV01_a and n_b = -s u / DV01_b (equal and opposite
  DV01), with u = pair target / sd(dy_b - dy_a), pair target = 10% x equity / sqrt(252) / sqrt(3), sd over 252 common
  sessions in basis points. Requires 126 common sessions.
* Notional budget: total gross notional of the book at most 20 x equity; if exceeded, all positions are scaled down
  by the same factor (DV01 neutrality kept). The 2 x equity per-market cap of XS-001 does not apply in this arm; the
  40% margin cap and the 1.5x ex-ante check do.
* Reported: as XS-001, plus gross notional / equity (mean, p95, max), margin / equity, days the budget binds, DV01
  estimates, and DV01 imbalance after rounding.

## Sensitivity (not an executed book)
For each XS-002 carry arm and XS-003, a daily returns blend with CE-M1-R0's own returns, each scaled by 1 / sqrt(2)
(equal risk weights at the two standalone 10% targets), reported only as a returns blend: no margin, rounding, netting
or costs of combination are modelled.

## Reading rules (unchanged)
Worth a prospective record only if positive net over the full window, correlation with CE-M1-R0 below 0.3 in every
period, and the executed combined book improves Sharpe over S-T12 without a deeper max drawdown.
