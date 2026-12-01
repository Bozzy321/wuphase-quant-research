# XS-002 broad carry and XS-003 DV01-neutral curve RV: results (native LEAN, QC data, 2026-12-01)

Registered before any code or probe (registration-XS-002-003.md, commit 84b68b6); universe and YLAG fixed from the
probe before any arm (addendum-XS-002-universe.md, commit 63f7db3). One run per arm, no parameter changed. USD 1M,
statistics 2010-07-01 to 2026-10-30, net of QC fees and modelled 1-tick slippage, no cash yield. In-sample history:
diagnostic, not validation. XS-001's results stand unchanged.

## Harness and checks
QC project 40239144 "WuPhase XS-002-003 broad carry and curve RV (research)"; main.py ck 103104651 (src/main2.py),
xcfg ck CHK-T12 329711, X2-S-CXS 344037, X2-S-CTS 343553, X2-B-TC 357552, X2-B-TCT 367018, X3-RVD 327847, all read back
before compiling. No runtime errors in any run.
* Reproduction: CHK-T12 (f706ce2ffd3d4647cd71981c127c2260) ends at 1,956,288 with fees 57,244 and 46,280 contracts,
  identical to XS-001 S-T12. The new harness does not change the XS-001 code paths.
* The eligibility actually used in the arms matches the probe month for month (EL line of X2-S-CTS).
* Analysis: src/analyse.js against CE-M1-R0 (backtest 6acf7bd5c4aeeabc6726b119bfc68349, prepCE alignment as XS-001).

## Main table
| arm | backtest | CAGR | vol | Sharpe | max DD (trough) | longest underwater | corr. with CE-M1-R0 daily / monthly | corr. with S-T12 daily / monthly |
|---|---|---|---|---|---|---|---|---|
| X2-S-CXS (broad carry, cross-sectional) | 6338aa2a3778c9438209b3e218beaf3d | -4.85% | 10.23% | -0.423 | -67.2% (2026-10) | 3,541 | 0.129 / 0.110 | 0.176 / 0.112 |
| X2-S-CTS (broad carry, time series) | 99095fbf23a1a18e33a792ab371933dd | -0.42% | 9.93% | 0.009 | -51.7% (2026-09) | 1,835 | 0.141 / -0.078 | 0.149 / 0.005 |
| X2-B-TC (T12 + broad CXS, 7.07% each) | e9fe5bbbf830de79553fcff33482851c | -1.18% | 11.55% | -0.042 | -42.9% (2020-10) | 3,477 | 0.576 / 0.663 | 0.745 / 0.752 |
| X2-B-TCT (T12 + broad CTS, 7.07% each) | a5543df0cd5dab2cb93d6f2e01e4c313 | +2.20% | 11.30% | 0.245 | -31.0% (2025-07) | 2,910 | 0.594 / 0.570 | 0.763 / 0.749 |
| X3-RVD (curve RV, DV01 neutral) | 11a9984c465e48e0120bdc33a2a41343 | -5.58% | 8.33% | -0.631 | -63.5% (2026-09) | 4,093 | -0.072 / -0.058 | n.r. |
| reference: S-T12 (XS-001) | 38a5720b5bb2c339a9910e8782c80bec | +4.32% | 11.14% | 0.426 | -31.3% | 1,613 | 0.756 / 0.846 | 1 |
| reference: XS-001 S-CXS / S-CTS (20 markets) | b5cb54de / 703a1800 | -3.03% / -0.24% | | -0.202 / 0.030 | -64.6% / -51.6% | | | |

