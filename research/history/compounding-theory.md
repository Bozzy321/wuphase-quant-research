# Compounding theory for the vol-target frontier: arithmetic mean, volatility, Kelly, skew and ruin (2026-12-01)

Mandate 2026-12-01d part A, sections 1 and 2 (background for the 5 to 30% frontier; not the frontier test itself).
Theory with citations, plus arithmetic on CE-003 and published manager returns (research/history/cta-programmes/
analyse.py, output.txt sections E and F). Quotes are avoided; the rest is paraphrase. Nothing here chooses a vol target.

## 1. Arithmetic mean, volatility and geometric growth
* For a strategy whose log wealth follows a Brownian motion with arithmetic excess return mu and volatility sigma, the
  long-run growth rate of wealth is g = mu - sigma^2 / 2 (Ito's lemma; the standard continuous-time result used by
  Kelly-criterion work, e.g. Thorp 2006, MacLean, Thorp and Ziemba 2010). The sigma^2 / 2 term is volatility drag: it
  is why the median investor compounds at less than the average return.
* With discrete returns R the exact quantity is E[log(1 + R)], which expands as mu - E[R^2]/2 + E[R^3]/3 - E[R^4]/4 ...
  Positive third moment (right skew) adds growth; fourth moment (fat tails) subtracts it. For a strategy levered by a
  factor f the terms scale as f, f^2, f^3, f^4, so skew and tails matter more the higher the leverage.
* Writing the Sharpe ratio S = mu / sigma and treating sigma as the dial (vol target), g(sigma) = S sigma - sigma^2 / 2.
  Growth is a parabola in sigma: it rises, peaks at sigma = S, and returns to zero at sigma = 2S.
* Check on our data (OURS): CE-M1-R1 monthly returns scaled to 5 to 30% vol compound within 0.05 to 1.1 points of
  S sigma - sigma^2 / 2 over 2010-07 to 2026-10 (+5.98% realised versus +5.82% formula at 10%; +15.52% versus +14.45%
  at 30%). The realised excess over the formula comes from the slightly positive quarterly skew and from path order; it
  is not an edge.

## 2. Kelly and fractional Kelly at a Sharpe ratio of about 0.6
* Kelly (Bell System Technical Journal, 1956) showed that maximising the expected log of wealth maximises the
  long-run growth rate. In the continuous Gaussian case the growth-optimal leverage is f* = mu / sigma^2, so the
  growth-optimal volatility equals the Sharpe ratio and the maximum growth rate is S^2 / 2 (Thorp, Handbook of Asset
  and Liability Management, 2006).
* Fractional Kelly c (vol = c S) earns g = S^2 (c - c^2 / 2): half Kelly keeps 75% of the maximum growth with half the
  volatility. MacLean, Thorp and Ziemba (Quantitative Finance, 2010) list the good properties of Kelly (fastest
  asymptotic growth, maximal median) and the bad ones (very large bets, large short-run losses, ruin risk when the
  inputs are wrong) and recommend fractional Kelly to trade growth for security.
* Drawdown arithmetic for the same Gaussian model: the probability that wealth ever falls to a fraction x of its
  starting value is x^(2/c - 1). This is a lower bound on real risk (no fat tails, no gaps, no estimation error) and it
  is about falling below the start, not about drawdowns from later peaks, which over an infinite horizon are certain.

Table: S sigma - sigma^2 / 2 and the Gaussian probability of ever losing 30% or 50% of starting capital.

