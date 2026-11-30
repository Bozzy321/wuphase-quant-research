# Longer historical evidence: source map (started 2026-11-30, mandate s8)

Purpose: understand trend behaviour across several decades, not only 2008 and the post-GFC period. Every source is
classified by what it is (tradable futures history, proxy, reconstruction, or published strategy returns) and by its
exposure to our research (whether its observations already influenced us).

| Source | What it is | Span | Exposure to our research | Status |
|---|---|---|---|---|
| QuantConnect futures (20 markets) | tradable contract history | 2007-01 to now (ES, NQ from 1998; RTY from 2017) | fully inspected | in use |
| AQR "Time Series Momentum: Factors, Monthly" | published long/short 12-month TSMOM factor returns by asset class, monthly, updated to 2026 | 1985 onward | first used 2026-11-30 (research/history/AQR-TSMOM); third-party strategy returns, context only | downloaded 2026-11-30 (page dated 2026-05-29) |
| AQR "Time Series Momentum: Original Paper Data" | factor returns from Moskowitz, Ooi and Pedersen (2012) | 1985 to 2009 | not used | to obtain |
| AQR "A Century of Evidence on Trend-Following Investing" | reconstructed trend strategy from multiple historical sources (spot, cash and futures proxies) | 1880 onward | not used | literature context only; reconstruction, not tradable |
| SG CTA / SG Trend indices, BarclayHedge CTA index | realised manager returns, net of fees | 2000 / 1980s onward | SG Trend used for 2023-26 context only | external benchmark only |
| QC equity index ETFs, FX spot, Treasury yields | proxies with different instruments and costs | varies | partly inspected (ETF probe in an earlier build) | proxy only, never validation |
Rules: published strategy returns can test whether a mechanism's behaviour (for example, slow trend lagging at regime
breaks, or gaining in long repricings) appears across decades; they cannot validate our executable rules. Any
reconstructed price history would be classified as a proxy and labelled before use. A different vendor's copy of
2007-2026 futures data is NOT untouched: the observations already shaped our research.
First concrete use (planned): with AQR's monthly 12-month TSMOM factor from 1985, measure whether slow trend's
performance clusters by regime type (gradual repricing versus abrupt breaks such as 1987, 1998, 2008, 2020, 2022) using
event lists fixed from external chronologies before looking at returns.