## By period (CAGR / Sharpe / max DD)
| arm | 2010-12 | 2013-16 | 2017-19 | 2020-22 | 2023-26 |
|---|---|---|---|---|---|
| X2-S-CXS | +6.25 / 0.61 / -11.3 | -8.70 / -0.80 / -40.4 | -6.99 / -0.62 / -23.4 | 0.00 / 0.05 / -16.3 | -9.78 / -0.94 / -36.9 |
| X2-S-CTS | +3.66 / 0.46 / -9.5 | +10.66 / 1.04 / -10.6 | +0.16 / 0.07 / -18.8 | -5.25 / -0.45 / -27.7 | -11.06 / -1.03 / -40.0 |
| X2-B-TC | +5.49 / 0.48 / -17.8 | -3.25 / -0.22 / -23.8 | -8.70 / -0.68 / -31.1 | +10.82 / 0.88 / -10.4 | -6.27 / -0.57 / -24.3 |
| X2-B-TCT | +3.05 / 0.34 / -17.9 | +11.90 / 0.95 / -12.4 | -3.63 / -0.23 / -22.8 | +2.90 / 0.29 / -17.4 | -4.71 / -0.44 / -23.9 |
| X3-RVD | -3.66 / -0.39 / -11.4 | -2.41 / -0.26 / -14.7 | -7.53 / -1.03 / -25.0 | -12.74 / -1.58 / -38.6 | -2.55 / -0.21 / -22.4 |

## Does breadth change the 2017 onward result? (CAGR / Sharpe)
| series | 2010-07 to 2016-12 | 2017-01 to 2026-10 |
|---|---|---|
| X2-S-CXS (28 markets) | -3.22 / -0.25 | -6.10 / -0.56 |
| X2-S-CTS (28 markets) | +8.17 / 0.86 | -5.89 / -0.53 |
| X2-B-TC | +0.18 / 0.07 | -2.13 / -0.13 |
| X2-B-TCT | +8.76 / 0.77 | -2.00 / -0.12 |
| X3-RVD | -2.99 / -0.33 | -7.30 / -0.82 |
| S-T12 (CHK-T12) | +3.72 / 0.38 | +4.82 / 0.47 |
| CE-M1-R0 | +6.11 / 0.64 | +5.70 / 0.57 |
No. With broader commodities, time-series carry was strong before 2017 (Sharpe 0.86) and lost after (-0.53), the same
pattern as XS-001; cross-sectional carry was negative in both halves. Trend held up in both halves.

## Correlation stability and trend's losing months
| arm | monthly corr. with CE by period (2010-12, 13-16, 17-19, 20-22, 23-26) | rolling 252-session daily corr. min / median / max | CE losing months (84): arm mean, share positive, corr. | CE other months (111): arm mean |
|---|---|---|---|---|
| X2-S-CXS | 0.24, -0.12, 0.23, 0.41, -0.22 | -0.19 / 0.13 / 0.52 | -0.50%, 42%, 0.18 | -0.26% |
| X2-S-CTS | 0.02, 0.30, 0.26, -0.54, -0.43 | -0.45 / 0.20 / 0.49 | +0.03%, 51%, -0.01 | -0.05% |
| X2-B-TC | 0.72, 0.60, 0.79, 0.80, 0.28 | 0.29 / 0.56 / 0.83 | -2.06%, 20%, 0.54 | +1.51% |
| X2-B-TCT | 0.76, 0.72, 0.72, 0.48, 0.04 | 0.18 / 0.64 / 0.79 | -1.57%, 29%, 0.41 | +1.60% |
| X3-RVD | -0.34, 0.46, -0.58, 0.09, -0.22 | -0.36 / -0.06 / 0.21 | -0.26%, 46% | -0.60% |
CE-M1-R0's own mean in its losing months: -2.15%.

## Crisis windows (cumulative %)
| window | X2-S-CXS | X2-S-CTS | X2-B-TC | X2-B-TCT | X3-RVD | CE |
|---|---|---|---|---|---|---|
| Aug 2011 | +4.9 | -2.4 | +4.2 | -2.3 | +1.3 | +1.0 |
| Jul-Dec 2014 | -14.1 | +5.5 | -1.0 | +14.4 | -5.6 | +0.5 |
| Aug 2015 | -0.7 | -7.3 | -2.8 | -7.6 | -3.2 | -2.2 |
| Oct-Dec 2018 | -5.9 | +1.1 | -13.3 | -6.5 | +0.4 | -10.4 |
| Feb-Apr 2020 | -2.3 | -11.3 | +2.4 | -1.8 | +2.0 | +9.6 |
| 2022 | +14.6 | -5.4 | +27.1 | +8.0 | -14.5 | +24.0 |
| Apr 2025 | -2.1 | -8.5 | -0.8 | -7.8 | -6.4 | +5.8 |

