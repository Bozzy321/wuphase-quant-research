# MOVES-001 data probe (fields only, no outcomes): which columns QC returns for continuous futures RAW depth 0/1 and
# OpenInterest, for three markets. Prints column names, row counts, NaN shares and whether an expiry level exists.
from AlgorithmImports import *
import pandas as pd, numpy as np
if "qb" not in globals():
    qb = QuantBook()
o = []
for tk in ("CL", "ZC", "6E"):
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    for dep in (0, 1):
        try:
            h = qb.history(f.symbol, datetime(2020, 1, 1), datetime(2020, 6, 1), Resolution.DAILY,
                           data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, data_normalization_mode=DataNormalizationMode.RAW,
                           contract_depth_offset=dep)
            o.append(f"{tk} raw d{dep}: index {list(h.index.names)} cols {list(h.columns)[:14]} rows {len(h)}")
            hr = h.reset_index()
            if "expiry" in hr:
                o.append(f"   expiries {sorted(set(str(x)[:10] for x in hr['expiry']))[:6]}")
            o.append(f"   vol nan {hr['volume'].isna().mean() if 'volume' in hr else 'none'}; close head {hr['close'].head(2).tolist()}")
        except Exception as e:
            o.append(f"{tk} raw d{dep} ERROR {repr(e)[:200]}")
        try:
            oi = qb.history(OpenInterest, f.symbol, datetime(2020, 1, 1), datetime(2020, 6, 1), Resolution.DAILY,
                            data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, data_normalization_mode=DataNormalizationMode.RAW,
                            contract_depth_offset=dep)
            o.append(f"   OI d{dep}: index {list(oi.index.names)} cols {list(oi.columns)} rows {len(oi)}")
        except Exception as e:
            o.append(f"   OI d{dep} ERROR {repr(e)[:200]}")
MDIAG_OUT = "\n".join(o)
print(MDIAG_OUT)
