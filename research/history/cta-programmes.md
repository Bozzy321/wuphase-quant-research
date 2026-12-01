# Long-running trend programmes: risk budgets, breadth, horizons, skew, drawdowns and equal-risk comparison (2026-12-01)

Mandate 2026-12-01d part A, sections 1 and 4. Web research (WebSearch and WebFetch only) plus arithmetic on published
monthly returns. Nothing proprietary is reverse engineered: only what managers, regulators, databases, the press and
academics published is used. No WuPhase rule, parameter or candidate is changed by this note.

Evidence grades as in economic-drivers.md: A = peer reviewed; B = regulator or central bank or academic working paper;
C = manager or allocator material, or a third-party database of manager-reported numbers (measured, not independent);
D = press or commentary; OURS = computed here. "n/v" = not verified in this pass (searched, no reliable figure found).

## 0. Method and its limits (read first)
* Monthly net returns for five programmes were transcribed from public AutumnGold report pages (DUNN WMA, Mulvaney, EMC
  Classic, Eckhardt Evolution) and from the Man AHL Diversified plc factsheet (Dec 2025). Check: for every year of every
  programme the compounded months reproduce the published annual return within 0.3 points (0 mismatches in 159
  program-years). AutumnGold states it has not verified the managers' numbers (grade C). The tables are not committed,
  following the AQR precedent for third-party return files; sha256 of the transcriptions: DUNN 54bbf9b8, Mulvaney
  7020f14b, EMC 99a87c44, Eckhardt 9cfe0c52, AHL 230eb341 (first 8 hex digits). Analysis code:
  research/history/cta-programmes/analyse.py, full output cta-programmes/output.txt. Gaps: Mulvaney Aug 2001 to Feb 2002
  (between the managed account and the fund) and EMC Nov to Dec 1986 are reported as 0.00 and are dropped as non-trading.
* Published manager returns are total returns: futures P&L plus interest on collateral, net of fees. CE-003 is trading
  P&L only (no interest, results.md "Collateral yield"). Every comparison below therefore uses returns in excess of
  3-month T-bills (FRED TB3MS; 1984-2009 file committed here, 2010-2026 file from CE-003/data), so cash yield is not
  mistaken for skill. Sharpe ratios are excess of bills.
* Equal risk: each series' monthly excess returns are multiplied by one constant k = 10% / (its realised excess
  volatility over the window). This is a hindsight reporting device, as in CE-003's exposure-matched table. Limits: (1)
  it ignores that a manager could not have known its realised vol in advance; (2) scaling net returns is not the same
  as scaling the strategy, because incentive fees are charged on the unscaled profits (scaled net understates a
  low-risk version of a high-fee programme and overstates a levered one); (3) high-vol programmes carry larger
  geometric drag at their native risk, which disappears when scaled down, so scaling flatters them relative to how
  their investors actually compounded; (4) monthly data hides intramonth drawdowns; (5) survivorship: only programmes
  still reporting, or whose record we could find, can be scaled.
* Gross versus net: manager data is net of fees. For CE-003 we show trading-only net of modelled costs (no fees), gross
  of costs (from results.md), and a 2% management plus 20% incentive overlay simulated month by month with an annual
  high water mark (analyse.py apply_fees). For managers, a gross band is approximated in section 4.

## 1. Programme table (evidence)
Returns net of fees, total (interest included). Years marked OURS are compounded from the monthly tables.

