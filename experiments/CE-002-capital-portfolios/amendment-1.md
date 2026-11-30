# CE-002 amendment 1 (2026-11-30, before any code or run): deterministic eligibility and diversification reporting

1. Candidate contracts, point in time. A contract is a candidate on a date only if: its QC data started at least 63
   sessions earlier (no micro before it existed or before QC has its history: MES/MNQ/M2K from 2019-05, M6E/M6A/M6B
   from 2009-03, MJY from 2010-12, MGC from 2010-10, SIL from 2013-06, MCL from 2021-07, plus 63 sessions); and its
   median daily volume over the prior 63 sessions is at least 1,000 contracts (fixed, from QC trade bars). Each of the
   20 markets is represented by its finest candidate contract on that date.
2. Removing the circularity (eligibility depends on allocation, allocation depends on which markets are eligible).
   At each monthly review: (a) start with all represented markets; (b) compute class-equal weights over the current
   set and the IDM; (c) desired contracts at |F| = 1 using trailing 252-session median dollar volatility per contract;
   (d) if any market's desired size is below 2 contracts, remove the ONE market with the smallest desired size (ties:
   higher dollar volatility per contract first, then alphabetical) and go back to (b); (e) stop when all remaining
   markets need at least 2 contracts, or none remain. Then apply the driver cap (at most two markets per economic
   driver, keeping the lowest dollar volatility per contract), recompute weights once more, and freeze the set until
   the next review. No forecast, return or P&L enters any step.
3. Diversification reported for every capital level and month: number of distinct economic drivers held; effective
   number of markets and of drivers (1 / sum of squared ex-ante risk shares); largest single-market risk share; largest
   single-driver risk share. Mandatory daily risk checks as in every harness.
4. Two separate verdicts. Implementation viability: the registered criteria (rounding error, margin, realised vol band,
   costs). Investment viability: at least 4 distinct drivers held on average with effective drivers above 3 and no
   driver above 50% of risk; a portfolio can pass the first and fail the second, and both are reported.
5. Capital 1,000,000 is the primary new-strategy assumption; 100k, 250k and 500k are reported as a separate series.
