# ECON-001 step 1: availability probe for QC's own economic and fundamental datasets (research node, project 40208954).
# Tries each dataset through QuantBook history, reports whether it loads, coverage, row counts, columns, and the
# weekday pattern of the timestamps QC assigns (to tell reference-date stamping from publication-time stamping).
# Prints no price data beyond a handful of example timestamps and values. Output variable EA_OUT.
from AlgorithmImports import *
import numpy as np, pandas as pd, traceback
if "qb" not in globals():
    qb = QuantBook()
_L = []
def P(*a):
    _L.append(" ".join(str(x) for x in a))
WD = "MTWTFSS"
def desc(label, df, valcols=None, nshow=4):
    if df is None or len(df) == 0:
        P(label, "LOADS but EMPTY"); return
    x = df.reset_index()
    tcol = "time" if "time" in x.columns else x.columns[1]
    t = pd.to_datetime(x[tcol])
    cols = [c for c in x.columns if c not in ("symbol", "time")]
    wd = pd.Series([WD[d] for d in t.dt.weekday]).value_counts().to_dict()
    hrs = pd.Series(t.dt.strftime("%H:%M")).value_counts().head(3).to_dict()
    P(label, "LOADS rows", len(x), "first", t.min().date(), "last", t.max().date(), "weekday", wd, "hh:mm", hrs)
    P("   cols", cols[:25])
    vc = valcols or cols[:3]
    vc = [c for c in vc if c in x.columns]
    for i in list(range(min(nshow, len(x)))) + list(range(max(0, len(x) - 2), len(x))):
        P("   eg", t.iloc[i], [(c, x[c].iloc[i]) for c in vc][:4])
def H(cls, tick, a=datetime(1989, 1, 1), b=datetime(2026, 11, 30)):
    s = qb.add_data(cls, tick, Resolution.DAILY).symbol
    return qb.history(s, a, b, Resolution.DAILY)
def names(obj, pat=None, n=60):
    try:
        L = [m for m in dir(obj) if not m.startswith("_")]
        if pat:
            L = [m for m in L if any(p.lower() in m.lower() for p in pat)]
        return L[:n]
    except Exception as e:
        return "ERR " + str(e)[:100]

P("== 1 US Treasury yield curve (USTreasuryYieldCurveRate)")
try: desc("USTYCR", H(USTreasuryYieldCurveRate, "USTYCR"), ["twoyear", "tenyear", "onemonth"])
except Exception as e: P("USTYCR FAILS", str(e)[:300])

P("== 2 FRED")
for tk in ["DGS2", "DFF", "DFEDTARU", "T10Y2Y", "T5YIE", "VIXCLS", "BAMLH0A0HYM2", "ICSA", "PAYEMS", "CPIAUCSL"]:
    try: desc("FRED " + tk, H(Fred, tk), ["value"])
    except Exception as e: P("FRED", tk, "FAILS", str(e)[:200].replace("\n", " "))

P("== 3 CFTC COT")
try:
    P("CFTC.Markets", len(names(CFTC.Markets, None, 2000)), "helpers; matches:",
      names(CFTC.Markets, ["SP_500", "NASDAQ", "RUSSELL", "NIKKEI", "TREASURY", "NOTE", "BOND", "EURO", "YEN", "POUND", "BRITISH", "AUSTRALIAN", "GOLD", "SILVER", "COPPER", "CRUDE", "WTI", "NATURAL", "WHEAT", "CORN", "SOYBEANS"], 120))
except Exception as e: P("CFTC.Markets FAILS", str(e)[:200])
for cls in ("CFTCLegacy", "CFTCDisaggregated", "CFTCFinancialFutures"):
    try:
        C = eval(cls)
        P(cls, "members:", names(C, ["long", "short", "net", "open_interest", "report", "futures"], 60))
    except Exception as e: P(cls, "FAILS", str(e)[:200])
for cls, mk in (("CFTCLegacy", "E_MINI_SP_500"), ("CFTCFinancialFutures", "E_MINI_SP_500"), ("CFTCDisaggregated", "GOLD"), ("CFTCDisaggregated", "NATURAL_GAS")):
    try: desc(cls + " " + mk, H(eval(cls), getattr(CFTC.Markets, mk)), None)
    except Exception as e: P(cls, mk, "FAILS", str(e)[:300].replace("\n", " "))

