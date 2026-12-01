# ECON-001 step 1: free economic and fundamental data in this QC account (probed 2026-12-01)

Probe: ec_avail.py and ec_map.py on research node R2-8, project 40208954, notebook econ001.ipynb (QuantBook history;
nothing purchased, no Object Store, no custom data). "Loads" means the history call returned rows in this account, so
no subscription was needed for research use. Timestamps are New York unless stated. Revisions: QC serves one vintage;
where the series is revised by its publisher that vintage is the latest, not the first release (checked from the
stamping pattern and publisher practice, not from a vintage comparison).

| dataset (QC class) | loads | coverage seen | frequency | QC timestamp | point in time? | revisions |
|---|---|---|---|---|---|---|
| US Treasury par yield curve (USTreasuryYieldCurveRate) | yes | 1990-01-02 to 2026-11-27, 1M to 30Y | daily | quote date 16:30 (quotes taken about 15:30) | yes, about an hour after the quote | none (market quotes) |
| FRED daily rates and spreads (Fred: DGS2, DFF, DFEDTARU, T10Y2Y, T5YIE, VIXCLS) | yes | 1998 on (DFEDTARU from 2008-12, BAMLH0A0HYM2 only 2023-12 on) | daily | observation date plus one day, 00:00 | close enough for daily use (a market rate known at the close) | none for market rates |
| FRED macro (PAYEMS, CPIAUCSL, ICSA) | yes | 1998 on | monthly / weekly | reference period start (PAYEMS, CPI) or week end plus one day (ICSA) | NO: stamped weeks before publication; latest vintage | latest vintage (payrolls and claims are revised) |
| CFTC Commitments of Traders (CFTCLegacy, CFTCDisaggregated, CFTCFinancialFutures) | yes | legacy 1997-09 on, TFF and disaggregated 2006-06 on; all 20 markets mapped except NYMEX natural gas (helper NATURAL_GAS empty) | weekly | release time, Friday 15:30, holiday-delayed releases stamped on their actual day | YES | rare publisher corrections; one vintage |
| EIA weekly petroleum (USEnergy, e.g. PET.WCESTUS1.W crude ex SPR) | yes | 1989-01 on | weekly | reference week end (Friday) 00:00 | NO as stamped: released the next Wednesday 10:30 (Thursday in holiday weeks), needs a manual lag | weekly values rarely revised |
| EIA natural gas storage (NG.NW2_EPG0_SWO_R48_BCF.W) | empty | none | | | | |
| BLS CPI and CES (BLSEconomicSurveysCpi, BLSEconomicSurveysCes) | yes | 2000-02 on, non seasonally adjusted | monthly | release time 08:30 | YES for timing | CPI NSA not revised; CES values are a single vintage (likely latest) |
| EODHD economic events (estimate, previous) | yes | 2022-01 on only | event | event day | partly (scheduled with estimate) | unknown |
| EODHD macro indicators | yes | annual values | annual | period | no | latest |
| ECB policy rates and AAA yield curve (ECBPolicyRates, ECBYieldCurve) | yes | 1999 on / 2004-09 on | daily | daily, Berlin | yes for daily use | none |
| Fed rate model (risk_free_interest_rate_model) | yes | 2003 on | on change | effective day | yes | none |
| Cboe VIX index | yes | 2003-07 on | daily | 15:15 | yes | none |
| Futures open interest | not in the daily chain history columns; needs a separate OpenInterest request (not probed) | | | | | |
| USDA WASDE | not in QC (only USDA fruit and vegetables) | | | | | |
| Fed funds futures, SOFR futures | not in QC (DD-008b) | | | | | |

Use for ECON-001: COT is the only free, publication-stamped dataset with weekly coverage of all our markets back to
before 2009, so it carries the one study (COT-HP). EIA would need a hand-made release lag and has no gas storage;
FRED macro series are not point in time; consensus expectations exist only from 2022 (EODHD), too short.

Decisions for Bowen (none needed to run COT-HP):
1. Hand-entered public calendars (for example FOMC meeting dates from federalreserve.gov) are not QC data; using them
   inside QC code would bring outside information in, so they were not used.
2. Point-in-time macro vintages (ALFRED first releases) or consensus surveys before 2022 would need custom data from a
   URL or a purchase.
