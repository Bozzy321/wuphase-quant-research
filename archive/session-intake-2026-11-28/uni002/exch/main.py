# =============================================================================================================
# WUPHASE UNI-002 EXCHANGE-CODE PROBE (one file, QC backtest). No orders, no ObjectStore, no other project touched.
#
# The UNI-002 pilot (2021-2022) found 1,617 classified securities whose SecurityReference.ExchangeId is "NYSE"
# (BA, JPM, XOM ...), and others "AMEX", "OTCM", "ARCA". CYP's universe filter allows only {"NYS", "NAS", "ASE"}, so
# those names are excluded from CYP. This probe measures, at the first session of January and July of every year,
#   E1  ExchangeId codes among names with fundamental data: securities and dollar volume per code
#   E2  CYP's filter: names passing every CYP rule except the exchange rule, split by exchange code (how many CYP
#       removes only because of the code), and the same for IsPrimaryShare == False among CYP's passers
#   E3  same ticker on two identifiers in the same session
# =============================================================================================================
from AlgorithmImports import *
import time as _time
import traceback
from collections import Counter
from datetime import datetime, timedelta, date

import numpy as np
import pandas as pd

VERSION = "WuPhase UNI-002 exchange-code probe v1.1 (28 Nov 2026)"
ALLOWED_EXCH = {"NYS", "NAS", "ASE"}
EXCLUDED_SECTORS = {103, 207, 104}
FUND_PROXY_GROUPS = {10601, 10602, 10606}
P = dict(min_market_cap_usd=500_000_000.0, max_market_cap_usd=15_000_000_000.0, min_adv_usd=5_000_000.0)


def fnum(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else 0.0
    except Exception:
        return 0.0


class ExchProbe(QCAlgorithm):

    def initialize(self):
        self.set_start_date(1998, 1, 1)
        self.set_end_date(2025, 10, 10)
        self.set_cash(100000)
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self._select)
        self.done, self.rows, self.codes, self.errors = set(), [], {}, []
        self.t0 = _time.time()
        self.log(f"{VERSION}: started. No orders. Results print at the end.")

    def _open(self, d):
        try:
            return bool(self.securities[self.spy].exchange.hours.is_date_open(datetime(d.year, d.month, d.day)))
        except Exception:
            return d.weekday() < 5

    def _prev_open(self, d):
        x = d - timedelta(days=1)
        for _ in range(12):
            if self._open(x):
                return x
            x -= timedelta(days=1)
        return None

    def _select(self, fundamental):
        try:
            s = self._prev_open(self.time.date())
            if s is None or s.month not in (1, 7) or (s.year, s.month) in self.done:
                return Universe.UNCHANGED
            self.done.add((s.year, s.month))
            self._snap(s, list(fundamental))
        except Exception:
            self.errors.append(traceback.format_exc())
            if len(self.errors) <= 3:
                self.log("SNAP ERROR: " + self.errors[-1][-700:])
        return Universe.UNCHANGED

    def _snap(self, s, fl):
        code_n, code_dv = Counter(), Counter()
        cyp_ex, cyp_ex_dv, cyp_np, cyp_np_dv = Counter(), Counter(), Counter(), Counter()
        tk_seen, dup = {}, 0
        hfn = 0
        if not self.rows:
            for f in fl:
                if f.has_fundamental_data and f.security_reference is not None:
                    self.log("SecurityReference attributes: " + ", ".join(a for a in dir(f.security_reference) if not a.startswith("_") and a[0].islower()))
                    break
        for f in fl:
            sym = f.symbol
            tk = sym.value
            if tk in tk_seen:
                dup += 1
            else:
                tk_seen[tk] = 1
            if not f.has_fundamental_data:
                continue
            hfn += 1
            dv = fnum(f.dollar_volume)
            sr = f.security_reference
            ex = str(sr.exchange_id) if sr is not None and sr.exchange_id else "?"
            code_n[ex] += 1
            code_dv[ex] += dv
            # CYP rules other than the exchange rule
            if fnum(f.price) <= 15 or dv < P["min_adv_usd"]:
                continue
            mc = fnum(f.market_cap)
            if not (P["min_market_cap_usd"] <= mc <= P["max_market_cap_usd"]):
                continue
            ac = f.asset_classification
            sc = int(fnum(ac.morningstar_sector_code)) if ac is not None else 0
            if sc <= 0 or sc in EXCLUDED_SECTORS:
                continue
            if getattr(sr, "is_etf", None) is True:
                continue
            ig = int(fnum(ac.morningstar_industry_group_code)) if ac is not None else 0
            if ig in FUND_PROXY_GROUPS:
                continue
            cyp_ex[ex] += 1
            cyp_ex_dv[ex] += dv
            if ex in ALLOWED_EXCH:
                npf = "not primary" if getattr(sr, "is_primary_share", None) is False else "primary or blank"
                cyp_np[npf] += 1
                cyp_np_dv[npf] += dv
        tdv = sum(code_dv.values()) or 1.0
        cdv = sum(cyp_ex_dv.values()) or 1.0
        allowed = sum(v for k, v in cyp_ex.items() if k in ALLOWED_EXCH)
        self.rows.append(dict(date=str(s), entries=len(fl), fundamentals=hfn, dup_tickers=dup,
                              codes=" ".join(f"{k}:{v}" for k, v in code_n.most_common(7)),
                              cyp_pass_ex_rule=sum(cyp_ex.values()), cyp_pass_allowed=allowed,
                              cyp_dv_share_removed_by_code=round(1 - sum(v for k, v in cyp_ex_dv.items() if k in ALLOWED_EXCH) / cdv, 3),
                              cyp_removed_codes=" ".join(f"{k}:{v}" for k, v in cyp_ex.most_common() if k not in ALLOWED_EXCH),
                              allowed_not_primary=cyp_np["not primary"]))
        self.log(f"  {s}: {len(fl):,} entries; codes {self.rows[-1]['codes']}; CYP passers before the exchange rule "
                 f"{sum(cyp_ex.values())}, after {allowed} ({_time.time() - self.t0:,.0f}s)")

    def on_end_of_algorithm(self):
        self.log("=" * 100)
        self.log(f"{VERSION}: {len(self.rows)} snapshots")
        D = pd.DataFrame(self.rows)
        if len(D):
            for line in D[["date", "entries", "fundamentals", "dup_tickers", "cyp_pass_ex_rule", "cyp_pass_allowed",
                           "cyp_dv_share_removed_by_code", "allowed_not_primary"]].to_string(index=False).split("\n"):
                self.log(line)
            self.log("Exchange codes (top 7 by securities) and the codes CYP's exchange rule removed among otherwise-eligible names:")
            for _, r in D.iterrows():
                self.log(f"  {r['date']}: {r['codes']} | removed: {r['cyp_removed_codes'] or '-'}")
        self.log(f"Errors: {len(self.errors)}. Total {_time.time() - self.t0:,.0f}s. No orders, nothing written.")
