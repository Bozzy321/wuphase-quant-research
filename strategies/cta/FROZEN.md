# Frozen CTA candidates (28 Nov 2026)
| Role | Folder | QC backtest | Discovery result (2009-06 to 2022) |
|---|---|---|---|
| PRIMARY | candidates/A2D-v1 | da72c99008f0039bb9bdc31456071ee3 (first run 26c74cbe...) | CAGR 4.96%, vol 12.18%, Sharpe 0.45, maxDD -21.5%, final 19,291,357 |
| CHALLENGER | challengers/A2D-WEEKLY-v1 | 08f71933a807ee436640af00317fd87f | CAGR 6.59%, vol 12.98% (6.24% at base vol), Sharpe 0.54, maxDD -22.5%, final 23,775,820 |
| REFERENCE | corrected base C1 (POLICY BASE, F0, DAILY) | 27b14ce5..., 4ae75d7c... | CAGR 3.45%, Sharpe 0.33, maxDD -25.3%, final 15,853,016 |

A2-D is persistent directional management with a 0.5 minimum exposure rule, not a pure direction-only change: once a
trade graduates (age >= 21 sessions and progress >= 1 entry-volatility unit, persistent), direction follows the slow
forecast (f130, f260); exposure is max(|F| if F agrees, 0.5); exit when the slow forecast changes sign; same-direction
re-entry needs a new observation episode or a new extreme. The weekly challenger executes discretionary size changes of
established positions only at the first decision of each ISO week; invalidation, exits, cap breaches and rolls stay
daily. Neither is modified by later research; any change is a new version with its own prospective record.
