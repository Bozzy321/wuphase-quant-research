# CE-003 Structural CTA at USD 1M (registered 2026-11-30, before any code is run)

Mandate 2026-11-30e sections 2, 6 and 8 (shadow part). Track B, native LEAN on QC data.

Question: does the CE-002 monthly portfolio (CAP M1 at USD 1M) change when RA-001's actual exposure sizing (R1) replaces
the current sign based IDM sizing (R0), and when the monthly directional decision is kept but contracts are resized
daily (M3) under R1?

Arms, all at USD 1,000,000, CE-002 eligibility rule unchanged (fixed registered capital, point in time candidates and
micro rules, monthly frozen set, at most two markets per economic driver, at least 2 contracts at unit forecast), the
same 12-month sign forecast (TS12M), the same data and window as CE-002 (QC data, START 2009-06-01, END 2026-10-31,
statistics from the first day with a held position):
 CE-M1-R0  CE-002 CAP M1 exactly (monthly decision and monthly hold, R0 sizing). Must reproduce CE-002 backtest
           522d33a0e8bfdc14297edefce91b834a trade for trade; any difference is explained before anything else is read.
 CE-M1-R1  as CE-M1-R0 with R1 sizing (RA-001 amendment 1 item 2: K x sqrt(d'Cd) = 10% x equity / sqrt(252) x
           min(mean |F|, 2), d = class weight x F). Monthly hold, with the mandatory daily actions of M1 (rolls,
           expiry, forced flat, notional cap, overshoot above 1.5 x target).
 CE-M3-R1  monthly directional decision (sign frozen at the first decision of each month, as M3 in H-SLOWFREQ-001)
           with daily resizing under R1 and the harness's 10% buffer; mandatory actions daily.
Rule: no parameter is new or tuned. Every value is the registered value of CE-002, RA-001 or H-SLOWFREQ-001.

Implementation: QC project "WuPhase CE-003 structural CTA (research)". main.py is CE-002's main.py plus two reporting
hooks (src/mk_c3.py, exact replacements); wplib.py, wpra.py, wpce.py unchanged; wpc3.py is a new reporting module with
no trading effect. Arms differ only in wpcfg.py (RA_ARM, SF_HOLD). Read back and checksummed in QC.

Reported for each arm: net and gross (before fees and modelled slippage) CAGR, vol and Sharpe for 2010-12, 2013-16,
2017-19, 2020-22, 2023-26 and the full window; costs per year; cost stress at 2x and 3x modelled slippage (recomputed
from the daily modelled slippage series, first order: sizing path not re simulated); max drawdown and worst day, worst
5, 21 and 63 sessions; longest underwater spell and time to recover; crisis windows (August 2011, July to December 2014,
August 2015, October to December 2018, February to April 2020, calendar 2022, April 2025) with P&L by asset class;
largest market and driver risk share, days with largest driver share above 50% and 60%, days with fewer than 3
effective drivers, mean and worst excess; share of daily held risk variance due to whole contract rounding;
margin/equity; long and short P&L. R0 versus R1 target contracts are compared each day on the same state (both
computed from the same book, forecasts, correlations and equity) and the cause of every difference is classified.
Trading return is reported as the harness produces it (QC pays nothing on idle cash); an illustrative collateral
yield line from public 3-month Treasury bill rates is reported separately and never mixed into a Sharpe ratio unless
stated.

Status of the evidence: the 2009 to 2026 history is inspected and M1 itself was selected from 13 variants on it, so
every number here is selection biased. This is a diagnostic comparison, not a selection test. No arm is chosen on this
history: all three are frozen and registered together for a prospective shadow record
(holdouts/prospective-shadow/registration-CE-2026-11-30.md), which is the only evidence that can count.
