# Longer historical evidence: source map (started 2026-11-30, mandate s8; extended 2026-11-30, mandate 2026-11-30e s7)

Purpose: understand trend behaviour across several decades, not only 2008 and the post-GFC period. Every source is
classified by what it is (tradable futures history, proxy, reconstruction, or published strategy returns) and by its
exposure to our research (whether its observations already influenced us). Nothing listed here was purchased, signed up
for or downloaded in this pass; no licensed raw data is in the repository.

## 1. Sources already in use
| Source | What it is | Span | Exposure to our research | Status |
|---|---|---|---|---|
| QuantConnect futures (20 markets) | tradable contract history | 2007-01 to now (ES, NQ from 1998; RTY from 2017) | fully inspected | in use |
| AQR "Time Series Momentum: Factors, Monthly" | published long/short 12-month TSMOM factor returns by asset class, monthly, updated to 2026 | 1985 onward | first used 2026-11-30 (research/history/AQR-TSMOM); third-party strategy returns, context only | downloaded 2026-11-30 (page dated 2026-05-29) |
| SG CTA / SG Trend indices, BarclayHedge CTA index | realised manager returns, net of fees | 2000 / 1980s onward | SG Trend used for 2023-26 context only | external benchmark only |

Note on QC coverage: QC's own documentation lists the AlgoSeek US Futures dataset and the US Futures Security Master as
starting May 2009 (162 liquid futures; continuous contracts with BACKWARDS_RATIO, BACKWARDS_PANAMA_CANAL,
FORWARD_PANAMA_CANAL or RAW normalisation and OPEN_INTEREST, LAST_TRADING_DAY or FIRST_DAY_MONTH mapping)
([QC US Futures](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-futures.md),
[Security Master](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/us-futures-security-master.md),
read 2026-11-30). Our own history requests returned data from 2007-01 (and earlier for ES and NQ), so the dataset
reaches further back than the documentation says. The 2007-2009 block stays reserved as before.

## 2. Pre-2007 candidates for the 20-market universe (surveyed 2026-11-30)
Abbreviations: CT = individual contracts; CC = continuous series. "In QC" means usable inside a QuantConnect backtest
or notebook without the Object Store, i.e. as QC's own data. External data could technically enter QC as custom data
fetched from a remote URL, but that is not QC's own data, so it falls under Bowen's rule and needs his decision.