## Implementation
| arm | contracts | fees | modelled 1-tick slippage | margin/equity mean / max | cash reserve min | rounding median; share of nonzero targets rounding to 0 |
|---|---|---|---|---|---|---|
| X2-S-CXS | 21,870 | 40,445 | 152,369 | 12.5% / 31.3% | 68.7% | 0.31; 36.1% |
| X2-S-CTS | 42,414 | 78,894 | 314,097 | 7.5% / 26.0% | 74.0% | 1.00; 52.5% |
| X2-B-TC | 40,392 | 62,814 | 241,302 | 13.1% / 38.4% | 61.6% | 0.16; 21.4% |
| X2-B-TCT | 64,801 | 109,330 | 425,576 | 10.1% / 23.5% | 76.6% | 0.16; 26.4% |
| X3-RVD | 20,491 | 50,613 | 229,258 | 8.0% / 44.1% | 55.9% | 0.013; 0% |
Broad universe granularity: with 23 eligible markets on average, a third to a half of the carry targets are below half
a contract and round to zero; standard contracts in livestock, energy products and grains are too large for a 10%
book spread over 28 markets at USD 1M. This is an implementation finding of the registered design.

## X3-RVD: what DV01-neutral curve RV needs at USD 1M
Median DV01 estimates (dollars per basis point per contract): ZT 34.9, ZF 45.9, ZN 75.1, ZB 166.0 (plausible for the
contracts). Gross notional / equity: mean 10.3, p95 20.0, max 20.0; the 20x budget bound on 631 days. Margin/equity
mean 8.0%, max 44.1% (above the 40% cap: the cap acts on an estimate made before trading, which understated margin on
some days). The 1.5x ex-ante check fired 169 times. Pair openings: ZT/ZF 21, ZF/ZN 22, ZN/ZB 24. So curve RV is
executable DV01 neutral at USD 1M only with about 10 to 20 times equity in gross Treasury notional and up to about 44%
of equity in margin as QC models it (QC charges outright margin per leg; exchange spread margin would be lower). It
lost money in every period (Sharpe -0.21 to -1.58), worst in 2020-22 (-38.6% drawdown) as the curve repriced.

## Returns-blend sensitivity with CE-M1-R0 (NOT an executed book: no margin, rounding, netting or combination costs)
Daily returns of each arm and of CE-M1-R0, each scaled by 1 / sqrt(2):
| blend | CAGR | vol | Sharpe | max DD | 2010-16 | 2017-26 |
|---|---|---|---|---|---|---|
| CE-M1-R0 alone | +5.85 | 10.08 | 0.596 | -25.2 | +6.11 / 0.64 | +5.70 / 0.57 |
| CE + X2-S-CXS | +0.65 | 10.82 | 0.113 | -34.7 | +2.12 / 0.25 | -0.35 / 0.02 |
| CE + X2-S-CTS | +3.95 | 10.71 | 0.406 | -31.8 | +10.34 / 0.94 | -0.12 / 0.04 |
| CE + X3-RVD | +0.15 | 8.94 | 0.061 | -31.0 | +2.27 / 0.29 | -1.18 / -0.08 |
Even as a frictionless blend, every combination lowers the structural CTA's Sharpe and deepens its drawdown.

## Reading (registered rules)
1. None of the five arms is worth a prospective record. Broad carry XS and curve RV lose money; broad carry TS is flat;
   both executed combined books are worse than trend alone (Sharpe -0.04 and 0.25 against 0.43 for S-T12) and the
   returns blends are worse than CE-M1-R0 alone.
2. Breadth did not rescue carry. The mechanical rule added commodities (8 to 18) but removed most currencies, ZB and
   NKD (deferred quarterly contracts fail the next-contract volume test), so the test is broader in commodities and
   narrower in FX. The post-2016 failure is unchanged.
3. Correlation with trend is again low on average but unstable (rolling one-year from about -0.45 to +0.52, period
   values from -0.58 to +0.46), and no new source paid in trend's losing months on average.
4. DV01-neutral sizing fixed the implementation defect of XS-001 RV (no capped legs; DV01 estimates plausible) and the
   result is still clearly negative: the XS-001 curve conclusion was not an artefact of the notional cap.
