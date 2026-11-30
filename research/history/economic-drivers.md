# Why strong trends became scarcer and diversification weaker after about 2010: evidence survey (2026-11-30)

Mandate 2026-11-30e s7. Web research plus our own earlier results; no new market data was downloaded and no rule is
derived here. Each driver separates EVIDENCE (measured, cited, dated) from CONJECTURE, grades the evidence, and names a
test on QC data that would discriminate it without a parameter search. Quotes are kept short; the rest is paraphrase.

Evidence grades: A = peer-reviewed, measured, multi-decade or multi-market; B = central bank, BIS or academic working
paper, measured; C = practitioner research by firms with an interest in the answer (measured but not independent);
D = market commentary or news; OURS = our QC data (2010-2026, inspected, exploratory).

## 0. What we are explaining (from research/history)
* AQR 12-month TSMOM factor Sharpe by decade: 1.64 (1985-89), 1.61 (1990s), 1.13 (2000s), 0.46 (2010s), 0.32 (2020-26);
  78-month underwater spell to 2022 (AQR-TSMOM/results.md).
* Our 20 markets: strong 12-month moves kept paying with an unchanged slope of next-month return on the 12-month move
  (+0.053, +0.053, +0.050 in 2010-15, 2016-22, 2023-26); weak-trend months turned negative from 2016; large moves became
  scarcer in 2023-26 (share of market-months with |R12| >= 1 vol unit 42%, 41%, 27%), most in rates, FX and energy; the
  fixed-rule supply of big moves fell from about 7 to about 3 a year; average pairwise daily correlation rose from 0.09
  to 0.12 to 0.17 (trend-weakening/note.md).
* Up/down asymmetry of slow trends is mostly prior structural drift (H-DRIFT-001, SB-008); 2023-26 losses came on both
  sides of established moves (H-BEARREV-001 RETHINK).

## 1. Fewer large moves, not a loss of trend efficacy
EVIDENCE
* AQR (Babu, Hoffman, Levine, Ooi, Schroeder, Stamelos; white paper April 2019, Journal of Portfolio Management March
  2020) decomposed trend returns from the late 1800s to 2018 across 67 markets into move size, efficacy of capturing
  moves, and diversification across trends. They found the 2010s shortfall was explained mainly by a lack of large
  risk-adjusted moves; the fitted relation between move size and trend return in the recent decade was close to the
  full-sample one, so efficacy had not degraded. Grade C (AQR runs trend funds; peer-reviewed journal).
  https://www.aqr.com/Insights/Research/Journal-Article/You-Cant-Always-Trend-When-You-Want ;
  summary https://alphaarchitect.com/trend-following-reality-you-need-trends-to-trend-follow/
* OURS agrees on our own 20 markets: the slope of next-month return on the 12-month move is the same in all three
  periods, and conditional payoffs to strong moves did not fall; what changed is how often strong moves occur and how
  weak-trend months behave.
* Cambridge Associates (Aug 2025) and Man AHL (mid 2025) describe 2024-25 as abrupt reversals and range-bound markets
  rather than a broken strategy: SG Trend fell 20.4% from May 2024 to May 2025, its second largest drawdown since 2000,
  and the rolling 12-month return reached -18.6% to April 2025, worse than the previous record of -16.0% (January 2019).
  Grade C (allocator and manager).
  https://publishedresearch.cambridgeassociates.com/?p=19140 ; https://www.man.com/insights/is-this-time-different
CONJECTURE
* That the scarcity is cyclical and will reverse. Neither AQR nor Man can show this; they argue it from the long record.
STRENGTH: strong for "supply, not capture" over 2010-2018 (two independent datasets agree); the 2023-26 extension rests
on our data and practitioner description only.
DISCRIMINATING TEST (QC): already half done. Complete it by reporting, per fixed period, (a) the slope and intercept of
next-month vol-scaled return on R12 and (b) the distribution of |R12|, then attribute the change in TSMOM P&L between
periods to supply (change in the |R12| distribution at the old slope) versus capture (change in slope and intercept at
the old distribution). No parameters; the split is an accounting identity.