| # | Source | Type | Coverage start for our markets | Freq | CT / CC, adjustment | Access | Licence / redistribution | In QC without Object Store |
|---|---|---|---|---|---|---|---|---|
| 1 | Norgate Data (Premium Data) futures | exchange futures, vendor-cleaned | ES 1997-09-09, NQ 1999-07-12, RTY 2001-10-23 (spliced CME ER to 2008, ICE TF 2008-17, CME RTY), NKD 1990-09-25, ZT 1990-06-22, ZF 1988-05-20, ZN 1982-05-03, ZB 1978-03-06, 6E 1999-01-04, 6J 1979-05-01, 6B 1979-03-20, 6A 1987-01-13, GC 1979-10-30, SI 1978-02-27, HG 1978-03-13, CL 1983-03-30, NG 1990-04-03, ZW 1978-01-05, ZC 1978-01-04, ZS 1977-11-21 | daily | CT plus CC (unadjusted and arithmetic back-adjusted; volume and OI per contract) | paid subscription, desktop updater, login | access ends when the subscription ends; personal licence; no redistribution | no |
| 2 | CSI Data, Unfair Advantage | exchange futures, vendor-cleaned | vendor states about 99% of markets start on the first trading day, some series to the 1940s; full-size S&P (1982) and Deutsche mark not checked market by market | daily | CT plus CC (back-adjusted by difference, proportional, nearest, perpetual) | paid (trial and monthly plans), login | 2015 licence: no third-party re-vending or redistribution covered | no |
| 3 | Portara (CQG) daily futures | exchange futures | page lists ES (EP) 1997-09-09, full ND 1996-04-10, NQ 1999-06-21, ZF 1988-06-07, 6J 1976-08-02, 6B 1975-02-13, 6A 1987-01-13, GC 1974-12-31, HG 1972-08-22, CL 1983-03-30, NG 1990-04-04, ZC 1968-02-15; rest of table not read (page truncated) | daily | CT plus CC (back, forward, ratio adjusted) | paid, one-off or subscription | licence page not read | no |
| 4 | CME DataMine | exchange official end-of-day and time and sales | EOD from 1982-01-01 or contract inception; some product classes listed from 1972 and 1975 | daily (EOD), tick | CT; separate licensed Continuous Price Series for 36 products | paid per dataset, CME login | exchange licence; named users; no redistribution | no |
| 5 | Pinnacle Data CLC database | most-active nearby futures | 1969 onward, about 70 commodities (vendor page) | daily | CC built by vendor software (forward, back, ratio adjusted) | paid | not read; page is a third-party hosted site, reliability of the listing unclear | no |
| 6 | Stooq | free continuous futures quotes (e.g. CL.F, GC.F) | varies; not documented | daily | CC; roll and adjustment method undocumented | free web download with low daily hit limits | terms not located | no |
| 7 | Nasdaq Data Link (old Quandl CHRIS and CME) | community continuous futures and CME EOD | n/a | daily | CC | API key | the free CME futures database was deprecated; Nasdaq support said it would not be updated after 2022-06-30 and might not be accessible; CHRIS had known integrity problems | QC has a Nasdaq Data Link connector, but it needs an external API key and there is no free futures database left |
| 8 | FRED (direct) | spot and cash proxies: Treasury constant-maturity yields, noon FX rates, WTI and Henry Hub spot, NIKKEI225 (from 1949-05-16), NASDAQ100 (from 1986-01-02) | other start dates not verified in this session (FRED series pages were blocked) | daily | spot or index levels, not futures; no roll | free | per-series copyright; S&P series on FRED limited to recent years and not reproducible without S&P permission; Nikkei allows research downloads | partly: QC's FRED dataset (560 series, docs say 1990 in one place and 1999 in another) is native; whether arbitrary FRED IDs work in QC is not documented |
| 9 | QC US Treasury Yield Curve | Treasury par yield curve | 1990-01 | daily | yields; bond futures returns must be reconstructed (duration, carry) | free in QC | public data | yes |
| 10 | QC CFD (OANDA) | dealer CFD quotes | dataset start "mixed, earliest May 2002"; contracts include SPX500USD, NAS100USD, US2000USD, JP225USD, USB02YUSD, USB05YUSD, USB10YUSD, USB30YUSD, XAUUSD, XAGUSD, XCUUSD, WTICOUSD, NATGASUSD, WHEATUSD, CORNUSD, SOYBNUSD; per-contract starts not documented | tick to daily, quote bars | CFD quotes; financing not in the price | QC | QC dataset | yes |
| 11 | QC Forex (OANDA) | spot FX | 2007-01 | tick to daily | spot | QC | QC dataset | yes, but adds nothing before 2007 |
| 12 | QC US Equities (AlgoSeek) | ETFs as proxies (e.g. SPY, QQQ, IWM, TLT, IEF, SHY, GLD) | dataset from 1998-01; each ETF only from its own listing (bond ETFs 2002, GLD 2004 from general knowledge, to verify in QC) | tick to daily | adjusted equity prices | QC | QC dataset | yes |
| 13 | AQR data library: TSMOM original paper data, Value and Momentum Everywhere factors (from 1972), Century of Factor Premia (value, momentum, carry, defensive across six asset classes), Commodities for the Long Run index data (from 1877, with spot and carry split and backwardation states) | published strategy and index returns | per file | monthly | not prices | free download; credit AQR; terms of use are in a tab of each spreadsheet (not read in this pass) | AQR terms; raw files not committed | no; offline context only |
| 14 | Ken French data library | US equity market and factor returns | 1926 | daily, monthly | returns | free | academic library terms | no; offline context only |
| 15 | Hurst, Ooi and Pedersen (2017), Moskowitz, Ooi and Pedersen (2012), Baltas and similar papers | academic reconstructions spliced from futures, forwards, cash indices and spot (HOP 2017: 67 markets back to 1880) | per paper | monthly | not distributed as prices | n/a | underlying vendor data licensed; only factor returns published (row 13) | no |

## 3. What a pre-2007 panel would look like
Futures exist for 16 of the 20 markets by the end of 1990 (ZN, ZB, ZF, ZT, 6J, 6B, 6A, GC, SI, HG, CL, NG, ZW, ZC, ZS,
NKD). ES (E-mini 1997) and 6E (1999) need a splice with the full-size S&P 500 contract (1982) and Deutsche mark futures;
NQ (1996 full-size, 1999 E-mini) and RTY (E-mini 2001) have no futures history before the mid-1990s. Back to 1985 the
panel is about 13 markets including the two splices. Any splice is a proxy decision made before looking at returns and
must be labelled.

