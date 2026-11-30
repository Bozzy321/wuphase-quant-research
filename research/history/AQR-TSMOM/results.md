# AQR Time Series Momentum factors: decade-scale investor outcomes (2026-11-30)

Source: AQR Capital Management, "Time Series Momentum: Factors, Monthly",
https://www.aqr.com/insights/datasets/time-series-momentum-factors-monthly (file Time-Series-Momentum-Factors-Monthly.xlsx,
page dated May 29, 2026), downloaded through Chrome on 2026-11-30 with Bowen's permission. Copyright 2012 Moskowitz, Ooi
and Pedersen; AQR reconstructs the full history at each update, so a later download may differ. Raw returns are not
committed; fetch_parse.js reproduces them. Classification: published third-party strategy returns (12-month time
series momentum, 1-month holding, about 58 instruments, monthly, gross of fees and trading costs, excess of cash).
Not market data, not validation of any WuPhase rule; used for investor outcomes and context (mandate s6).
Exposure: not previously used by WuPhase research.

## Whole sample, 1985-01 to 2026-05 (497 months, excess returns)
| Series | ann. mean | vol | Sharpe | CAGR | max DD | longest underwater |
|---|---|---|---|---|---|---|
| TSMOM (all) | 12.2% | 12.5% | 0.98 | 12.1% | -27.9% | 78 months |
| Commodities | 9.7% | 14.9% | 0.65 | 8.9% | -46.3% | 124 months |
| Equity indices | 15.0% | 27.6% | 0.55 | 11.8% | -80.5% | 112 months |
| Fixed income | 17.9% | 29.5% | 0.61 | 14.4% | -56.1% | 41 months |
| Currencies | 10.1% | 18.4% | 0.55 | 8.8% | -47.1% | 74 months |

## By decade (TSMOM all)
1985-89 Sharpe 1.64 (CAGR 21.1%); 1990s 1.61 (18.3%); 2000s 1.13 (14.6%); 2010s 0.46 (5.2%, max DD -22.9%,
underwater up to 46 months); 2020-26 0.32 (3.4%); 2023-26 alone 0.37 (3.3%, max DD -14.8%).

## Investor outcomes
Rolling annualised returns: 3 years median 13.9%, 10th percentile -0.7%, negative in 11% of windows (worst -8.3%);
5 years median 13.9%, p10 1.1%, negative 7% (worst -5.6%); 10 years median 14.6%, p10 3.2%, negative 3% (worst -0.8%).
Underwater spells longer than two years: 2016-03 to 2022-09 (78 months) and 2022-10 to 2026-04 (42 months).

## Fixed episodes (cumulative, chronology fixed before computing)
1987 crash -4.6%; 1990 Gulf +12.9%; 1994 bond rout -11.8%; 1998 LTCM +5.7%; 2000-02 bear market +50.9%; 2008 GFC
(2007-11 to 2009-03) +26.8%; 2009 reversal -12.4%; 2011 euro crisis -6.9%; 2020 Covid +9.0%; 2022 inflation +24.7%;
2023-01 to 2026-05 +11.6%.

## Reading (context only)
1. A slow 12-month trend portfolio made money in every decade, but its risk-adjusted return fell from about 1.6 in the
   1980s-90s to about 0.3-0.5 since 2010. Our own research period (2009 onward) is the weak half of a 40-year record.
2. Long underwater spells are normal even for a strong factor: 78 months ended only in 2022. Investor-outcome
   expectations for any WuPhase CTA should be set against this, not against 2010-2026 alone.
3. The big paydays were slow, grinding repricings (2000-02 +51%, 2008 +27%, 2022 +25%); the losses came at abrupt
   reversals (1987, 1994, 2009, 2011). That matches the SB-009 payoff picture: the edge lives in a few long repricings.
4. In 2023-26 the 12-month factor was positive gross (+11.6%) while A2-D lost: consistent with SB-005 (slow monthly
   rules held up) and with A2-D's shorter-horizon content. It does not validate H-SLOWFREQ (gross, different universe,
   no costs), and W1 showed the same slow rule lagging A2-D in 2008.
