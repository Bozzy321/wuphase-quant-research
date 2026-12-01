# PROPX-002 step 1 data probe 2 (no outcomes). (a) markets that returned no data with the default market, retried with
# an explicit exchange; (b) Eurodollar (GE) after the 2023 SOFR conversion: zero-change share and mean absolute change by
# year; (c) contract-level FX series (p2_fx.cl_series) for 6C 6S 6M 6N: sessions, rolls, and days with |r| >= 6, to show
# whether the DD-008 serial-expiry shifts are gone. Only this small table leaves QC.
from AlgorithmImports import *
import numpy as np, pandas as pd
if "qb" not in globals():
    qb = QuantBook()
exec(open("p2_fx.py").read(), globals())
o = ["PROPX-002 probe 2"]
for tk, mk in (("ZQ", Market.CBOT), ("ZQ", Market.CME), ("SR3", Market.CME), ("SR1", Market.CME), ("FGBL", Market.EUREX), ("B", Market.ICE), ("DX", Market.ICE)):
    try:
        f = qb.add_future(tk, Resolution.DAILY, mk, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                          data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
        h = qb.history(f.symbol, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY)
        o.append(f"{tk}/{mk}: rows {len(h)}" + (f" {h.index.get_level_values(-1)[0]} {h.index.get_level_values(-1)[-1]}" if len(h) else ""))
    except Exception as e:
        o.append(f"{tk}/{mk}: error {str(e)[:120]}")
try:
    f = qb.add_future("GE", Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2020, 1, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    s = h.groupby(pd.to_datetime(h["time"]).dt.normalize())["close"].last()
    dc = s.diff()
    by = pd.DataFrame(dict(z=(dc == 0), a=dc.abs())).groupby(s.index.year).agg(n=("z", "size"), zero=("z", "mean"), mabs=("a", "mean"))
    o.append("GE by year: " + " ".join(f"{y} n{int(r.n)} zero{r.zero:.0%} mabs{r.mabs:.4f}" for y, r in by.iterrows()) + f" | last nonzero change {dc[dc != 0].index[-1].date()} | level end {s.iloc[-1]}")
except Exception as e:
    o.append(f"GE: error {str(e)[:150]}")
for tk in ("6C", "6S", "6M", "6N"):
    try:
        D = cl_series(tk); df = D["df"]
        dC = df.close.diff(); sd = np.sqrt((dC ** 2).ewm(alpha=1 / 61, adjust=False).mean()); r = dC / sd.shift(1)
        big = r[(r.abs() >= 6) & (r.index >= "2009-06-01")]
        o.append(f"{tk} contract-level: {df.index[0].date()} {df.index[-1].date()} n{len(df)} rolls {int(df.roll.sum())} n|r|>=6 {len(big)}: " +
                 " ".join(f"{d.date()} {d.day_name()[:2]} r{v:+.0f}{'R' if df.roll.get(d, False) else ''}" for d, v in big.items())[:600])
    except Exception as e:
        import traceback
        o.append(f"{tk}: error {traceback.format_exc()[-300:]}")
P2DIAG2_OUT = "\n".join(o)
print(P2DIAG2_OUT)
