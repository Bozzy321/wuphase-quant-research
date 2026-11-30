# Track A (2026-11-30): read a backtest's full order list INSIDE the research kernel with the QC api object
# (api.read_backtest_orders, 100 per call, retry while the list is loading), so no fill or price record leaves QC.
# ORD[key] = DataFrame of filled orders: sym (QC Symbol of the traded contract), v (ticker value), sid (id string),
# submit and fill (UTC Timestamps), fd (fill bar date = UTC date of the last fill, 17:00 New York or 15:15 Chicago bar
# close), dd (decision date = New York date of the 19:00 submission), qty (filled), px (average fill price from the fill
# events), fee (from the fill events), tag, roll (tag starts with "roll").
import time as _time
ORD = globals().get("ORD", {})
def _fee(e):
    try:
        return float(e.order_fee.value.amount)
    except Exception:
        return 0.0
def load_orders(key, pid, bid, total):
    if key in ORD and len(ORD[key]) > 0:
        return ORD[key]
    rows, miss = [], 0
    for start in range(0, total, 100):
        got = None
        for k in range(10):
            try:
                w = api.read_backtest_orders(pid, bid, start, min(start + 100, total))
                if w.orders is not None and len(w.orders) > 0:
                    got = w.orders; break
            except Exception:
                pass
            _time.sleep(2)
        if got is None:
            miss += 1; continue
        for x in got:
            o = x.order; fq, cash, fee = 0.0, 0.0, 0.0
            for e in (x.events or []):
                q = float(e.fill_quantity or 0)
                if q:
                    fq += q; cash += q * float(e.fill_price)
                fee += _fee(e)
            if fq == 0:
                continue
            rows.append(dict(sym=o.symbol, v=o.symbol.value, sid=str(o.symbol.id), oid=int(o.id), submit=pd.Timestamp(str(o.time)[:19]),
                             fill=pd.Timestamp(str(o.last_fill_time)[:19]), qty=fq, px=cash / fq, fee=fee, tag=str(o.tag)))
    df = pd.DataFrame(rows)
    df["fd"] = df.fill.dt.normalize(); df["dd"] = (df.submit - pd.Timedelta(hours=5)).dt.normalize()
    df["roll"] = df.tag.str.startswith("roll")
    df.attrs["missing_pages"] = miss
    ORD[key] = df
    return df