| Programme | Status, AUM (date) | Published risk budget or target | Breadth | Horizon | 2008 | 2014 | 2020 | 2022 | Worst drawdown (monthly) | Skew of monthly (quarterly) excess returns |
|---|---|---|---|---|---|---|---|---|---|---|
| DUNN WMA (Nov 1984) | open, USD 929m program, firm over 1.4bn (AutumnGold, Jun 2026) | VaR fixed at 20% until Jan 2013, then dynamic risk budget (ARP); vol expected to fall from 34% to about 23% (RCM program page); WMA Institutional runs half the leverage, about 11.5% | 26 markets until Mar 2006, then 52 markets and from 3 to over 100 models (RCM) | long term (AutumnGold: 100% long term) | +51.5 | +35.7 | -2.1 | +60.2 | -60.3% Feb 2003 to Aug 2007, recovered Aug 2010; 89 months underwater (OURS; page states -60.26%) | +0.31 (+0.90) OURS |
| DUNN WMA Institutional (Oct 2011) | USD 795m (May 2026) | half of WMA, about 11.5% vol; 12% target until Jan 2013 | as WMA | as WMA | n/a | n/a | n/a | n/a | -16.08% Mar 2024 to Jun 2025; annualised +4.15% Oct 2011 to Oct 2025, vol about 11.3% (AutumnGold, FundPeak) | n/v |
| Mulvaney Global Markets (May 1999) | closed to new accounts, USD 480m (AutumnGold, May 2026) | none published; long-term trend, absolute return | over 45 markets (IASG text quoted by Price Action Lab) | long term | +108.9 | +67.4 | +18.5 | +89.5 | -60.9% May 2024 to Jul 2025, recovered Feb 2026 (OURS; page -60.87%); worst before 2024 about 45% (Institutional Investor, Apr 2024) | +0.58 (+0.99) OURS |
| EMC Classic (Jan 1985) | status n/v, USD 29m (May 2026) | Classic described as more leveraged than EMC's other program | over 80 markets traded, 100 tracked | systems of 15 to 90 days (RCM) | +46.3 | +24.6 | +24.3 | +22.3 | -45.1% May 1995 to May 1996, recovered Mar 2001 (OURS; page -45.13%) | +3.47 (+4.44) OURS, dominated by +108% in Apr 1987 |
| Eckhardt Evolution (record from Aug 1991) | still reporting Apr 2026, USD 90.5m, accepting accounts | n/v | n/v | multi-system trend | +13.2 | +15.9 | +9.1 | +12.5 | -27.1% Dec 1991 to May 1992 (OURS); 2025 -14.0% | +0.95 (+1.23) OURS |
| Chesapeake Diversified (LV) (Feb 1988) | status n/v, USD 51m (AutumnGold, 2024) | n/v (LV variant) | over 90 markets | long term | +15.4 | +13.8 | +5.8 | +19.4 | -31.58% stated, dates not given; losing years 2011 -6.3, 2012 -15.8, 2016 -3.9, 2018 -7.7, 2019 -4.0, 2023 -10.7 | n/v (monthly only from 2019) |
| Abraham Diversified (1988 to 2019) | closed; futures assets peaked above USD 600m; firm moved to a multi-asset fund (Canadian Record; Abraham FAQ; Institutional Investor 2021) | n/v | n/v | trend | about +30 (Bloomberg Markets 2009) | n/v | closed | closed | n/v | n/v |
| Clarke Capital Millennium and Worldwide | n/v | n/v | Millennium 40 to 50 products; Global programs about 20 | trend | n/v | n/v | n/v | n/v | Millennium lost 48% in 2009; Worldwide -11% in 2009, +36% in 2010 to Nov (Opalesque, Dec 2010) | n/v |
| Millburn Multi-Markets | n/v | n/v | n/v | n/v | n/v | n/v | n/v | n/v | n/v | n/v |
| Campbell (trading since 1972 via Campbell Fund Trust) | USD 497m in the Trust (10-K FY2023) | margin to equity typically 10 to 30%, kept below 30% | about 120 instruments incl. CDS and IRS (10-K list) | trend plus macro plus short term | n/v | n/v | n/v | n/v | n/v | n/v |
| Winton Diversified, later Winton Fund (Oct 1997) | firm assets fell about 80% from the 2016 to 2017 peak to about USD 7bn in 2020, about 10bn by Jan 2023 (Bloomberg, FT via FA Mag) | trend cut from about 50% of risk to 25 to 30% in 2018 (Bloomberg 2019) | n/v | medium to long | n/v | Futures fund +13.9 (WSJ via Yahoo, Jan 2015) | about -21, worst year (Bloomberg Jan 2023) | +17 (Bloomberg Jan 2023) | 5-yr worst peak to valley -11.73% to Feb 2008 (SEC capsule 2008) | n/v |
| Transtrend DTP Enhanced Risk USD (Jan 1995) | open, about USD 5bn (Risk.net 2022) | Enhanced Risk is about 1.5x the leverage of Standard Risk (ML Transtrend 10-K 2015) | over 650 markets in the universe (transtrend.com) | medium term, adaptive | n/v (levered Tulip Trend Fund +61.9) | n/v | n/v | n/v; 2021 nearly +22 (Risk.net) | n/v; ITD +9.88% p.a. to 26 Nov 2026 | n/v |
| Man AHL Diversified (Mar 1996) | plc USD 291m (Dec 2025); AHL program far larger | 13 to 16% target vol (Guernsey vehicle, RCM) | n/v | medium term | +33.2 (Hedgeweek) | about +32 to +34 by vehicle (II 2015; WSJ Jan 2015) | +11.3 | +12.5 | -29.98% (13 months, not recovered at Dec 2025); since inception +9.60% p.a. at 16.08% vol, Sharpe 0.43 (factsheet) | -0.05 (+0.12) OURS, 2016-2025 only |
| Aspect Diversified (Dec 1998) | strategy USD 3.6bn, firm 9.3bn (CFS fund update, about late 2024) | fund targets 17% vol (RCM); realised 13.6% annualised (CFS) | over 190 futures, FX forwards and swaps plus about 1,700 single stocks; 20% of risk in non-trend models (Aspect Feb 2026) | medium term | n/v | n/v | n/v | n/v | n/v; 10-year return 4.34% (annualisation not stated) | n/v |
| Graham K4D-15V (Jan 2001) | n/v | 12 to 18% annual vol range (K4D-10V 8 to 12%, K4D-20V 16 to 24%) (Morgan Stanley Charter Graham 10-K FY2019) | n/v | trend legacy from 1995 plus non-price models | n/v | n/v | n/v | n/v | n/v | n/v |
| Lynx Program (May 2000) | USD 7.4bn (HedgeNordic, Jul 2026) | n/v; targets positive skew and positive correlation to volatility (RCM) | n/v | keeps shorter-term models for protection although longer ones did better after 2009 (HedgeNordic Apr 2021) | n/v | n/v | n/v | first half +35.8 (HedgeNordic Oct 2022) | n/v; since inception +9.6% p.a. net at 14.6% vol (HedgeNordic Jul 2026) | n/v |
| Sunrise Capital Partners | listed active by Preqin; not verified | n/v | n/v | n/v | n/v | n/v | n/v | n/v | n/v; firm claimed about 30% net CAGR for its Aggressive Diversified strategy since 1995 (Hedgeweek, date of claim n/v, grade D) | n/v |
| John W. Henry & Co (1982 to 2012) | closed to clients 31 Dec 2012; assets above USD 2.5bn in 2006, below 100m in 2012 (WSJ via Boston Business Journal) | pure high-volatility trend (RCM) | n/v | long term | GlobalAnalytics about +90 (RCM) | closed | closed | closed | worst ever drawdown in GlobalAnalytics in 2012; its five programs lost 1 to 21% in 2012 | n/v |
| BlueTrend (Apr 2004), Systematica since 2015 | assets USD 16bn May 2013, 9.3bn May 2014 (CNBC) | n/v | n/v | trend | +43 (CNBC) | +12.7 (II) | n/v | n/v | 2013 -11.4% (II), 2016 -11% (II), listed version about -19% to Apr 2025 (Reuters via AlphaMaven) | n/v |

