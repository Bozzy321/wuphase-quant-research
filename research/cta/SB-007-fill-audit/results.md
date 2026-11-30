# SB-007 Order-level fill and cost audit of the Stage B A2-D run (BD2), 2026-11-30

Status: DONE (audit, no strategy change). Source: QC backtest 76eab85bc8554c0d0298fba1cfc7f102 (BD2, project 40112505,
A2-D 1x, 2009-06-01 to 2026-10-31, report window from 2023-01-01). Method: every order read through the QC orders API
(42,447 orders, 425 pages, no failed pages), aggregated in the browser (order_audit.js), then a sample of fills checked
against the traded contract's own daily bars on the research node (cells 8 to 11). Order rows and prices are not
committed (licensed data); the code and the counts are.

## 1. Fees and contracts reconcile three ways
| | QC statistic "Total Fees" | Sum of order fee events | Strategy's own ledger |
|---|---|---|---|
| Full run fees | 714,396.79 | 714,397 | (shadow/runtime "Fees" -714,396.79) |
| Window fees (2023+) | | 180,644 | 180,556 |
| Window contracts | | 73,552 | 73,516 |
Full-run fees match to the cent. The window differences (88 USD, 36 contracts) are the boundary: the audit classifies an
order by fill time, the strategy by its decision date, so fills from the 30 Dec 2022 decision land in the audit's window.
Order count 42,447 equals QC's "Total Orders". 8 orders have no fill: they are the last orders submitted on the final
decision day, after which the run ended. No other unfilled, partial or rejected orders.

## 2. How LEAN fills these orders (verified, not assumed)
The harness trades daily bars and decides at 19:00 New York. On all 380 sampled fills (all 232 fills more than 2% away
from the submission mid, plus 148 ordinary fills taken at a fixed stride), the fill price is within 0.1% of the quote
open of the NEXT daily bar (median distance 0.013%, which is the 1 tick slippage model), with the fill stamped at that
bar's close. So every order executes at the next session open (Sunday evening open for Friday decisions), plus 1 tick
model slippage on top of the quoted side. Median deviation from the submission mid is 2.0 ticks.
* This is a timing lag, not a cost: the harness already books it as "timing drift" inside its signed slippage. In the
  Stage B window the fill-vs-submission-mid total is 803k (harness signed slippage vs its own reference: 987k).
* Large deviations (232 fills beyond 2%) are real overnight and weekend gaps, concentrated in 2025-2026 energy and
  metals (CL 58, NG 72, HG 20, SI 19, GC 14) when those markets gapped most. They are not fill errors.
* Realism note: the next daily bar opens at 18:00 New York (grains 20:00), one hour before the 19:00 decision for most
  markets. The decision never sees that open, so there is no look-ahead in the signal; the fill price is a proxy for
  trading at the first liquid price after the decision. Thin overnight spreads may be wider than the 1 tick modelled.

## 3. Data defect found: bad quote opens in thin contracts (DD-007)
20 of the 380 sampled fills sit more than 1% outside the same bar's traded high-low range, 7 by more than 3%. These are
fills at a quote open that the traded market never touched. Clear cases: ZSX14 on 25 Aug 2014 (quote open 12.34 while
the contract traded 10.26 to 10.37, i.e. the old-crop price on the new-crop contract), NKD Z22 on 2 Sep 2022 (ask open
30,475 vs trades 27,290 to 27,720), NKD M12 on 2 Apr 2012 (+7.4%), NKD M21 on 8 Mar 2021 (-5.3%). NKD dominates (14 of
the 61 fills more than 0.2% outside the range); its quoted spread is sometimes 10% wide.
* P&L effect, valuing each of those fills at the same bar's traded open instead: -341k over 2009-2026 for A2-D (cost to
  the strategy, so the backtest is pessimistic there), of which +5.5k falls in the Stage B window. Almost all of it is
  2021-2022 NKD (-280k). Stage B's classification is unaffected (window effect 0.03% of equity). The discovery-period
  (2009-2022) A2-D figures carry about -0.25% per year on average from this defect, mostly in 2021-2022. Stage A traded
  other markets (YM 6C 6S PL PA HO RB ZL ZM HE); PL, PA and HE are thin too, so its fills are audited separately (s5).
* Not fixed in the frozen harness. For any new candidate, the run should either exclude a fill price outside the bar's
  traded range (fill at the traded open) or drop NKD quotes wider than a set multiple of the median spread. Logged as
  DD-007.

## 4. Harness reporting defect found while reading the run (RD-001)
The Stage B runs report "errors 20" in "A run". Cause: in on_end_of_algorithm the report window truncation of the
equity list happens before the episodes still open at the end are closed, so _ep_close indexes the truncated list with
a full-history index and raises IndexError (caught, counted, the episode dropped). Every market held a position on
30 Oct 2026, so 20 open episodes are missing from the episode records. Effect: Stage B lifecycle tables (M2 bands),
M3/M4 counterfactuals and the P1 to P7 trade statistics exclude the trades open at the end of the window, which are the
longest and largest survivors. Equity, returns, fees, the yearly A2-D minus base test and the Stage B classification
are untouched (they never use episode records). Stage A is unaffected (no report window, errors 0 path).
Fix R2: close open episodes before the truncation. Reporting-only rerun of the A2-D and base Stage B output runs that
use episode records, in a separate project (40214496), verified trade-identical to the originals. Results in
validation/A2D-v1-EVAL/stage-B-results-R2-reporting-fix.md.

## 5. Stage A fills (AD2, reserved markets, A2-D 1x)
All 17,652 orders read (fees 410,072.92, equal to QC's Total Fees to the cent; 5 final-day orders unfilled). Only 9
fills sit more than 2% from the submission mid (ZL 2, ZM 2, RB 2, HE 2, PA 1). Research-node check (cells 12 and 13) on
those 9 plus every 120th order (155 fills): every fill again equals the next bar's quote open plus slippage, but 89 of
the 155 fills lie outside that day's TRADED high-low range (21 by more than 1%, 6 by more than 3%). For these markets
QC's daily trade bars and quote bars do not cover the same prices: the trade bar looks like a day-session or thin
trade record while the quote opens overnight. That is a data-consistency limit, not proof of bad quotes.
P&L effect on the sample, moving each outside fill to the nearest traded price: +3.5k in the strategy's favour (to the
traded open: +29k); mean absolute effect 2.2k per fill on 509k mean notional (0.4%). The errors are large per fill
but have no measurable sign, so they add noise rather than bias. Scaling the stride part of the sample to all fills
gives a net effect of the order of a few hundred thousand dollars either way over 13.5 years, against Stage A's A2-D
minus base margin of about +0.5 pp a year (roughly 50k a year). Conclusion: Stage A's PASS margin is within the
execution-data noise of these thin markets. This strengthens, not changes, the existing label FRAGILE.

## Hypothesis log
H-FILLS-001 (QC fills of the harness are valid and costs are as reported): SUPPORTED with one data defect (DD-007, thin
contract quote opens). H-EXEC-LAG (the next-open fill lag costs or adds return): open, belongs to the execution study.