## 2. Monetary regimes: zero bound, forward guidance and policy anchoring
EVIDENCE
* Swanson and Williams (American Economic Review, October 2014) measured the sensitivity of Treasury yields to
  macroeconomic news. Yields of one year and longer stayed about as responsive as normal through 2008-10; only from
  late 2011 did their sensitivity fall toward zero, which the authors tie to expectations that the policy rate would
  stay at zero for longer (the Fed's date-based guidance began in August 2011). Grade A.
  https://www.nber.org/papers/w20486
* Bundick, Herriford and Smith (Kansas City Fed working paper RWP 17-07, 2017, updated 2021) built an implied-volatility
  term structure for future short rates from Eurodollar options and found that forward guidance which lowers
  uncertainty about the policy path lowers term premia. Grade B.
  https://www.kansascityfed.org/research/research-working-papers/forward-guidance-monetary-policy-uncertainty-term-premium-2017/
* BIS Quarterly Review (September 2017 briefing): bond yield volatility fell sharply and the MOVE index reached its
  historical trough; the BIS said it did not fully understand why but pointed at the unusually gradual pace of policy
  normalisation. Grade B. https://bis.org/publ/qtrpdf/r_qt1709_ontherecord.htm ; also September 2014 (volatility at
  exceptional lows across asset classes, linked to accommodative policy): https://www.bis.org/publ/qtrpdf/r_qt1409a.htm
* The 2022 tightening is the counterexample that paid: SG Trend +27.4% in 2022 (Cambridge Associates, 2025); AQR
  12-month factor +24.7% (our AQR-TSMOM episode table). Grade C and OURS.
* 2025-26: the MOVE index fell about 40% during 2025 to about 59, the lowest since October 2021 (Bloomberg, 29 Dec
  2025); BNY noted long-dated swaption implied volatility at post-Covid lows in late August 2026. Grade D.
  https://www.bloomberg.com/news/articles/2025-12-29/treasuries-volatility-heads-for-biggest-annual-slump-since-2009 ;
  https://www.bny.com/corporate/global/en/solutions/platforms/execution-services/iflow/equities/can-treasury-buybacks-contain-rising-rate-vol.html
CONJECTURE
* That forward guidance and "on hold" policy in 2023-26 compressed rate and FX trends the way the zero bound did in
  2011-15. The Swanson and Williams mechanism is measured for 2011-12 only; for 2023-26 we have only the effect (our
  |R12| in rates fell from 1.21 to 0.60) and news-grade volatility data.
* That FX trend scarcity follows from convergent policy across the big central banks (rate differentials that move
  slowly). Plausible, not measured in anything read here.
STRENGTH: strong that policy anchoring compressed medium-term rate sensitivity in 2011-14; moderate as a general
explanation of rate-trend scarcity; weak for 2023-26.
DISCRIMINATING TEST (QC, US Treasury Yield Curve, daily from 1990, labelled proxy): with regime dates fixed in advance
from the Fed's own chronology (zero bound with date or threshold guidance 2011-08 to 2015-12; post-2023 hold periods
taken from FOMC statements), compute the share of months with |12-month change| >= 1 vol unit for the 2-year and 10-year
yields across 1990-2026. If anchoring is the cause, the 2-year should lose trend supply more than the 10-year inside
the anchored regimes, and the same pattern should show in ZT versus ZB futures |R12| after 2010. If the 2-year and
10-year lose supply equally, or the loss is unrelated to the regime dates, the anchoring story is weakened.

## 3. Breadth: a common global factor, risk-on/risk-off and the stock-bond sign
EVIDENCE
* Miranda-Agrippino and Rey (Review of Economic Studies, 2020): a single global factor explains an important share of
  the variation of risky asset prices worldwide, and it falls after US monetary tightening. Grade A.
  https://lbsresearch.london.edu/id/eprint/1400
* Chari, Dilts Stedman and Lundblad (NBER WP 31907, November 2023; KC Fed RWP 24-12): a risk-on/risk-off index built
  from credit risk, equity volatility, funding conditions and currencies, with risk-off skew and fat tails. Measures
  the common factor; does not test trend breadth. Grade B. https://www.nber.org/papers/w31907