Benchmarks (net of fees, total return):

| Index | 2008 | 2014 | 2016 | 2020 | 2022 | 2025 | Long run |
|---|---|---|---|---|---|---|---|
| SG Trend | +20.9 (Cambridge Associates 2025) | +19.7 (The Full FX, Jan 2023) | -6.19 (II) | +6.24 (Hedgeweek, Jan 2021) | +27.35 (The Full FX) | +2.39 (TTU, Jan 2026) | CAGR 5.33% 2000 to 2025, max DD 20.61% (TTU); -20.4% May 2024 to May 2025, 16 drawdowns over 10% since 2000 (Cambridge Associates 2025) |
| SG CTA | n/v | +15.66 | -2.86 | n/v | +20.13 | n/v | Sharpe 0.56 since Jan 2000, monthly (CFM blog, 2023) |
| BTOP50 | +12.87 (BarclayHedge, Jan 2009) | n/v | n/v | n/v | +13.78 (BarclayHedge, Jan 2023) | +2.81 (TTU) | CAGR 4.08% 2000 to 2025, max DD 15.94% (TTU) |
| Barclay CTA | +13.90 first print, +14.11 revised (BarclayHedge Jan and Feb 2009) | n/v | n/v | n/v | +7.33 (BarclayHedge) | +3.16 provisional (The Full FX) | n/v |
| AQR TSMOM factor (gross) | 2007-11 to 2009-03 +26.8% | n/a | n/a | Covid window +9.0% | +24.7% | n/a | Sharpe 1.64, 1.61, 1.13, 0.46, 0.32 by decade from 1985 (AQR-TSMOM/results.md) |

