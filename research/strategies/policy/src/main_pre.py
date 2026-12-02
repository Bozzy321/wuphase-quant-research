# WuPhase POLICY-001 POL-PRE (2026-12-02): pre-FOMC announcement drift in ES and NQ (registration
# research/strategies/policy/pre-fomc-drift/registration.md). Minute bars, regular trading hours. Long from 15:58 New
# York on the session before each scheduled decision day to 5 minutes before the statement (fomc.py release times).
# Mapped front contract of QC's continuous future (open interest mapping; DI-001: clean for equity index futures);
# micros MES and MNQ carry the remainder from 2019-07-01. Close to close (15:58 to 15:58) recorded for comparison only.
from AlgorithmImports import *
import math
import traceback
from collections import Counter
from datetime import date, timedelta

import numpy as np

import fomc
import polstats

CAPITAL = 1_000_000
START, END, STATS_FROM = (2009, 10, 1), (2026, 11, 30), date(2010, 1, 4)
A_VOL = 1.0 / 61.0
MIN_VOBS = 60
EVENT_VOL = 0.005          # per index, daily volatility as a share of equity
NOTIONAL_CAP = 2.0
MICRO_FROM = date(2019, 7, 1)
COST_MULT = 1.0
IDX = {"ES": "MES", "NQ": "MNQ"}