* Stock-bond correlation: AQR (Brixton, Brooks, Hecht, Ilmanen, Maloney, McQuinn; Journal of Portfolio Management,
  March 2023) model the sign from the relative volatility of growth and inflation and say it explains around 70% of the
  long-run variation in the US correlation; the correlation was positive in the 1970s to 1990s and negative from about
  2000 until the 2022 inflation shock (US monthly correlation about 0.35 in 1970-99 and about -0.31 in 2000-22, as
  summarised from Molenaar, Senechal, Swinkels and Wang, 2023). Grade A/C.
  https://www.aqr.com/-/media/AQR/Documents/Alternative-Thinking/A-Changing-Stock-Bond-Correlation_JPM.pdf ;
  https://ibkrcampus.com/?p=196421
* Commodities: Tang and Xiong (Financial Analysts Journal, 2012) found non-energy commodity futures became more
  correlated with oil after 2004, more so for index constituents, linked to index investment inflows. Bhardwaj, Gorton
  and Rouwenhorst (NBER WP 21243, 2015) found the rise in correlations among commodities and with other assets was
  temporary around the financial crisis and in line with business-cycle variation. Grade A, conflicting.
  https://www.princeton.edu/~wxiong/papers/commodity.pdf ; https://www.nber.org/papers/w21243
CONJECTURE
* That our rise in average pairwise correlation (0.09 to 0.17) comes from a stronger common risk factor rather than from
  one block (for example equity-bond turning positive after 2022, or the dollar driving FX and metals together). Our
  note shows the rise, not its source.
STRENGTH: strong that common factors exist and that the stock-bond sign is regime dependent; untested as the cause of
our breadth loss.
DISCRIMINATING TEST (QC): for each fixed period, split the average pairwise correlation of daily vol-scaled returns into
blocks (within class; equity-bond; equity-commodity; FX-metals; others) and report the variance share of the first
principal component. A common-factor story predicts a rise in PC1 share and in most cross-class blocks; a stock-bond
story predicts the rise sits mainly in the equity-bond block after 2022. Pure measurement.

## 4. Structural drift and carry: the end of the long bond rally
EVIDENCE
* AQR (Hurst, Ooi, Pedersen, Stamelos, "Trend Following and Rising Rates", May 2015): trend followers may have earned a
  significant part of their returns from long positions in bonds during decades of falling yields, but their
  simulations show trend did not need falling rates and kept its diversification in rising-rate regimes. Grade C.
  https://www.aqr.com/Insights/Research/White-Papers/Trend-Following-and-Rising-Rates ; CME copy
  https://www.cmegroup.com/education/files/trend-following-rising-rates.pdf
* Macrosynergy (practitioner): returns were boosted by a persistent downward drift in yields and positive bond carry, and
  diversification came from long duration hedging equity. Grade C. https://macrosynergy.com/?p=9199
* Huang, Li, Wang and Zhou (Journal of Financial Economics, 2020): asset-by-asset regressions show little evidence of
  time-series predictability; TSMOM profits are close to those of a strategy that only uses each asset's historical
  mean return, i.e. drift. Grade A (and a direct challenge to TSMOM as predictability).
  https://econpapers.repec.org/RePEc:eee:jfinec:v:135:y:2020:i:3:p:774-794
* OURS: H-DRIFT-001 (up/down asymmetry is mostly prior drift); SB-006 class asymmetries (equity and metals sell-offs
  reverse, rallies continue).
CONJECTURE
* That part of the 1985-2009 strength in the AQR record was drift capture in bonds (a 30-year rally with positive carry)
  and equities, which shrank once yields stopped falling. Plausible and consistent with Huang et al., but the AQR
  factor file has no long/short or drift split, so we cannot measure it with what we hold.