P("== 4 EIA (USEnergy)")
try:
    P("USEnergy attrs", names(USEnergy, None, 40))
    P("Petroleum.UnitedStates stocks:", names(USEnergy.Petroleum.UnitedStates, ["Stocks"], 40))
except Exception as e: P("USEnergy names FAILS", str(e)[:200])
for nm in ("WEEKLY_ENDING_STOCKS_EXCLUDING_SPR_OF_CRUDE_OIL", "WeeklyEndingStocksExcludingSprOfCrudeOil"):
    try:
        tk = getattr(USEnergy.Petroleum.UnitedStates, nm); P("crude helper", nm, "=", tk)
        desc("EIA crude ex SPR", H(USEnergy, tk), ["value"]); break
    except Exception as e: P("EIA", nm, "FAILS", str(e)[:200].replace("\n", " "))
for tk in ("NG.NW2_EPG0_SWO_R48_BCF.W", "PET.WCRSTUS1.W", "PET.W_EPC0_SAX_YCUOK_MBBL.W"):
    try: desc("EIA raw " + tk, H(USEnergy, tk), ["value"])
    except Exception as e: P("EIA raw", tk, "FAILS", str(e)[:200].replace("\n", " "))

P("== 5 BLS")
for cls, tk in (("BLSEconomicSurveysCpi", "CPI"), ("BLSEconomicSurveysCes", "CES")):
    try: desc(cls, H(eval(cls), tk), None)
    except Exception as e: P(cls, "FAILS", str(e)[:300].replace("\n", " "))

P("== 6 EODHD")
try: desc("EODHD events CPI", H(EODHDEconomicEvents, EODHD.Events.UnitedStates.CPI, datetime(2018, 1, 1)), None)
except Exception as e: P("EODHD events FAILS", str(e)[:300].replace("\n", " "))
try: desc("EODHD macro US unemployment", H(EODHDMacroIndicators, EODHD.MacroIndicators.UnitedStates.UNEMPLOYMENT_TOTAL_PERCENT, datetime(1997, 1, 1)), None)
except Exception as e: P("EODHD macro FAILS", str(e)[:300].replace("\n", " "))

P("== 7 ECB")
try: desc("ECB policy rates", H(ECBPolicyRates, ECB.PolicyRates.EURO_AREA), ["deposit_facility_rate", "main_refinancing_rate"])
except Exception as e: P("ECB policy FAILS", str(e)[:300].replace("\n", " "))
try: desc("ECB AAA spot curve", H(ECBYieldCurve, ECB.YieldCurves.AAA_SPOT), ["two_year", "ten_year"])
except Exception as e: P("ECB curve FAILS", str(e)[:300].replace("\n", " "))

P("== 8 Fed primary credit rate (risk free model)")
try:
    m = qb.risk_free_interest_rate_model
    for d in (datetime(2008, 12, 10), datetime(2008, 12, 17), datetime(2015, 12, 16), datetime(2015, 12, 17), datetime(2022, 3, 16), datetime(2022, 3, 17), datetime(2026, 11, 2)):
        P("   rate", d.date(), m.get_interest_rate(d))
except Exception as e: P("risk free FAILS", str(e)[:300])

P("== 9 Futures open interest and VIX")
try:
    f = qb.add_future("CL", Resolution.DAILY); f.set_filter(timedelta(0), timedelta(70))
    h = qb.future_history(f.symbol, datetime(2015, 3, 2), datetime(2015, 3, 20), Resolution.DAILY)
    df = h.data_frame if hasattr(h, "data_frame") else h
    P("CL chain cols", list(df.columns)[:20])
    P("   openinterest non-null", int(df["openinterest"].notna().sum()) if "openinterest" in df.columns else "absent", "rows", len(df))
except Exception as e: P("OI FAILS", str(e)[:300].replace("\n", " "))
try:
    v = qb.add_index("VIX", Resolution.DAILY).symbol
    desc("VIX index", qb.history(v, datetime(1989, 1, 1), datetime(2026, 11, 30), Resolution.DAILY), ["close"])
except Exception as e: P("VIX FAILS", str(e)[:300].replace("\n", " "))
EA_OUT = "\n".join(_L)
print(EA_OUT[:3000])