| Vol target | Sharpe 0.6: growth, fraction of Kelly, P(ever -30%), P(ever -50%) | Sharpe 0.45 | Sharpe 0.3 |
|---|---|---|---|
| 5% | 2.9%, 0.08, 0.03%, 0.000% | 2.1%, 0.11, 0.2%, 0.001% | 1.4%, 0.17, 2.0%, 0.05% |
| 10% | 5.5%, 0.17, 2.0%, 0.05% | 4.0%, 0.22, 5.8%, 0.4% | 2.5%, 0.33, 16.8%, 3.1% |
| 15% | 7.9%, 0.25, 8.2%, 0.8% | 5.6%, 0.33, 16.8%, 3.1% | 3.4%, 0.50, 34.3%, 12.5% |
| 20% | 10.0%, 0.33, 16.8%, 3.1% | 7.0%, 0.44, 28.7%, 8.8% | 4.0%, 0.67, 49.0%, 25.0% |
| 25% | 11.9%, 0.42, 25.8%, 7.2% | 8.1%, 0.56, 39.6%, 16.5% | 4.4%, 0.83, 60.7%, 37.9% |
| 30% | 13.5%, 0.50, 34.3%, 12.5% | 9.0%, 0.67, 49.0%, 25.0% | 4.5%, 1.00, 70.0%, 50.0% |

Sharpe 0.6 is CE-003's backtest (0.59 to 0.64 after costs, before fees). Sharpe 0.45 is roughly the AQR 12-month TSMOM
factor in the 2010s (0.46 gross) and the whole-record net Sharpe of DUNN, EMC and Eckhardt (0.42 to 0.45, OURS). Sharpe
0.3 is the factor's 2020-26 level (0.32) and CE-003 after a 2/20 fee overlay (0.32 to 0.37, OURS).

* Estimation error is the central hazard. The standard error of an annual Sharpe estimate is about
  sqrt((1 + S^2 / 2) / T) for T years of roughly normal, independent returns (Lo, Financial Analysts Journal, 2002; not
  re-read in this pass). For S = 0.6 over 16.3 years it is 0.27, so a 95% band runs from about 0.07 to 1.13. Our level
  is also selection biased (CE-003 was chosen from 13 variants on this history). Sizing at full Kelly for S = 0.6 (60%
  vol) when the true S is 0.3 is twice Kelly: expected growth zero. Sizing at half Kelly for 0.6 (30% vol) is full Kelly
  for 0.3: growth 4.5% with a 50% chance of ever halving.
