# PROPX-002 step 1 data probe (no outcomes computed). Research node, QC data only. For each candidate market not in the
# 20-market study: does QC return daily continuous data (Panama depth 0, LAST_TRADING_DAY), first and last date, sessions,
# tick, multiplier, and DD-008-type defects: days with |r| >= 8 (r = close change / previous EWMA sd, alpha 1/61), the
# weekday and day of month, whether the RAW front close changed by a different amount (roll flag), and the change of
# ln(RAW front / RAW next). Only this small table leaves QC.
from AlgorithmImports import *
import numpy as np, pandas as pd
if "qb" not in globals():
    qb = QuantBook()
_LTD = DataMappingMode.LAST_TRADING_DAY
CANDS = ["ZQ", "GE", "SR3", "SR1", "BZ", "B", "RB", "HO", "6C", "6S", "6M", "6N", "6L", "6Z", "DX", "FGBL", "FGBM", "CL", "ZN"]
def _h(s, norm, dep):
    h = qb.history(s, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY, data_mapping_mode=_LTD,
                   data_normalization_mode=norm, contract_depth_offset=dep).reset_index()
    h["d"] = pd.to_datetime(h["time"]).dt.normalize()
    return h.groupby("d")[["open", "close"]].last().astype(float)
o = ["PROPX-002 data probe: tk first last n tick mult | big days (|r|>=8): date wkday dom roll dlnratio"]
for tk in CANDS:
    try:
        f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                          data_mapping_mode=_LTD, contract_depth_offset=0)
        s = f.symbol; sp = qb.securities[s].symbol_properties
        P = _h(s, DataNormalizationMode.BACKWARDS_PANAMA_CANAL, 0)
        if len(P) == 0:
            o.append(f"{tk}: no data"); continue
        R0 = _h(s, DataNormalizationMode.RAW, 0); R1 = _h(s, DataNormalizationMode.RAW, 1)
        C = P.close; dC = C.diff(); sd = np.sqrt((dC ** 2).ewm(alpha=1 / 61, adjust=False).mean()); r = dC / sd.shift(1)
        c0 = R0.close.reindex(P.index); c1 = R1.close.reindex(P.index)
        roll = (c0.diff() - dC).abs() > 0.5 * float(sp.minimum_price_variation)
        dl = np.log(c0 / c1).diff()
        big = r[(r.abs() >= 8) & (r.index >= "2009-06-01")]
        nroll = int(roll[P.index >= "2010-01-01"].sum())
        line = f"{tk}: {P.index[0].date()} {P.index[-1].date()} n{len(P)} tick {sp.minimum_price_variation} mult {sp.contract_multiplier} rolls {nroll} nbig {len(big)}"
        line += " | " + " ".join(f"{d.date()} {d.day_name()[:2]} {d.day} r{v:+.0f} R{int(roll.get(d, False))} q{dl.get(d, np.nan):+.4f}" for d, v in big.items())[:900]
        o.append(line)
    except Exception as e:
        o.append(f"{tk}: error {str(e)[:150]}")
P2DIAG_OUT = "\n".join(o)
print(P2DIAG_OUT)