class WuPhasePre(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CAPITAL)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.errors, self.cnt = [], Counter()
        self.F = {}
        for tk in list(IDX) + list(IDX.values()):
            f = self.add_future(tk, Resolution.MINUTE, data_normalization_mode=DataNormalizationMode.RAW,
                                data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0,
                                extended_market_hours=False)
            f.set_filter(0, 100)
            self.F[tk] = f
        self.set_security_initializer(self._init_sec)
        ev = sorted(date.fromisoformat(d) for d in fomc.SCHEDULED if d >= "2009-10-01")
        self.ev = {d: fomc.release_hhmm(d.isoformat()) for d in ev}
        self.last = {}                    # tk -> (mapped symbol, price) at the previous 15:58
        self.var, self.nv = {}, Counter()
        self.open_ev = None
        self.ev_log = []
        self.eq = []
        self.fees, self.tick, self.ctr, self.norders = 0.0, 0.0, 0.0, 0
        self.notional = []
        self.schedule.on(self.date_rules.every_day(self.F["ES"].symbol), self.time_rules.at(15, 58), self._at_close)
        self.schedule.on(self.date_rules.every_day(self.F["ES"].symbol), self.time_rules.at(12, 25), lambda: self._exit((12, 30)))
        self.schedule.on(self.date_rules.every_day(self.F["ES"].symbol), self.time_rules.at(13, 55), lambda: self._exit(None))
        self.schedule.on(self.date_rules.every_day(self.F["ES"].symbol), self.time_rules.at(16, 5), self._mark)

    def _init_sec(self, sec):
        try:
            if sec.symbol.security_type == SecurityType.FUTURE:
                sec.set_slippage_model(TickSlip())
        except Exception:
            pass

    def _m(self, sym):
        return float(self.securities[sym].symbol_properties.contract_multiplier)

    def _px(self, tk):
        try:
            sym = self.F[tk].mapped
            if sym is None:
                return None, None
            s = self.securities[sym]
            p = float(s.price)
            if not s.has_data or p <= 0:
                return sym, None
            return sym, p
        except Exception:
            return None, None

    def on_order_event(self, oe):
        if oe.status == OrderStatus.INVALID:
            self.cnt["invalid"] += 1
        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:
            return
        try:
            sym, q = oe.symbol, abs(float(oe.fill_quantity))
            self.fees += float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
            self.ctr += q
            self.tick += COST_MULT * float(self.securities[sym].symbol_properties.minimum_price_variation) * self._m(sym) * q
        except Exception:
            self.errors.append(traceback.format_exc()[-300:])

    def _next_weekday(self, d):
        d = d + timedelta(days=1)
        while d.weekday() >= 5:
            d += timedelta(days=1)
        return d

    def _at_close(self):
        try:
            today = self.time.date()
            px = {}
            for tk in IDX:
                sym, p = self._px(tk)
                px[tk] = (sym, p)
                old = self.last.get(tk)
                if p is not None and old is not None and old[0] == sym and old[1] > 0:
                    r = p / old[1] - 1.0
                    v = self.var.get(tk)
                    self.var[tk] = r * r if v is None else (1 - A_VOL) * v + A_VOL * r * r
                    self.nv[tk] += 1
                if p is not None:
                    self.last[tk] = (sym, p)
            x = self.open_ev
            if x is not None and x["e"] == today and "c2c" not in x:
                x["c2c"] = {tk: (px[tk][1] / x["p0"][tk] - 1.0) if (px[tk][1] and x["p0"].get(tk)) else None for tk in IDX}
            if self.open_ev is not None:
                return
            e = self._next_weekday(today)
            if e not in self.ev:
                return
            self._enter(e, px)
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def _enter(self, e, px):
        tpv = float(self.portfolio.total_portfolio_value)
        x = dict(e=e, t0=self.time, tpv0=tpv, fee0=self.fees, tick0=self.tick, p0={}, q={}, notional=0.0)
        for tk, mk in IDX.items():
            sym, p = px[tk]
            v = self.var.get(tk)
            if sym is None or p is None or not v or self.nv[tk] < MIN_VOBS:
                self.cnt["skip_" + tk] += 1
                continue
            mult = self._m(sym)
            notion = min(EVENT_VOL * tpv / math.sqrt(v), NOTIONAL_CAP * tpv)
            qf = notion / (p * mult)
            msym, mp = self._px(mk)
            if self.time.date() >= MICRO_FROM and msym is not None and mp is not None:
                big = int(qf)
                small = int(round((qf - big) * mult / self._m(msym)))
            else:
                big, small = int(round(qf)), 0
            x["p0"][tk] = p
            if big:
                self.market_order(sym, big, tag=f"PRE in {tk}")
                self.norders += 1
                x["q"][sym] = big
            if small:
                self.market_order(msym, small, tag=f"PRE in {mk}")
                self.norders += 1
                x["q"][msym] = small
            x["notional"] += big * p * mult + (small * mp * self._m(msym) if small else 0.0)
            if big == 0 and small == 0:
                self.cnt["round_zero_" + tk] += 1
        x["notional"] /= tpv if tpv > 0 else 1.0
        self.open_ev = x
        self.cnt["entries"] += 1

    def _exit(self, rel):
        try:
            x = self.open_ev
            if x is None or x["e"] != self.time.date():
                return
            r = self.ev[x["e"]]
            if (rel == (12, 30)) != (r == (12, 30)):
                return
            x["p1"] = {}
            for tk in IDX:
                sym, p = self._px(tk)
                x["p1"][tk] = p
            for sym, q in x["q"].items():
                cur = float(self.portfolio[sym].quantity)
                if cur != 0:
                    self.market_order(sym, -cur, tag="PRE out")
                    self.norders += 1
            x["t1"] = self.time
            self.ev_log.append(x)
            self.open_ev = None
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def _mark(self):
        try:
            today = self.time.date()
            tpv = float(self.portfolio.total_portfolio_value)
            self.eq.append((today, tpv, self.fees, self.tick))
            if self.ev_log and self.ev_log[-1]["e"] == today and "tpv1" not in self.ev_log[-1]:
                x = self.ev_log[-1]
                x["tpv1"], x["fee1"], x["tick1"] = tpv, self.fees, self.tick
            if self.open_ev is not None and self.open_ev["e"] < today:
                for sym in list(self.open_ev["q"]):
                    cur = float(self.portfolio[sym].quantity)
                    if cur != 0:
                        self.market_order(sym, -cur, tag="PRE stale out")
                self.cnt["stale_exit"] += 1
                self.open_ev = None
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def on_end_of_algorithm(self):
        try:
            extra = [f"A arm PRE; capital {CAPITAL:,}; errors {len(self.errors)}; invalid {self.cnt['invalid']}; "
                     f"final {float(self.portfolio.total_portfolio_value):,.0f}",
                     "A counts " + ", ".join(f"{k} {v}" for k, v in sorted(self.cnt.items()))]
            ev = [x for x in self.ev_log if "tpv1" in x and x["e"] >= STATS_FROM]
            for name, a, b in polstats.PERIODS + [("all", date(2010, 1, 1), date(2026, 12, 31))]:
                E = [x for x in ev if a <= x["e"] <= b]
                if not E:
                    continue
                pnl = [x["tpv1"] - x["tpv0"] for x in E]
                cost = [(x["fee1"] - x["fee0"]) + (x["tick1"] - x["tick0"]) for x in E]
                line = f"E {name} events {len(E)} net P&L {sum(pnl) / 1e3:+,.1f}k (mean {np.mean(pnl):+,.0f}, hit {100 * np.mean([p > 0 for p in pnl]):.0f}%) costs {sum(cost) / 1e3:,.1f}k; notional/equity mean {np.mean([x['notional'] for x in E]):.2f}"
                for tk in IDX:
                    w = [x["p1"][tk] / x["p0"][tk] - 1.0 for x in E if x["p1"].get(tk) and x["p0"].get(tk)]
                    c = [x["c2c"][tk] for x in E if x.get("c2c") and x["c2c"].get(tk) is not None]
                    if w:
                        line += f"; {tk} window mean {1e4 * np.mean(w):+.1f}bp (t {np.mean(w) / (np.std(w, ddof=1) / math.sqrt(len(w))):+.2f}, hit {100 * np.mean([y > 0 for y in w]):.0f}%)"
                    if c:
                        line += f" close-to-close {1e4 * np.mean(c):+.1f}bp (t {np.mean(c) / (np.std(c, ddof=1) / math.sqrt(len(c))):+.2f})"
                extra.append(line)
            extra.append("E events " + " ".join(f"{x['e'].strftime('%y%m%d')}:{(x['tpv1'] - x['tpv0']) / 1e3:+.1f}k" for x in ev))
            for e in self.errors[:5]:
                extra.append("ERR " + e.replace("\n", " | ")[:400])
            L = polstats.report(self.eq, STATS_FROM, self.ctr, self.norders, extra)
            for line in L:
                for i in range(0, len(line), 3000):
                    self.log(line[i:i + 3000])
            st = polstats._stats([r for r in self.eq if r[0] >= STATS_FROM])
            if st:
                self.set_runtime_statistic("POL net CAGR", f"{100 * st['cagr']:.2f}%")
                self.set_runtime_statistic("POL net Sharpe", f"{st['sharpe']:.2f}")
                self.set_runtime_statistic("POL maxDD", f"{100 * st['mdd']:.1f}%")
            self.set_runtime_statistic("POL errors", str(len(self.errors)))
        except Exception:
            self.log("END ERR " + traceback.format_exc()[-600:].replace("\n", " | "))


class TickSlip:
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation) * COST_MULT
        except Exception:
            return 0.0