* Carver (Systematic Trading, 2015, as summarised by CXO Advisory and a reader's notes) recommends half Kelly at most,
  treats Sharpe ratios above about 1.0 as unrealistic whatever the backtest, and sets the vol target from a
  conservative Sharpe; he reports running a 25% target himself and warns that betting above optimal on an overstated
  Sharpe is how traders lose their capital. In later blog work (qoppac, 2022) he ranks strategies by compounded return
  at their optimal leverage and notes that positively skewed strategies justify more leverage than negatively skewed
  ones at the same Sharpe.

Empirical Kelly on monthly excess returns (OURS, analyse.py section E; f is the multiple of the series as traded):

| Series | Sharpe | Monthly skew | Kelly vol, normal approx | Kelly vol, empirical max E[log(1 + f r)] |
|---|---|---|---|---|
| CE-M1-R1 2010-07 to 2026-10, no fees | 0.63 | +0.07 | 63% | 61% |
| CE-M1-R0 same | 0.59 | +0.05 | 59% | 56% |
| DUNN WMA 1984 to 2026 | 0.42 | +0.31 | 42% | 42% |
| Mulvaney 1999 to 2026 | 0.61 | +0.58 | 61% | 60% |
| EMC Classic 1985 to 2026 | 0.45 | +3.47 | 45% | 62% |
| Eckhardt 1991 to 2026 | 0.45 | +0.95 | 45% | 47% |

Reading: where skew is modest the Gaussian Kelly (vol equal to Sharpe) is accurate. Only a very large positive skew
(EMC, driven by one +108% month in 1987) moves the optimum materially. The high-compounding programmes run at native
vols of 31% (DUNN), 38% (Mulvaney) and 41% (EMC), which is between half and full Kelly of their own long-run Sharpe:
they are near the aggressive end, and their 45 to 61% drawdowns are what that region predicts.

## 3. Positive skew, fat tails and their effect on leverage and ruin
* Where trend skew comes from. Dao, Nguyen, Deremble, Lemperiere, Bouchaud and Potters (Journal of Investment
  Strategies; arXiv 2016) show trend P&L is a swap between long-horizon and short-horizon realised variance, so a trend
  strategy behaves like a long straddle on the time scale of its filter. The convexity appears when returns are
  aggregated over that time scale and is weak at short horizons. Man AHL (2023, "a different point of skew") makes the
  same point with SG Trend data: weekly returns show little skew, three-month returns show it, because trends take
  time to reward the follower. AQR (Hurst, Ooi and Pedersen, 2010 and 2013) show the quarterly "smile" against equities
  and that time series momentum explains most CTA returns.
* Our numbers agree: CE-003 monthly skew about +0.05, quarterly +0.62 to +0.64; DUNN +0.31 monthly, +0.90 quarterly;
  Mulvaney +0.58, +0.99 (OURS). CE-003 has the shape of a trend follower but a lower monthly skew than the long-term
  managers (it holds monthly decisions on about 20 markets, so a single month's gap moves the whole book).
* What skew does to leverage. In E[log(1 + f R)] the skew term grows with f^3, so positive skew lets a growth-maximiser
  run more leverage at the same Sharpe, and negative skew forces less (Carver 2022). The effect is small unless skew is
  large: the empirical Kelly table above moves only for EMC. Skew at the quarterly horizon does not protect against a
  fast, one-month loss: Mulvaney lost 40.7% in April 2025 at about 38% vol; DUNN's worst month is -30.7% (Sep 1985).
* Fat tails and gaps. Excess kurtosis subtracts growth at f^4 and raises the chance of ruin above the Gaussian formula.
  CE-003's excess kurtosis is modest (0.6 to 0.7 monthly) but its worst 21-session loss is about one vol unit (-10.9% at
  11% vol) and its worst 63 sessions about -14% (results.md). At 30% vol the same path would be roughly -30% in a
  month and -38% in a quarter before margin effects.
* Volatility targeting. Harvey, Hoyle, Korgaonkar, Rattray, Sargaison and Van Hemert (Journal of Portfolio Management,
  2018) find that scaling to a constant volatility raises Sharpe ratios for risk assets (equities, credit) through the
  leverage effect, has a negligible effect for bonds, currencies and commodities, and reduces extreme returns in both
  tails across all 60 assets studied. For a trend book this means vol targeting mainly stabilises risk (and so the
  realised point on the growth parabola) rather than adding return, and it trims the right tail as well as the left.

## 4. What this implies for the 5 to 30% frontier (section 2 of the mandate)
* Prediction to test. If CE-003's edge scales linearly, the frontier's geometric CAGR should follow S sigma - sigma^2/2
  with S near 0.6: about +2.9, +5.5, +7.9, +10.0, +11.9, +13.5% before fees at 5 to 30%. Systematic shortfalls against
  that curve at high targets will come from things the formula ignores: margin and notional caps binding, costs that
  rise faster than linearly, contract rounding (which shrinks at higher targets because USD 1M buys more contracts),
  and fat-tailed gaps. Each should be attributed separately rather than read as a property of the signal.
* Historical illustration (OURS, section F; hindsight constant scaling of monthly returns, not the daily simulation the
  mandate requires): CE-M1-R1 at 10% vol compounds +6.0% with a -21.8% max drawdown; at 20%, +11.2% and -40.7%; at 30%,
  +15.5% and -56.5% with a worst 12 months of -51.6%.
* Block bootstrap of CE-M1-R1 monthly returns (12-month blocks, 10-year paths, 20,000 paths): with the historical mean,
  P(drawdown of 50% or more within 10 years) is 0.0% at 10%, 0.6% at 15%, 4.8% at 20%, 14.4% at 25% and 28.2% at 30%,
  while the median 10-year CAGR rises from +6.1% to +15.8%. With the mean halved (Sharpe about 0.32, the fee-adjusted
  or post-2020 level), the median CAGR rises only from +2.8% (10%) to +5.4% (30%), the 10th percentile falls from -1.0%
  to -5.8% a year, P(50% drawdown) climbs from 0.3% to 54.8%, and P(10-year loss) from 17% to 27%. Above roughly 20%
  the extra growth under the haircut Sharpe is small and the ruin-type risks dominate.
* The long-running programmes are the live version of this table: they sit at 30 to 40% vol, compounded 12 to 20% a
  year nominal, and every one of them took a 45 to 61% drawdown and multi-year underwater spells; several lost most of
  their assets after such episodes (JWH, Winton, BlueTrend outflows; cta-programmes.md). Survival in their case
  depended on owner capital and patient clients, which is a constraint the frontier test cannot see.
* Margin. CE-M1-R1 averages 6.7% margin to equity (p95 9.7%, max 15.7%) at about 11% vol. Scaling linearly, 30% vol
  implies about 18% mean, 26% p95 and 43% max, against listed margin use of 10 to 24% at the long-running programmes
  (Eckhardt 10%, EMC 13%, Mulvaney 18%, Chesapeake 20%, DUNN 24%; Campbell keeps below 30%). The max is the binding
  question for survival under stress, not the mean.
* Decision discipline the theory suggests (for the mandate's own selection step, not a choice made here): judge each
  target by growth and impairment probability under a haircut Sharpe (for example the lower part of its confidence band
  or the fee-adjusted level), and treat targets above about half Kelly of the haircut Sharpe as compensated only if the
  daily simulation shows the extra growth survives costs, margin and the worst observed sequences. The highest
  historical CAGR will always be at the top of the range for a positive-Sharpe stream; it is not evidence that the
  extra risk is compensated.

## Sources
* Kelly, J. L. (1956). A new interpretation of information rate. Bell System Technical Journal 35(4), 917-926 (not
  re-read; standard reference).
* Thorp, E. O. (2006). The Kelly criterion in blackjack, sports betting and the stock market. Handbook of Asset and
  Liability Management, vol. 1 (not re-read; standard reference).
* MacLean, L. C., Thorp, E. O., Ziemba, W. T. (2010). Long-term capital growth: the good and bad properties of the Kelly
  and fractional Kelly capital growth criteria. Quantitative Finance 10(7), 681-687.
  https://escholarship.org/uc/item/5mr5k8qj ; https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf
* Carver, R. (2015). Systematic Trading. Harriman House; summaries read: https://www.cxoadvisory.com/big-ideas/a-few-notes-on-systematic-trading ,
  https://threadreaderapp.com/thread/1234306875379683328.html , https://the7circles.uk/?p=24214 ; blog https://qoppac.blogspot.com/2022
* Harvey, C. R., Hoyle, E., Korgaonkar, R., Rattray, S., Sargaison, M., Van Hemert, O. (2018). The impact of volatility
  targeting. Journal of Portfolio Management 45(1), 14-33. https://people.duke.edu/~charvey/Research/Published_Papers/P135_The_impact_of.pdf
* Dao, T.-L., Nguyen, T.-T., Deremble, C., Lemperiere, Y., Bouchaud, J.-P., Potters, M. (2016). Tail protection for long
  investors: trend convexity at work. arXiv 1607.02410; Journal of Investment Strategies.
  https://www.risk.net/journal-of-investment-strategies/5376716/tail-protection-for-long-investors-trend-convexity-at-work
* Man AHL (2023). Trend-following: a different point of skew. https://www.man.com/insights/trend-following-different-point-skew
* Hurst, B., Ooi, Y. H., Pedersen, L. H. (2010). Understanding Managed Futures, AQR white paper.
  https://www.aqr.com/-/media/AQR/Documents/Insights/White-Papers/Understanding-Managed-Futures.pdf ; (2013) Demystifying
  Managed Futures, Journal of Investment Management. https://www.aqr.com/Insights/Research/Journal-Article/Demystifying-Managed-Futures
* Lo, A. W. (2002). The statistics of Sharpe ratios. Financial Analysts Journal 58(4) (not re-read).
* OURS: research/history/cta-programmes/analyse.py and output.txt; experiments/CE-003-structural-cta/results.md;
  research/history/AQR-TSMOM/results.md.
