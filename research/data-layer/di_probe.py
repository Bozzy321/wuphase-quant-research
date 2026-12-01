# DI-001 step 0 probe (structure only, no outcomes): what QC returns for continuous-future history under each
# mapping mode and normalisation, whether SymbolChangedEvent history is available, and which columns future_history
# gives for individual contracts. Research node, QC data only; only this small text leaves QC.
from AlgorithmImports import *
import numpy as np, pandas as pd
if "qb" not in globals():
    qb = QuantBook()
o = ["DI probe"]
o.append("mapping modes: " + ",".join(n for n in dir(DataMappingMode) if n.isupper()))
o.append("normalisations: " + ",".join(n for n in dir(DataNormalizationMode) if n.isupper()))
f = qb.add_future("6E", Resolution.DAILY, data_normalization_mode=DataNormalizationMode.RAW,
                  data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
h = qb.history(f.symbol, datetime(2012, 2, 1), datetime(2012, 3, 31), Resolution.DAILY)
o.append("cont hist index " + str(h.index.names) + " cols " + str(list(h.columns)))
x = h.reset_index()
o.append("rows " + str(len(x)) + " first " + " | ".join(str(v) for v in x.iloc[0].values[:8]))
if "symbol" in x.columns:
    o.append("symbols " + str(sorted(set(str(s) for s in x["symbol"]))))
if "expiry" in x.columns:
    o.append("expiries " + str(sorted(set(str(s) for s in x["expiry"]))))
for nm, args in (("SCE", (SymbolChangedEvent, f.symbol, datetime(2011, 1, 1), datetime(2013, 1, 1))),):
    try:
        e = qb.history(*args)
        o.append(nm + " type " + str(type(e)) + " n " + str(len(e) if hasattr(e, "__len__") else "?"))
        try:
            ee = e.reset_index() if hasattr(e, "reset_index") else pd.DataFrame(list(e))
            o.append(nm + " cols " + str(list(ee.columns)) + " head " + ee.head(6).to_string()[:900])
        except Exception as ex2:
            o.append(nm + " list " + " ; ".join(f"{z.time} {z.old_symbol} {z.new_symbol}" for z in list(e)[:12]))
    except Exception as ex:
        o.append(nm + " error " + str(ex)[:300])
f.set_filter(timedelta(0), timedelta(220))
fh = qb.future_history(f.symbol, datetime(2012, 2, 8), datetime(2012, 2, 22), Resolution.DAILY)
df = fh.data_frame if hasattr(fh, "data_frame") else fh
o.append("future_history index " + str(df.index.names) + " cols " + str(list(df.columns)))
y = df.reset_index()
y["d"] = pd.to_datetime(y["time"]).dt.normalize()
o.append(y.groupby(["expiry", "d"])[[c for c in ("close", "volume", "openinterest", "askclose", "bidclose") if c in y.columns]].last().to_string()[:2500])
o.append("cont around 2012-02-14: " + x[[c for c in ("expiry", "symbol", "time", "close") if c in x.columns]].iloc[5:16].to_string()[:1500])
try:
    oi = qb.history(OpenInterest, f.symbol, datetime(2012, 2, 1), datetime(2012, 2, 20))
    o.append("OI cont hist cols " + str(list(oi.columns)) + " n " + str(len(oi)))
except Exception as ex:
    o.append("OI hist error " + str(ex)[:200])
sp = qb.securities[f.symbol].symbol_properties
o.append(f"6E sp mult {sp.contract_multiplier} tick {sp.minimum_price_variation} lot {sp.lot_size} quote {sp.quote_currency}")
DIPROBE_OUT = "\n".join(o)
print(DIPROBE_OUT)