## 4. Recommendation
Usable now, with no purchase and inside Bowen's rules:
* QC-native proxies, labelled as proxies and used only for mechanism questions, never validation: the US Treasury
  Yield Curve (1990 onward) for rate-trend supply and policy-regime questions (economic-drivers.md tests 2 and 3), and
  a one-call probe of OANDA CFD start dates for the 16 matching contracts (cheap, native, settles whether CFDs add any
  pre-2007 history). ETFs remain a last resort and only where stated openly, per Bowen's preference against
  convenience substitutes.
* AQR published factor and index files (row 13) as offline context, like the TSMOM file. They need a download route;
  the workspace shell has no internet, and the 2026-11-30 TSMOM download went through Chrome with Bowen's permission.

Needs Bowen's decision:
* A paid licence for contract-level futures history. Norgate covers all 20 markets with individual contracts from
  1977 to 2001 depending on the market and is the simplest fit; CSI has the deepest history (useful for the full-size
  S&P and Deutsche mark splices); CME DataMine is the official source and the most expensive route. Prices were not
  checked against a purchase decision. Any of these would be used outside QC (local research), which departs from the
  rule that tests use QC's own data, so the licence and the rule exception are two separate decisions.
* Whether any external series may enter QC as custom data from a URL (not Object Store, but not QC's own data).

Not recommended: Stooq (undocumented construction, no terms found) and old Quandl CHRIS (deprecated, integrity
problems).

Rules (unchanged): published strategy returns can test whether a mechanism's behaviour appears across decades; they
cannot validate executable rules. Reconstructed or spliced histories are proxies and are labelled before use. A
different vendor's copy of 2007-2026 futures data is not untouched: those observations already shaped our research.

## 5. Source links (read 2026-11-30)
* Norgate history table: https://premiumdata.net/products/datatools/historical.php ; RTY splice note:
  https://premiumdata.net/support/futuresdatabasenotes.php ; package: https://norgatedata.com/futurespackage.php ;
  subscription terms summary: https://norgatedata.com/subscribe/subscribe.php
* CSI: https://csidata.com/?page_id=14 ; licence (09/2015): https://www.csidata.com/ua/licensing/UAonlineAgreement.pdf ;
  1996 coverage note: https://www.csidata.com/techjournal/csinews/199601/199601.pdf
* Portara: https://portaracqg.com/?p=9147
* CME DataMine history depth: https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457319709 ;
  continuous series: https://www.cmegroup.com/market-data/cme-group-continuous-price-series.html
* Pinnacle CLC listing: https://pinnacledatacorp.yolasite.com
* Quandl CME deprecation (archived Q&A, July 2022):
  https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/72981020/did-quandl-end-cme-data-on-june-30th-2022
* FRED terms: https://fred.stlouisfed.org/legal/terms/ ; NIKKEI225 and NASDAQ100 start dates from ALFRED listings:
  https://alfred.stlouisfed.org/category?cid=33194 , https://alfred.stlouisfed.org/search?st=nasdaq
* QC datasets: CFD https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/cfd-data.md ; Forex
  https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/forex-data.md ; FRED
  https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/fred/us-federal-reserve-(fred).md ; Treasury curve
  https://quantconnect.com/docs/v2/writing-algorithms/datasets/treasury-department/us-treasury-yield-curve ; equities
  https://quantconnect.com/docs/v2/writing-algorithms/datasets/algoseek/us-equities
* AQR data library: https://www.aqr.com/insights/datasets/about-the-aqr-data-library ; Century of Factor Premia
  https://www.aqr.com/insights/datasets/century-of-factor-premia-monthly ; Commodities for the Long Run
  https://www.aqr.com/insights/datasets/commodities-for-the-long-run-index-level-data-monthly ; VME factors
  https://www.aqr.com/insights/datasets/value-and-momentum-everywhere-factors-monthly
* Hurst, Ooi and Pedersen (2017) data description: https://fairmodel.econ.yale.edu/ec439/hurst.pdf
Blocked during this pass (permission not answered): FRED series pages (DGS2, DEXJPUS, DCOILWTICO) and the HTML version
of the QC AlgoSeek futures page; the .md version and search snippets were used instead.
