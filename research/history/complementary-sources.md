# Complementary return sources to trend: short evidence note (2026-11-30)

Mandate 2026-11-30e s7 ("complementary return sources rather than one CTA for every environment"). This is a dated,
sourced note, not a mandate proposal. The question: which documented return sources are economically different from
trend, tend to pay when trends are scarce, and could be tested on QC data. Grades as in economic-drivers.md.

## Candidates worth testing on QC data

### 1. Carry across rates, FX, commodities and equity indices (most credible)
* Evidence: Koijen, Moskowitz, Pedersen and Vrugt ("Carry", Journal of Financial Economics, 2018; samples from the
  1970s to 1990s depending on class, to 2012). Carry predicts returns in every asset class studied; a diversified
  global carry factor had an annualised Sharpe ratio of about 1.2, against about 0.4 for passive exposure; single-class
  carry Sharpe ratios average about 0.8 (equities 0.91, bond level 0.52, bond slope 1.03, commodities 0.60,
  currencies 0.68). The authors state that carry is not explained by value, momentum or time-series momentum; we did
  not extract a correlation coefficient. Grade A.
  https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf
* Out of sample over a century: carry survives in Ilmanen et al. (JOIM, 2021) with the general 30% out-of-sample
  haircut. Grade A. https://www.aqr.com/Insights/Research/Journal-Article/How-Do-Factor-Premia-Vary-Over-Time-A-Century-of-Evidence
* Interaction with trend: Bhansali, Davis, Dorsten and Rennison (PIMCO; Journal of Portfolio Management, 2015; 20
  futures markets, 1960-2014 with cash proxies) find carry predicts returns almost unconditionally, trend works far
  better when carry agrees, and the pattern also holds in 1960-82 rising rates. Grade C.
  https://jacobslevycenter.wharton.upenn.edu/wp-content/uploads/2015/05/Carry-and-Trend-in-Lots-of-Places.pdf
* Crisis behaviour: opposite to trend. Carry's worst periods (1972-75, 1980-82, August 2008 to February 2009) coincide
  with global recessions and liquidity crises (Koijen et al.); FX carry has crash risk with negative skew from sudden
  unwinding when funding liquidity dries up (Brunnermeier, Nagel and Pedersen, NBER Macroeconomics Annual 2008).
  In the same 2007-11 to 2009-03 window the AQR trend factor gained 26.8% (our AQR-TSMOM table).
  https://www.nber.org/papers/w14473
* Why it fits our problem: carry is paid for holding a position while prices do not move; it does not need large moves,
  which are exactly what became scarce (economic-drivers.md s1).
* QC test: QC futures chains give contract-level prices, so carry is measurable point in time as the annualised price
  gap between the front and next contract (commodity term structure; FX basis equals the rate differential; equity
  index basis reflects dividends less funding). Bond futures carry is harder (cheapest-to-deliver); a proxy from the QC
  Treasury Yield Curve (slope plus roll-down) can be labelled as such. Fixed specification from the paper (sign of
  carry, vol-scaled, monthly), one run, report correlation with our TSMOM book and its 2008 and 2023-26 behaviour.

### 2. Value: long-horizon reversal across asset classes
* Evidence: Asness, Moskowitz and Pedersen ("Value and Momentum Everywhere", Journal of Finance, 2013): value and
  momentum premia in eight markets including equity index, bond, currency and commodity futures; value and momentum are
  negatively correlated within and across asset classes, so the combination beats either alone. Updated factors run
  from 1972. Grade A. https://www.aqr.com/Insights/Research/Journal-Article/Value-and-Momentum-Everywhere ;
  data https://www.aqr.com/insights/datasets/value-and-momentum-everywhere-factors-monthly
* Also in Ilmanen et al. (2021) across a century. Crisis behaviour of asset-class value was not established in this
  pass and must be measured before any conclusion.
* Why it fits: value is a convergence premium (Baltas, FAJ 2019, finds convergence premia do not suffer after crowded
  periods, unlike divergence premia such as momentum); it profits from reversals, which hurt trend in 2023-26.
* QC test: in futures the simple value signal is the negative of the 5-year price change (the paper's definition for
  commodities and a common proxy elsewhere; real exchange rates and real yields are better but need macro inputs).
  With QC history from 2007 the signal starts in 2012, so the sample is short; the AQR VME factor file is the
  long-history context. Fixed definition, one run, report its correlation with TSMOM and its 2023-26 behaviour.

### 3. Defensive (betting against beta), conditional candidate
* Evidence: Frazzini and Pedersen ("Betting Against Beta", Journal of Financial Economics, 2014): a long low-beta,
  short high-beta factor earns significant risk-adjusted returns in US equities, 20 equity markets, Treasuries,
  corporate bonds and futures; it does poorly when funding constraints tighten. Grade A.
  https://www.nber.org/papers/W16601
* Crisis behaviour: funding-liquidity sensitive, so it can lose in the same crises where carry loses; its fit as a
  complement to trend is weaker than carry or value.
* QC test: within Treasury futures (ZT, ZF, ZN, ZB) a risk-balanced long short-maturity versus long-maturity position
  is a direct, native test; the equity version needs QC US equities (1998 onward), a different universe.

## Considered and not recommended as complements
* Short volatility (volatility risk premium): Fallon, Park and Yu (FAJ, 2015) report a Sharpe ratio of about 1.0 for a
  global short-volatility composite across 34 markets but substantial tail risk; it loses in exactly the crises where
  trend pays. Economically distinct, but the crisis profile is the opposite of what a trend book needs, and QC option
  data would be required. https://rpc.cfainstitute.org/research/financial-analysts-journal/2015/asset-allocation-implications-of-the-global-volatility-premium
* Cross-sectional momentum: shares the trend mechanism (Moskowitz, Ooi and Pedersen 2012 show it is closely related to
  time-series momentum), so it does not diversify the scarcity problem.

## Summary
The two most credible candidates are cross-asset carry (strongest evidence, needs no large moves, testable natively
from QC contract chains) and asset-class value (negatively correlated with momentum, profits from reversals; short QC
sample). Defensive is a weaker third. Each should be tested with the published specification, once, and judged on its
correlation with our trend book and on 2008 and 2023-26 behaviour, not tuned.
