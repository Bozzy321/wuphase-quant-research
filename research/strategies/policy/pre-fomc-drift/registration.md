# POL-PRE: pre-FOMC announcement drift in equity index futures (registered 2026-12-02, before any run)

## 30-second story
Lucca and Moench (Journal of Finance 2015, "The Pre-FOMC Announcement Drift") found that from 1994 to 2011 a large
share of the US equity premium was earned in the 24 hours before scheduled FOMC statements: the S&P 500 rose about
49 bp on average in that window. Proposed reasons are a premium for bearing the resolution of policy uncertainty and
dealer inventory effects. After publication the effect weakened (for example Kurov, Wolfe and Gilbert, Finance
Research Letters 2021, "The disappearing pre-FOMC announcement drift"). We hold ES and NQ from the close before the
decision day to just before the statement, and report the decay by period honestly.

## Rules
* Events: scheduled decision days 2010 to 2026 in src/fomc.py. The Sunday 2020-03-15 action has no pre-announcement
  session and is excluded; unscheduled actions are excluded.
* Entry: 15:58 New York on the last session before the decision day (minute bars, regular trading hours), market
  orders in the mapped front contract (QC continuous future, open interest mapping; DI-001 lists any mapping as clean
  for equity index futures).
* Exit: 5 minutes before the statement: 13:55 for 14:00 and 14:15 releases, 12:25 for the eight 12:30 releases
  (src/fomc.py). This is the intraday version (Lucca and Moench's window ends at the announcement). As a reporting only
  comparison the algorithm also records the close to close version (15:58 to 15:58 on the decision day), untraded.
* Risk: per event each index is sized to 0.5% of equity daily volatility (61-session EWMA of 15:58 to 15:58 returns),
  so the event carries about 1% of equity daily risk; notional cap 2x equity per index. ES and NQ whole contracts;
  from 2019-07-01 the remainder goes to MES and MNQ (launched May 2019).
* Costs: QC Interactive Brokers fees plus 1 tick slippage per contract per fill.
* Capital USD 1,000,000; dates 2009-10-01 (volatility warm up) to 2026-11-30; statistics from 2010-01-04.
* Reporting as POL-PFD, plus mean event return in index points and in bp of notional by period, hit rate, and the
  close to close comparison.

## Decision rule (fixed in advance)
Same as POL-PFD: net Sharpe at least 0.3 and net P&L positive in at least two of the three periods before any
combined run. Because exposure is about 8 days a year, the standalone CAGR is expected to be small at this risk.