Survivorship and the average CTA (grade A unless stated):
* Bhardwaj, Gorton and Rouwenhorst (Review of Financial Studies, 2014): over 1994 to 2012 the average CTA earned about
  6.1% a year gross excess of bills but returns to investors after fees were not significantly different from zero;
  even gross, CTAs showed no alpha against simple public futures strategies. Fees captured most of the edge.
* Fung and Hsieh (Journal of Portfolio Management, 1997, summary page by Hsieh): surviving CTA funds beat all funds
  (surviving plus dissolved) by 3.4% a year. Arnold, Kosowski and Zaffaroni (CME Group paper): separating liquidations
  from true failures, the real failure rate of CTAs over 1994 to 2009 was 11.1% a year, below the raw attrition rate.
* Brown, Goetzmann and Park (Journal of Finance, 2001): CTA survival depends on absolute and relative performance,
  excess volatility and age.
* Man Group (data 2000 to 2024): across SG Trend constituents since 2000, scaled to 10% vol, the gap between the best and worst
  trend follower in a calendar year is typically about 10 points. Grade C.

## 2. What we computed (OURS, analyse.py output)

Whole published record, excess of bills, net of the manager's fees:

| Programme | Months | Total CAGR | Excess CAGR | Excess vol | Sharpe | Max DD | Longest underwater | Best 5% of months as share of log growth | At 10% vol: CAGR / max DD |
|---|---|---|---|---|---|---|---|---|---|
| DUNN WMA 1984-11 to 2026-06 | 500 | +12.23% | +8.67% | 31.4% | 0.42 | -60.3% | 89 m | 108% | +3.77% / -24.9% |
| Mulvaney 1999-05 to 2026-05 | 318 | +19.56% | +17.23% | 37.8% | 0.61 | -60.9% | 40 m | 86% | +5.71% / -20.1% |
| EMC Classic 1985-01 to 2026-05 | 495 | +15.90% | +12.27% | 40.9% | 0.45 | -45.1% | 69 m | 126% | +4.13% / -13.6% |
| Eckhardt 1991-08 to 2026-04 | 417 | +9.18% | +6.47% | 17.4% | 0.45 | -27.1% | 44 m | 91% | +4.04% / -21.2% |
| Man AHL Div plc 2016 to 2025 | 120 | +3.11% | +0.89% | 14.8% | 0.13 | -30.0% | 40 m | 163% | +0.84% / -25.4% |