STRENGTH: moderate; the mechanism is well argued and partly measured, its share of the decline is not.
DISCRIMINATING TEST (QC): per market and fixed period, regress the monthly TSMOM return on the return of Huang et al.'s
historical-mean benchmark (long if the asset's expanding-window mean excess return is positive). If drift explains the
decline, the benchmark's return should fall in the same periods and classes as TSMOM (rates first), and TSMOM's
residual should be stable. Pre-2007 bond history for this test would need the Treasury yield curve proxy (sources.md).

## 5. Crowding and assets in trend following
EVIDENCE
* Industry size: BarclayHedge estimates put managed futures assets at about USD 38bn in 2000 and about USD 317bn in
  2014 (as cited by AlphaMaven from BarclayHedge), and above USD 340bn at end 2016 (AIMA). Grade D/C (estimates include
  non-trend managers; one analysis found a single non-CTA manager was more than half of the reported total in 2012).
  https://alpha-maven.com/news/managed-futures/managed-futures-procon-the-white-coat-investor ;
  https://www.aima.org/educate/aima-research/managed-futures-riding-the-wave.html ;
  https://www.rcmalternatives.com/?p=2446
* Baltas (Financial Analysts Journal, 2019), using a co-movement crowding measure: divergence premia such as momentum
  are more likely to underperform after crowded periods, while convergence premia such as value do better. Grade A,
  but about alternative risk premia broadly, not trend specifically.
  https://econpapers.repec.org/RePEc:taf:ufajxx:v:75:y:2019:i:3:p:89-104
* Man AHL (2025): no sign that trend is too large a share of futures markets; flows correlate about -0.1 with
  performance. Grade C.
* McLean and Pontiff (Journal of Finance, 2016): equity anomaly returns are 26% lower out of sample and 58% lower after
  publication. Ilmanen, Israel, Lee, Moskowitz and Thapar (JOIM, 2021): across value, momentum, carry and defensive in
  six asset classes over a century, premia are about 30% lower out of sample, more likely from overfitting than from
  arbitrage. Grade A. https://tevgeniou.github.io/EquityRiskFactors/bibliography/AcademicReviewFactor.pdf ;
  https://www.aqr.com/Insights/Research/Journal-Article/How-Do-Factor-Premia-Vary-Over-Time-A-Century-of-Evidence
CONJECTURE
* That crowding explains our specific finding: weak-trend months turning negative while strong trends still pay. The
  evidence above is mixed and none of it isolates weak-signal markets.
* Part of the 1.6 Sharpe of 1985-99 is discovery-period and selection bias; Ilmanen et al.'s 30% haircut is a better
  prior for long-run expectations than the early decades.
STRENGTH: weak for crowding as a cause; moderate that early-sample Sharpe ratios overstate the long-run edge.
DISCRIMINATING TEST (QC): an event study around common slow-signal changes. Mark the dates when a market's 12-month
TSMOM sign flips (identical for most trend followers using similar lookbacks) and compare vol-scaled returns over the
next 1 to 5 sessions with all other days, by period. Crowded rebalancing predicts a move in the new direction on the
flip days followed by reversal, growing after 2010. No parameters beyond the existing 12-month lookback.

## 6. Market microstructure and short-horizon mean reversion
EVIDENCE
* Baltussen, Da, Lammers and Martens (Journal of Financial Economics, 2021): intraday momentum in more than 60 futures
  from 1974 to 2020 (the last half hour continues the rest of the day), reverting over the next days, linked to gamma
  hedging by option market makers and leveraged ETFs; when hedgers are short gamma they trade with the move. Grade A.
  https://www3.nd.edu/~zda/intramom.pdf
* The same mechanism implies the opposite when hedgers are long gamma (they trade against moves). We found no paper
  that measures this at the monthly horizon or links it to CTA returns.
CONJECTURE
* That more liquidity provision and long-gamma hedging dampen the start of trends (weak trends) without stopping large
  macro repricings. This would fit our weak-trend losses, but there is no direct evidence.
STRENGTH: weak (mechanism documented intraday only).
DISCRIMINATING TEST (QC): variance ratios of daily vol-scaled returns at fixed horizons (5, 20, 60, 250 sessions) by
market and period. Rising mean reversion predicts ratios below 1 at 5 to 60 sessions that fall further after 2016,
especially in markets where weak-trend months lost most; unchanged ratios would argue against it. QC minute data from
2009 also allows the Baltussen last-half-hour measure by year.

## 7. Commodity supercycle and its end
EVIDENCE
* World Bank (Commodity Markets Outlook, January 2015): energy, metals and agricultural raw material indices each fell
  more than 35% from early 2011 to end 2014; oil's 2014 fall was the third largest since World War II. UNCTAD (2015)
  describes 2003-2011 as the longest and broadest boom since the 1970s. Grade B.
  https://www.worldbank.org/en/news/press-release/2015/01/22/commodity-prices-expected-continue-declining-2015-wb-report ;
  https://unctad.org/system/files/non-official-document/SUC%20GCF2015%20Janvier%20Nkurunziza.pdf
* Levine, Ooi, Richardson and Sasseville (Financial Analysts Journal, 2018; data from 1877) find commodity returns in
  different inflation and growth states vary mostly with spot moves, beyond backwardation or contango. Grade A/C.
  https://www.aqr.com/insights/datasets/commodities-for-the-long-run-index-level-data-monthly
CONJECTURE
* That supercycles create the long one-directional commodity trends trend followers live on, and that the post-2014
  period (outside 2021-22) is range-bound for structural supply reasons. Descriptive only.
STRENGTH: weak as an explanation of trend returns; the price facts are solid.
DISCRIMINATING TEST: not possible on QC (2007 onward has one boom-bust). With the AQR long-run commodity file (offline
context), check whether commodity trend profitability clusters in documented boom and bust phases; this would need the
monthly index data only.

## 8. Policy shocks and V-shaped reversals in 2023-26
EVIDENCE
* Cambridge Associates and Man (2025) both cite the April 2025 tariff announcement and the subsequent pause as an
  example of sharp sell-offs followed by quick rebounds that hurt trend positions. Grade C.
* SG Trend: +1.12% year to date at end November 2024; +2.39% for 2025 (Top Traders Unplugged monthly reports).
  Grade D. https://www.toptradersunplugged.com/?p=20381
* OURS: SB-008 bear-aligned states reversed hard in 2023-26 (-0.375 vol units beyond drift, t -3.9); per-trade tagging
  later showed losses on both sides of established moves (H-BEARREV-001 RETHINK).
CONJECTURE
* That faster policy reaction functions (fiscal, trade and central bank) truncate trends by reversing the shock that
  started them. Fits the 2025 episode; no systematic evidence.
STRENGTH: weak beyond the anecdotes.
DISCRIMINATING TEST (QC): from the existing fixed-rule population of large moves (>= 2 vol units over 120 sessions,
research/node2/results-A2D-ledger.md), report by period the share that fully retrace within the next 60 sessions. A
reversal regime predicts a clear rise in 2023-26 relative to 2010-22. No new thresholds.

## 9. Summary
Strongest, evidence-backed:
1. The post-2010 weakness is mainly fewer large moves, not a worse response to the moves that happen (AQR 2019/2020,
   OURS slope stability).
2. Monetary anchoring compressed medium-term rate trends in the zero-bound and forward-guidance era (Swanson and
   Williams 2014; Bundick et al.; BIS 2017); the 2022 repricing, when anchoring broke, paid strongly.
3. Common global factors and a regime-dependent stock-bond correlation exist and move breadth (Miranda-Agrippino and
   Rey 2020; AQR 2023); their share in our correlation rise is unmeasured.
4. Early decades overstate the long-run edge (drift in bonds and equities; out-of-sample haircut of about 30% in
   Ilmanen et al. 2021; Huang et al. 2020).
Conjectures (plausible, not shown): policy anchoring as the cause of 2023-26 rate and FX scarcity; crowding as the
cause of weak-trend losses; microstructure mean reversion at monthly horizons; supercycle end as a driver of commodity
trend supply; faster policy reversals.
Not every observation needs a rule. Items 1, 2 and 4 argue for setting expectations (investor outcomes, drawdown
lengths) from the full record with a haircut, and for adding economically different return sources
(complementary-sources.md), rather than for faster or more conditional trend rules.
