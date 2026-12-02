# POL-DIV: US versus euro area policy divergence in EUR/USD futures (registered 2026-12-02, before any run)

## 30-second story
Exchange rates follow expected policy paths. When the market prices the Fed tighter relative to the ECB, the 2-year
yield gap between the US and the euro area widens and capital moves toward the dollar; this repricing is gradual
because policy expectations update over weeks, not in one day (uncovered interest parity fails at short horizons, and
the change in the 2-year differential is a standard driver of EUR/USD). Each month we take the direction of last
month's change in the US minus euro area 2-year yield gap and hold 6E for the next month.

## Rules
* Data: US 2-year par yield (QC USTreasuryYieldCurveRate) and euro area AAA 2-year spot yield (QC ECBYieldCurve,
  AAA_SPOT, published by the ECB each business day for the prior day). Both are market quotes without revisions.
  Point in time: the signal uses only observations dated on or before the last business day of the previous month,
  read at the first decision (19:00 New York) of the new month, so the ECB value is at least one day old.
* Signal: gap G = US2y minus EA2y. Delta = G at the end of last month minus G at the end of the month before. Delta
  above zero: short 6E (dollar up); below zero: long 6E; zero: flat.
* Instrument: 6E by the DATAFIX contract chain (nearest quarterly contract, rolled 5 business days before last trade;
  serial months never held, DD-009).
* Risk: 10% annualised volatility of equity ex ante (61-session EWMA of held-contract dollar moves), set at the monthly
  decision and held until the next monthly decision (rolls carried at the same quantity). Whole contracts (6E only;
  the size is about 8 to 12 contracts at $1M, so rounding is small). Notional cap 2x equity.
* Exit: next monthly decision (flip, resize or stay).
* Costs: QC Interactive Brokers fees plus 1 tick slippage per contract per fill; fills at the next open.
* Capital USD 1,000,000; dates 2009-07-01 to 2026-11-30; statistics from 2010-01-04.

## Decision rule (fixed in advance)
Same as POL-PFD.
