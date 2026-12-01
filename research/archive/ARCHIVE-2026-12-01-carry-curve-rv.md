# Archive note: carry and bond-curve relative value implementations (2026-12-01)

Decision (Bowen, mandate 2026-12-01b): the carry and curve relative value implementations tested in XS-001, XS-002 and
XS-003 are archived as unsupported. No rescue by parameter optimisation. The verdict covers these implementations on
QC data 2010-2026 at USD 1M, not carry or relative value as economic ideas in general.

| Implementation | Record | Result |
|---|---|---|
| Cross-sectional carry, 20 markets (XS-001 S-CXS) | research/strategies/combined/results.md | Sharpe -0.20 |
| Time-series carry sign, 20 markets (XS-001 S-CTS) | same | Sharpe 0.03 |
| Pairs RV grains, metals, FX (XS-001 S-RV) | same | Sharpe -0.60 |
| Broad cross-sectional carry, 28 eligible markets (XS-002) | research/strategies/combined/results-XS-002-003.md | Sharpe -0.42 |
| Broad time-series carry sign (XS-002) | same | Sharpe 0.01 (0.86 in 2010-16, -0.53 in 2017-26) |
| DV01-neutral Treasury curve RV (XS-003) | same | Sharpe -0.63, negative in every period |
| Trend plus carry or RV in one $1M book, and returns blends with CE-M1-R0 | both | worse than trend alone in every case |

Findings kept: time-series carry paid in 2010-16 and stopped; correlation with trend near zero on average but swings
between about -0.5 and +0.5; no source hedged trend's losing months; DV01-neutral curve RV at $1M needs about 10x
gross notional (20x at peak) and up to 44% margin; a 28-market carry book at $1M has 36% to 53% of targets rounding to
zero; QC's next-contract volume makes deferred quarterly FX, ZB and NKD ineligible for a liquid-next-contract rule.
Roll yield itself is large and changed sign in 2023-26 for several markets (research/node2/results-contract-economics.md).
