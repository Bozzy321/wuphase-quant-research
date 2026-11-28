import datetime as _dt
class Resolution: DAILY = "daily"
class Universe: UNCHANGED = "UNCHANGED"
class Delisting: pass
class _Hours:
    def is_date_open(self, d): return d.weekday() < 5
class _Exch: hours = _Hours()
class _Sec: exchange = _Exch()
class _SecDict(dict):
    def __getitem__(self, k): return _Sec()
class _Sym:
    def __init__(self, sid, tk): self.id, self.value = sid, tk
    def __str__(self): return self.value
class _US: resolution = None
class _UFac:
    def etf(self, x, settings, cb): return ("etf", x, cb)
class QCAlgorithm:
    def __init__(self):
        self.securities = _SecDict(); self.universe_settings = _US(); self.universe = _UFac(); self.unis = []; self.logs = []
    def set_start_date(self, *a): self.start = _dt.date(*a)
    def set_end_date(self, *a): self.end = _dt.date(*a)
    def set_cash(self, c): pass
    def add_equity(self, tk, r):
        class X: pass
        x = X(); x.symbol = _Sym("SPY R735QTJ8XC9X", tk); return x
    def add_universe(self, u): self.unis.append(u)
    def get_parameter(self, n): return None
    def log(self, m): self.logs.append(m)
    def history(self, cls, syms, s, e):
        import pandas as pd
        rows = [((sy, pd.Timestamp("2021-03-02")), {"type": "Delisted"}) for sy in syms if sy.value.startswith("DEAD")]
        if not rows: return pd.DataFrame()
        idx = pd.MultiIndex.from_tuples([r[0] for r in rows]); return pd.DataFrame([r[1] for r in rows], index=idx)
