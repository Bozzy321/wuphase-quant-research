# ECON-001: list CFTC.Markets helper names (upper case) matching each of the 20 markets, with row counts of the
# legacy report, so the COT mapping is chosen by contract identity, not by results. Output variable EM_OUT.
from AlgorithmImports import *
if "qb" not in globals():
    qb = QuantBook()
KW = {"ES": ["SP_500"], "NQ": ["NASDAQ"], "RTY": ["RUSSELL_2000", "RUSSELL_E"], "NKD": ["NIKKEI"],
      "ZT": ["2_Y", "TWO_Y", "2Y"], "ZF": ["5_Y", "FIVE_Y", "5Y"], "ZN": ["10_Y", "TEN_Y", "10Y"], "ZB": ["US_TREASURY_BOND", "UST_BOND", "TREASURY_BOND"],
      "6E": ["EURO_FX"], "6J": ["JAPANESE_YEN"], "6B": ["BRITISH_POUND"], "6A": ["AUSTRALIAN_DOLLAR"],
      "GC": ["GOLD"], "SI": ["SILVER"], "HG": ["COPPER"], "CL": ["CRUDE_OIL_LIGHT", "WTI"], "NG": ["NATURAL_GAS", "NAT_GAS"],
      "ZW": ["WHEAT"], "ZC": ["CORN"], "ZS": ["SOYBEANS"]}
ALL = [m for m in dir(CFTC.Markets) if m.isupper() or (m.upper() == m)]
_o = []
for tk, kws in KW.items():
    c = [m for m in ALL if any(k in m for k in kws) and not any(x in m for x in ("OPTION", "CSO", "SPREAD", "XRATE", "_SMALL", "MICRO", "DIFF", "INDEX_DIVID", "AVG"))][:12]
    row = []
    for m in c:
        try:
            s = qb.add_data(CFTCLegacy, getattr(CFTC.Markets, m), Resolution.DAILY).symbol
            h = qb.history(s, datetime(2009, 1, 1), datetime(2026, 11, 30), Resolution.DAILY)
            n = len(h); oi = float(h["openinterest"].median()) if n else 0
            row.append(f"{m}:{n}:{oi:.0f}")
        except Exception as e:
            row.append(f"{m}:ERR")
    _o.append(tk + " " + " ".join(row))
EM_OUT = "\n".join(_o)
print(EM_OUT)
