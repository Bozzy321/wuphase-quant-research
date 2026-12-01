# DI-001 probe 2 (structure only): SymbolChangedEvent history per mapping mode, data for a serial FX contract, timing.
from AlgorithmImports import *
import numpy as np, pandas as pd, time as _t
if "qb" not in globals():
    qb = QuantBook()
o = ["DI probe 2"]
f = qb.add_future("6E", Resolution.DAILY)
for m in ("LAST_TRADING_DAY", "OPEN_INTEREST", "FIRST_DAY_MONTH", "OPEN_INTEREST_ANNUAL"):
    try:
        e = qb.history(SymbolChangedEvent, f.symbol, datetime(2012, 1, 1), datetime(2013, 1, 1), Resolution.DAILY,
                       data_mapping_mode=getattr(DataMappingMode, m))
        e = e.reset_index()
        o.append(m + " n " + str(len(e)) + " : " + " ".join(f"{pd.Timestamp(t).date()}>{SecurityIdentifier.parse(str(n)).date.strftime('%Y%m%d')}" for t, n in zip(e["time"], e["newsymbol"])))
    except Exception as ex:
        o.append(m + " error " + str(ex)[:300])
try:
    sid = SecurityIdentifier.parse(str(e["oldsymbol"].iloc[0]))
    o.append("sid parse ok " + str(sid.date))
except Exception as ex:
    o.append("sid parse error " + str(ex)[:200])
# serial contract 6E G12 (expiry 2012-02-13) and H12
for exp in (datetime(2012, 2, 13), datetime(2012, 3, 19), datetime(2012, 1, 9)):
    try:
        s = Symbol.create_future("6E", Market.CME, exp)
        h = qb.history(s, datetime(2011, 11, 1), datetime(2012, 3, 20), Resolution.DAILY)
        x = h.reset_index() if len(h) else h
        o.append(f"contract {exp.date()}: rows {len(h)}" + (f" first {x['time'].iloc[0]} last {x['time'].iloc[-1]} vol sum {x['volume'].sum() if 'volume' in x else 'na'} nunique close {x['close'].nunique() if 'close' in x else 'na'}" if len(h) else ""))
    except Exception as ex:
        o.append(f"contract {exp.date()} error " + str(ex)[:200])
t0 = _t.time()
g = qb.add_future("CL", Resolution.DAILY); g.set_filter(timedelta(0), timedelta(400))
fh = qb.future_history(g.symbol, datetime(2015, 1, 1), datetime(2016, 1, 1), Resolution.DAILY)
df = fh.data_frame if hasattr(fh, "data_frame") else fh
o.append(f"CL 1y future_history rows {len(df)} contracts {df.reset_index()['expiry'].nunique()} secs {_t.time()-t0:.1f}")
t0 = _t.time()
h = qb.history(g.symbol, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY, data_mapping_mode=DataMappingMode.OPEN_INTEREST, data_normalization_mode=DataNormalizationMode.BACKWARDS_RATIO, contract_depth_offset=0)
o.append(f"CL cont 18y rows {len(h)} secs {_t.time()-t0:.1f}")
DIPROBE2_OUT = "\n".join(o)
print(DIPROBE2_OUT)