Common window 2010-07 to 2026-04 (190 months; CE-003 starts 2010-07, Eckhardt's data ends 2026-04):

| Series | Basis | Native excess vol | Sharpe | Skew monthly (quarterly) | Max DD native | At 10% vol: CAGR | At 10% vol: max DD |
|---|---|---|---|---|---|---|---|
| Mulvaney | net of 2/20 | 41.7% | 0.68 | +0.39 (+1.73) | -60.9% | +6.52% | -18.3% |
| DUNN WMA | net of 0/25 | 24.3% | 0.42 | +0.05 (+0.59) | -31.2% | +3.81% | -15.9% |
| EMC Classic | net of 2/20 | 17.2% | 0.32 | +0.41 (+0.58) | -31.6% | +2.72% | -21.6% |
| Eckhardt | net of 1/20 | 12.0% | -0.01 | +0.12 (+0.30) | -23.9% | -0.55% | -29.6% |
| CE-M1-R1 | trading only, costs, no fees | 11.6% | 0.65 | +0.06 (+0.64) | -24.7% | +6.12% | -21.6% |
| CE-M1-R0 | trading only, costs, no fees | 10.7% | 0.60 | +0.04 (+0.62) | -24.5% | +5.66% | -23.1% |
| CE-M1-R1 | with simulated 2/20 | 11.7% | 0.37 | +0.07 (+0.64) | -29.4% | +3.26% | -25.6% |
| CE-M1-R0 | with simulated 2/20 | 10.7% | 0.32 | +0.05 (+0.61) | -29.4% | +2.74% | -27.6% |
| DUNN WMA Institutional, live at about 11% vol | net, total incl. interest | about 11.3% | n/v | n/v | -16.1% | +4.15% total, Oct 2011 to Oct 2025 (AutumnGold) | |
| AQR TSMOM factor | gross of fees and costs | 12.5% | 0.46 (2010s), 0.32 (2020-26) | n/v | -22.9% (2010s) | about +4.1% and +2.7% (mu minus sigma squared over 2 at Sharpe times 10%) | |

Window 2016-01 to 2025-12 (the AHL monthly data), at 10% vol excess CAGR: Mulvaney +5.17%, CE-M1-R1 +5.05% (+2.25% after
2/20), CE-M1-R0 +4.48% (+1.64%), DUNN +1.97%, EMC +1.87%, AHL Diversified plc +0.84%, Eckhardt -2.03%.

Chesapeake (annual table only): CAGR 1990 to 2023 +8.0%, 1990 to 2009 +12.0%, 2010 to 2023 +2.6% (OURS from the
AutumnGold annual figures).

## 3. What exceptional programmes do differently (evidence first, then reading)
EVIDENCE
* Risk budget. The programmes with outsized compounding run three to four times our risk: DUNN WMA 31% realised over
  42 years (VaR of 20% fixed until 2013, about 23% expected since), Mulvaney 38%, EMC Classic 41%. Institutional
  flagships run 13 to 17% (AHL 13 to 16%, Aspect fund 17%, Graham K4D-15V 12 to 18%, Lynx 14.6% realised). DUNN sells
  the same engine at half leverage (WMA Institutional, about 11%): over 2011 to 2025 it compounded about 4.2% a year
  including interest. Their headline CAGRs are mostly leverage on Sharpe ratios of 0.4 to 0.7, not larger edges.
* Equal risk. Over 2010-07 to 2026-04, at 10% vol and net of fees, only Mulvaney (+6.5%) beats CE-003 R1 before fees
  (+6.1%); after a simulated 2/20, CE-003 (+2.7 to +3.3%) sits beside EMC (+2.7%) and below DUNN (+3.8%) and Mulvaney.
  Over each whole record, net of fees, the long-lived programmes deliver 3.8 to 5.7% a year at 10% vol.
* Breadth. DUNN doubled markets to 52 in 2006; Chesapeake over 90; EMC over 80; Campbell about 120 instruments;
  Aspect over 190 plus single stocks; Transtrend over 650. Our structural CTA holds about 20 markets with 4.4 effective
  drivers on average (CE-003 results), well below every institutional programme.
* Horizon. The high-compounding programmes describe themselves as long term (DUNN, Mulvaney, Chesapeake, Abraham); EMC
  uses 15 to 90 day systems; institutional programmes blend medium term with non-trend models (Aspect 20% of risk,
  Lynx about a quarter, Winton cut trend to 25 to 30%, Campbell multi-strategy).
* Skew. Monthly skew of the long-lived programmes is modest (DUNN +0.31, Mulvaney +0.58, Eckhardt +0.95) but rises at
  quarterly horizon (+0.90, +0.99, +1.23). CE-003 shows the same shape at a lower level (monthly +0.04 to +0.06,
  quarterly +0.62 to +0.64). EMC's +3.5 is one month (Apr 1987). AHL's monthly skew in 2016 to 2025 is about zero.
* Concentration of growth. In every programme the best 5% of months account for 80 to 130% of total log growth (OURS);
  CE-003: 72 to 76%. Without the few big months, the long-run record is flat or negative.
* Drawdowns and survival. Every high-risk compounder had a 45 to 61% drawdown and multi-year underwater spells (DUNN 89
  months, EMC 69). Assets collapsed after bad runs: JWH from above 2.5bn to below 100m and closed; Winton down about 80%
  after cutting trend; BlueTrend from 16bn to 9.3bn in a year; Abraham closed its futures program; EMC is at 29m and
  Chesapeake LV at 51m. Eckhardt, still reporting, earned nothing over bills from 2010-07 to 2026-04.
* Key years. Large positive years cluster in 2008 and 2022 for everyone; 2014 split (DUNN +36, Mulvaney +67, AHL about
  +33, SG Trend +19.7); 2020 was small or negative for slow programmes (DUNN -2.1) and positive for others.
CLAIM / CONJECTURE (not established here)
* That long horizon plus high leverage is the source of exceptional compounding. The equal-risk numbers say leverage and
  survival explain most of it; Mulvaney is the one case with a materially higher Sharpe (0.68 since 2010), and its
  record includes a -40.7% month (Apr 2025) and a -60.9% drawdown.
* That breadth would raise CE-003's Sharpe. Plausible (institutions all run far wider books), not tested on our data.
* Mulvaney's stated philosophy of judging risk by drawdown rather than volatility comes from a social media thread
  (grade D) and is not used.
STRENGTH: strong for "risk budget, not edge, separates the famous compounders" (computed from the managers' own
records); moderate for breadth and horizon (descriptive, not causal); weak for skew differences (monthly data, few big
months, fees damp the right tail).

## 4. Our candidate at equal risk, gross and net (reading)
* Gross of fees, approximate bands for managers (lower bound adds back only the management fee; upper bound also grosses
  up the incentive fee as if charged on all profits, ignoring high water marks), Sharpe on excess returns:
  2010-07 to 2026-04: Mulvaney 0.73 to 0.90, DUNN 0.42 to 0.57, EMC 0.43 to 0.51, Eckhardt about 0.08.
  Whole records: Mulvaney 0.66 to 0.81, DUNN 0.42 to 0.56, EMC 0.50 to 0.61, Eckhardt 0.50 to 0.61.
  CE-003 before costs: 0.69 to 0.74 (results.md); after modelled costs 0.59 to 0.64; after a 2/20 overlay 0.32 to 0.37.
  Fee schedules used are those listed today (DUNN 0/25, Mulvaney 2/20, EMC 2/20, Eckhardt 1/20); Transtrend's history
  (3/25 before 2014, 2/20 until 2016, per its explanatory notes) shows fees changed over time.
* The comparison is not like for like: CE-003 is a backtest on inspected, selection-biased data (chosen from 13
  variants) with modelled one-tick slippage; the managers are live records with real execution, survivorship and
  fees. A live haircut on CE-003's Sharpe is expected; the AQR factor's 2010s Sharpe (0.46 gross) is a sober outside
  view.
* Placement: before fees CE-003 is in the top of this group at equal risk over 2010-2026 (with Mulvaney), and its
  drawdown at 10% vol (-21.6 to -23.1%) is mid-pack. After fees it would be an ordinary CTA. It reaches the long-run
  10%-vol compounding band of the survivors (3.8 to 5.7%) only if its live Sharpe holds near 0.5 before fees.
* None of the unsuccessful programmes could be put on the 10% footing except Eckhardt (and AHL's recent decade); JWH,
  Abraham, Clarke, BlueTrend and Winton monthly data were not found, so the equal-risk table is still survivor biased
  upward, consistent with the 3.4% a year bias measured by Fung and Hsieh.

## Sources (read 2026-12-01 unless stated)
AutumnGold program reports: DUNN WMA https://autumngold.com/Advisor/gold_report.php?id=393 ; Mulvaney
https://www.autumngold.com/Advisor/gold_report.php?id=341 ; EMC Classic https://www.autumngold.com/Advisor/gold_report.php?id=301 ;
Eckhardt https://www.autumngold.com/Advisor/gold_report.php?id=397 ; Chesapeake LV https://www.autumngold.com/Advisor/cta_profile.php?id=388
and https://www.autumngold.com/888/leaf_report_english.php?id=388 ; DUNN WMA Institutional https://www.autumngold.com/Advisor/gold_report.php?id=114665
and https://autumngold.com/ascent/leaf_report.php?id=114665 ; FundPeak https://ctadatabase.fundpeak.com/Program.aspx?id=2082 .
DUNN program notes (RCM): https://www.rcmalternatives.com/?p=4647 , https://www.rcmalternatives.com/?p=4755 .
Man AHL Diversified factsheet Dec 2025: https://swissfunddata.ch/sfdpub/docs/fsm-2320_00_01-20251231-en.pdf ; AHL 2008:
https://hedgeweek.com/news/man-announces-launch-managed-futures-product ; AHL and Winton 2014:
https://uk.finance.yahoo.com/news/computer-driven-hedge-funds-end-145100589.html ; AHL target vol: https://www.rcmalternatives.com/?p=4560 .
Transtrend: https://www.transtrend.com/en/strategies/dtp/ , https://transtrend.com/en/strategies/dtp/explanatory-notes-dtp/ ,
https://www.sec.gov/Archives/edgar/data/1399406/000110465915021268/a15-1150_110k.htm , https://risk.net/7926401 , https://www.risk.net/node/2247529 .
Winton: https://www.sec.gov/Archives/edgar/data/0001066658/000119312508187949/dposam.htm , https://www.fa-mag.com/news/london-quant-pioneer-david-harding-gains-on-road-back-from--27-billion-plunge-71434.html ,
https://www.bloombergquint.com/markets/harding-rewrites-winton-hedge-fund-playbook-in-search-of-returns , https://www.bloomberg.com/news/articles/2013-01-08/london-s-quantitative-hedge-funds-report-second-year-of-losses .
Aspect: https://www.cfs.com.au/content/dam/cfs-au/web/documents/corporate/adviser-aspect-capital-trend-following-why.pdf ,
https://cfs.com.au/content/dam/cfs-winged/documents/adviser/investment-solutions/aspect-diversified-futures-fund-update.pdf , https://www.rcmalternatives.com/?p=4511 .
Graham: https://capedge.com/filing/1066656/0001193125-20-086375/MSCG-10K-2019FY . Campbell:
https://www.sec.gov/Archives/edgar/data/1043951/000114036124014821/ef20022341_10k.htm . Lynx: https://hedgenordic.com/2026/07/lynx-delivers-second-best-first-half-in-25-year-history/ ,
https://hedgenordic.com/2021/04/lynx-wins-20-year-award-but-is-not-relaxing/?print=pdf , https://hedgenordic.com/2022/10/lynx-stays-true-to-main-objective , https://www.rcmalternatives.com/?p=4539 .
Mulvaney: https://institutionalinvestor.com/article/2d36as2c091fx1ebovxmo/premium/this-fund-is-up-124-percent-this-year ,
https://priceactionlab.substack.com/p/the-amazing-performance-of-mulvaney . EMC: https://www.rcmalternatives.com/fund/classic/ .
Abraham: https://www.canadianrecord.com/news/longtime-futures-trading-firm-abraham-trading-shifting-multi-asset-focus ,
https://www.abrahamtrading.com/fortress-fund/faq , https://www.institutionalinvestor.com/article/2bswtm8ouka9alqjyx3wg/portfolio/a-texas-maverick-is-trying-to-save-endowments-from-the-next-stock-market-crash-will-they-listen .
Clarke: https://www.opalesque.com/OFI1205/Founders_accounts_for_differences_between_programs205.html . Sunrise:
https://www.hedgeweek.com/sunrise-capital-partners-opens-aggressive-diversified-strategy-outside-investors/ .
JWH: https://www.boston.com/news/local-news/2012/11/09/red-sox-owner-john-henry-to-shutter-trading-firm/ ,
https://www.elitetrader.com/et/threads/john-w-henry-to-stop-managing-client-money.253179 , https://www.rcmalternatives.com/?p=8503 .
BlueTrend: https://www.cnbc.com/id/101734580 , https://www.institutionalinvestor.com/article/b18bk67g8jfbrm/systematica-investments ,
https://institutionalinvestor.com/article/b18bk2lsz07myp/ctas-suffer-another-quarterly-setback ,
https://alpha-maven.com/story/managed-futures/systematica-fund-down-19-following-market-rout-reuterscom .
Indices: https://publishedresearch.cambridgeassociates.com/?p=19140 , https://thefullfx.com/?p=3378 , https://www.toptradersunplugged.com/?p=20381 ,
https://www.hedgeweek.com/ctas-rise-best-monthly-gain-five-years-managed-futures-hedge-funds-end-2020/ , https://www.barclayhedge.com/pr_jan_20_2009/ ,
https://barclayhedge.com/insider/pr_feb_18_2009 , https://barclayhedge.com/insider/cta-press-release-january-2023 , https://thefullfx.com/?p=7156 , https://cfm.com/?p=2414 .
Academic: https://econpapers.repec.org/RePEc:oup:rfinst:v:27:y:2014:i:11:p:3099-3132. ; https://people.duke.edu/~dah7/jpm1997.htm ;
https://www.cmegroup.com/education/files/survival-of-commodity-trading-advisors.pdf ; https://ideas.repec.org/a/bla/jfinan/v56y2001i5p1869-1886.html ;
https://www.man.com/insights/deep-dive-trend-following .
