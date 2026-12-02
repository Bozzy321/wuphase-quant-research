# WuPhase POLICY-001 daily harness (2026-12-02). ARM "PFD": post-FOMC drift in ZT/ZF/ZN (registration
# research/strategies/policy/post-fomc-drift/registration.md). ARM "DIV": US minus euro area 2-year gap change in 6E
# (policy-divergence-fx/registration.md). Contract chain, roll and order engine follow the XS-002 harness
# (research/strategies/combined/src/main2.py) and the DATAFIX roll rule. Calendar: fomc.py (federalreserve.gov).
from AlgorithmImports import *
import math
import traceback
from collections import deque, defaultdict, Counter
from datetime import datetime, date, timedelta

import numpy as np

import fomc
import polstats

ARM = "PFD"
CAPITAL = 1_000_000
START, END, STATS_FROM = (2009, 7, 1), (2026, 11, 30), date(2010, 1, 4)
ROLL_BDAYS = 5
A_VOL = 1.0 / 61.0
MIN_VOBS = 60
BUFFER = 0.10
NOTIONAL_CAP = 2.0
MARGIN_CAP = 0.40
COST_MULT = 1.0
PFD_SLEEVE_VOL, PFD_HOLD = 0.08, 50
DIV_VOL = 0.10
MKTS = ["ZT", "ZF", "ZN"] if ARM == "PFD" else ["6E"]
PHYS = set(["ZT", "ZF", "ZN"])
Q = [3, 6, 9, 12]


class WuPhasePolicy(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CAPITAL)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.errors, self.cnt = [], Counter()
        self.F, self.tk_of = {}, {}
        for tk in MKTS:
            f = self.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.RAW,
                                data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0)
            f.set_filter(0, 400)
            self.F[tk] = f
            self.tk_of[f.symbol] = tk
        self.set_security_initializer(self._init_sec)
        self.ust = self.add_data(USTreasuryYieldCurveRate, "USTYCR", Resolution.DAILY).symbol
        self.ecb = None
        if ARM == "DIV":
            self.ecb = self.add_data(ECBYieldCurve, ECB.YieldCurves.AAA_SPOT, Resolution.DAILY).symbol
        self.us2, self.ea2 = {}, {}               # observation date -> 2-year yield (percent)
        self.lag_us, self.lag_ea = Counter(), Counter()
        self.chain = defaultdict(list)
        self.cc, self.cc_prev = {}, {}
        self.sigc, self.px, self.last_bar = {}, {tk: deque(maxlen=300) for tk in MKTS}, {}
        self.var, self.nv = {}, Counter()
        self.held = {}
        self.updated = False
        self.events = sorted(set(date.fromisoformat(d) for d in fomc.SCHEDULED + fomc.REPLACEMENT))
        self.ev_done = set()
        self.sleeves, self.pending = [], []
        self.ev_log = []
        self.div_target, self.div_sig, self.lastmo = 0.0, [], None
        self.eq = []
        self.fees, self.tick, self.ctr, self.norders = 0.0, 0.0, 0.0, 0
        self.mr, self.notional = [], []
        self.schedule.on(self.date_rules.every_day(), self.time_rules.at(19, 0), self._decide)

    def _init_sec(self, sec):
        try:
            if sec.symbol.security_type == SecurityType.FUTURE:
                sec.set_slippage_model(TickSlip())
        except Exception:
            pass

    def _priced(self, sym):
        try:
            s = self.securities[sym]
            return bool(s.has_data) and float(s.price) != 0.0
        except Exception:
            return False

    def _m(self, sym):
        return float(self.securities[sym].symbol_properties.contract_multiplier)

    def _roll_date(self, tk, exp):
        if tk in PHYS:
            fnd = np.busday_offset(np.datetime64(f"{exp.year:04d}-{exp.month:02d}-01"), -1, roll="forward")
            return np.busday_offset(fnd, -ROLL_BDAYS, roll="backward")
        return np.busday_offset(np.datetime64(exp.date()), -ROLL_BDAYS, roll="backward")

    def _target(self, tk, today):
        best = None
        for sym, exp in self.chain[tk]:
            if exp.month not in Q or self._roll_date(tk, exp) <= today:
                continue
            if best is None or exp < best[1]:
                best = (sym, exp)
        return best

    def _sd(self, tk):
        v = self.var.get(tk)
        return math.sqrt(v) if (v and v > 0 and self.nv[tk] >= MIN_VOBS) else None

    # ---------- data ----------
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

    def _yield(self, data, sym, attrs, store, lag):
        if sym is None or not data.contains_key(sym):
            return
        y = data[sym]
        for a in attrs:
            v = getattr(y, a, None)
            if v is not None:
                try:
                    v = float(v)
                except Exception:
                    continue
                if v == v and v != 0.0:
                    d = y.time.date()
                    store[d] = v
                    lag[(self.time.date() - d).days] += 1
                    return
        if self.cnt["attr_miss"] == 0:
            self.errors.append("no yield attribute; fields: " + ",".join(m for m in dir(y) if not m.startswith("_"))[:600])
        self.cnt["attr_miss"] += 1

    def on_data(self, data):
        try:
            self._yield(data, self.ust, ("two_year", "twoyear"), self.us2, self.lag_us)
            self._yield(data, self.ecb, ("two_year", "twoyear", "year_2"), self.ea2, self.lag_ea)
            for kv in data.future_chains:
                tk = self.tk_of.get(kv.key)
                if tk is None:
                    continue
                self.chain[tk] = [(c.symbol, c.expiry) for c in kv.value]
                for c in kv.value:
                    s = c.symbol
                    if data.bars.contains_key(s):
                        b = data.bars[s]
                        old = self.cc.get(s)
                        if old is None or old[1] != b.end_time:
                            self.cc_prev[s] = old
                            self.cc[s] = (float(b.close), b.end_time)
            tnp = np.datetime64(self.time.date())
            for tk in MKTS:
                k = self.sigc.get(tk)
                if k is not None and data.bars.contains_key(k) and k in self.cc:
                    c_now, t_now = self.cc[k]
                    if self.last_bar.get(tk) != t_now:
                        P = self.px[tk]
                        if not P:
                            self.last_bar[tk] = t_now
                            self._upd(tk, c_now)
                        elif self.cc_prev.get(k) is not None:
                            self.last_bar[tk] = t_now
                            self._upd(tk, P[-1] + (c_now - self.cc_prev[k][0]))
                tg = self._target(tk, tnp)
                if tg is not None and (data.bars.contains_key(tg[0]) or k is None):
                    self.sigc[tk] = tg[0]
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def _upd(self, tk, c):
        P = self.px[tk]
        if P:
            r = (c - P[-1]) * self._m(self.F[tk].symbol)
            v = self.var.get(tk)
            self.var[tk] = r * r if v is None else (1 - A_VOL) * v + A_VOL * r * r
            self.nv[tk] += 1
        P.append(c)
        self.updated = True

    # ---------- signals ----------
    def _pfd_events(self, today):
        ds = sorted(self.us2)
        for e in self.events:
            if e in self.ev_done or e > today or e < date(*START):
                continue
            after = [d for d in ds if d >= e]
            if not after:
                continue
            d1 = after[0]
            before = [d for d in ds if d < d1]
            self.ev_done.add(e)
            if not before or (d1 - e).days > 5:
                self.cnt["ev_missing"] += 1
                continue
            dy = self.us2[d1] - self.us2[before[-1]]
            s = 0 if abs(dy) < 1e-9 else (-1 if dy > 0 else 1)
            lvl = {tk: (self.px[tk][-1] if self.px[tk] else None) for tk in MKTS}
            self.ev_log.append(dict(e=e, d1=d1, open=today, dy=dy, s=s, lvl=lvl, sd={tk: self._sd(tk) for tk in MKTS}))
            self.cnt["ev_lag_%d" % (today - e).days] += 1
            if s != 0:
                self.sleeves.append(dict(s=s, age=0, i=len(self.ev_log) - 1))
            else:
                self.cnt["ev_zero"] += 1

    def _div_signal(self, today):
        first = date(today.year, today.month, 1)
        m1_end = first - timedelta(days=1)
        m2_end = date(m1_end.year, m1_end.month, 1) - timedelta(days=1)

        def gap(asof):
            du = [d for d in self.us2 if d <= asof and (asof - d).days <= 7]
            de = [d for d in self.ea2 if d <= asof and (asof - d).days <= 7]
            if not du or not de:
                return None
            return self.us2[max(du)] - self.ea2[max(de)]
        g1, g2 = gap(m1_end), gap(m2_end)
        if g1 is None or g2 is None:
            self.cnt["div_missing"] += 1
            return None
        dg = g1 - g2
        self.div_sig.append((today, dg))
        return 0 if abs(dg) < 1e-9 else (-1 if dg > 0 else 1)

    # ---------- decision ----------
    def _decide(self):
        if not self.updated:
            return
        self.updated = False
        try:
            self._decide_inner()
        except Exception:
            self.errors.append(traceback.format_exc()[-500:])

    def _decide_inner(self):
        today = self.time.date()
        tnp = np.datetime64(today)
        tpv = float(self.portfolio.total_portfolio_value)
        mu = float(self.portfolio.total_margin_used)
        self.eq.append((today, tpv, self.fees, self.tick))
        mo = (today.year, today.month)
        mday = mo != self.lastmo
        self.lastmo = mo
        if today >= STATS_FROM and tpv > 0:
            self.mr.append(mu / tpv)
        tgt_sym = {}
        for tk in MKTS:
            tg = self._target(tk, tnp)
            tgt_sym[tk] = tg[0] if tg else None
            hs = self.held.get(tk)
            if hs is None:
                continue
            q = float(self.portfolio[hs].quantity)
            if q == 0:
                self.held.pop(tk, None)
                continue
            if tgt_sym[tk] is not None and tgt_sym[tk] != hs:
                if self._priced(tgt_sym[tk]) and self._priced(hs):
                    self._order(hs, -q, f"roll out {tk}")
                    self._order(tgt_sym[tk], q, f"roll in {tk}")
                    self.held[tk] = tgt_sym[tk]
                    self.cnt["rolls"] += 1
                elif self._roll_date(tk, hs.id.date) <= tnp:
                    if self._priced(hs):
                        self._order(hs, -q, f"forced flat {tk}")
                    self.held.pop(tk, None)
                    self.cnt["forced_flat"] += 1
        want = {}
        if ARM == "PFD":
            for sl in self.sleeves:
                sl["age"] += 1
            for sl in [x for x in self.sleeves if x["age"] >= PFD_HOLD]:
                self._close_event(sl)
            self.sleeves = [x for x in self.sleeves if x["age"] < PFD_HOLD]
            self._pfd_events(today)
            net = sum(x["s"] for x in self.sleeves)
            self.cnt["sleeve_days_%d" % len(self.sleeves)] += 1
            for tk in MKTS:
                sd = self._sd(tk)
                want[tk] = net * PFD_SLEEVE_VOL / len(MKTS) * tpv / math.sqrt(252.0) / sd if sd else 0.0
            freeze = False
        else:
            freeze = not mday
            if mday:
                s = self._div_signal(today)
                sd = self._sd("6E")
                self.div_target = (s * DIV_VOL * tpv / math.sqrt(252.0) / sd) if (s is not None and sd) else 0.0
            want["6E"] = self.div_target
        if freeze:
            return
        f, hn, tn = 1.0, 0.0, 0.0
        for tk in MKTS:
            sym = tgt_sym.get(tk)
            if sym is None or not self._priced(sym):
                continue
            pn = abs(float(self.securities[sym].price)) * self._m(sym)
            if pn > 0 and abs(want[tk]) * pn > NOTIONAL_CAP * tpv:
                want[tk] = math.copysign(NOTIONAL_CAP * tpv / pn, want[tk])
                self.cnt["notional_cap"] += 1
            tn += abs(want[tk]) * pn
            hs = self.held.get(tk)
            if hs is not None:
                hn += abs(float(self.portfolio[hs].quantity)) * abs(float(self.securities[hs].price)) * self._m(hs)
        if mu > 0 and hn > 0 and mu * tn / hn > MARGIN_CAP * tpv:
            f = MARGIN_CAP * tpv / (mu * tn / hn)
            self.cnt["margin_scale"] += 1
        if today >= STATS_FROM and tpv > 0:
            self.notional.append(tn * f / tpv)
        for tk in MKTS:
            sym = tgt_sym.get(tk)
            if sym is None or not self._priced(sym):
                continue
            hs = self.held.get(tk)
            if hs is not None and hs != sym:
                continue                       # waiting for a priced roll
            n = want.get(tk, 0.0) * f
            cur = float(self.portfolio[sym].quantity)
            w = float(round(n))
            if w == cur:
                continue
            if abs(n - cur) > max(BUFFER * abs(n), 0.5) or np.sign(w) != np.sign(cur) or ARM == "DIV":
                self._order(sym, w - cur, f"{ARM} {tk}")
                if w != 0:
                    self.held[tk] = sym
                else:
                    self.held.pop(tk, None)

    def _close_event(self, sl):
        x = self.ev_log[sl["i"]]
        r = 0.0
        k = 0
        for tk in MKTS:
            a, sd = x["lvl"].get(tk), x["sd"].get(tk)
            if a is not None and sd and self.px[tk]:
                r += sl["s"] * (self.px[tk][-1] - a) * self._m(self.F[tk].symbol) / sd
                k += 1
        x["ret_sd"] = r / k if k else None

    def _order(self, sym, q, tag):
        if q == 0:
            return
        self.market_order(sym, q, tag=tag)
        self.norders += 1

    # ---------- report ----------
    def on_end_of_algorithm(self):
        try:
            extra = [f"A arm {ARM}; capital {CAPITAL:,}; errors {len(self.errors)}; invalid {self.cnt['invalid']}; "
                     f"final {float(self.portfolio.total_portfolio_value):,.0f}",
                     "A margin/equity mean %.1f%% p95 %.1f%% max %.1f%%; gross notional/equity mean %.2f p95 %.2f max %.2f" % (
                         100 * np.mean(self.mr) if self.mr else 0, 100 * np.percentile(self.mr, 95) if self.mr else 0,
                         100 * max(self.mr) if self.mr else 0, np.mean(self.notional) if self.notional else 0,
                         np.percentile(self.notional, 95) if self.notional else 0, max(self.notional) if self.notional else 0),
                     "A counts " + ", ".join(f"{k} {v}" for k, v in sorted(self.cnt.items())),
                     "A yield arrival lag days US " + str(dict(self.lag_us.most_common(4))) + " EA " + str(dict(self.lag_ea.most_common(4)))]
            if ARM == "PFD":
                for name, a, b in polstats.PERIODS:
                    ev = [x for x in self.ev_log if a <= x["e"] <= b and x.get("ret_sd") is not None and x["s"] != 0]
                    if ev:
                        hit = sum(1 for x in ev if x["ret_sd"] > 0) / len(ev)
                        up = [x["ret_sd"] for x in ev if x["s"] < 0]
                        dn = [x["ret_sd"] for x in ev if x["s"] > 0]
                        extra.append(f"E {name} events {len(ev)} hit {100 * hit:.0f}% mean signed move {np.mean([x['ret_sd'] for x in ev]):+.2f} sd "
                                     f"(yield-up events {len(up)} {np.mean(up) if up else 0:+.2f}; yield-down {len(dn)} {np.mean(dn) if dn else 0:+.2f})")
                extra.append("E events " + " ".join(f"{x['e'].strftime('%y%m%d')}:{100 * x['dy']:+.0f}bp:{(x['open'] - x['e']).days}d:"
                                                     f"{x['ret_sd'] if x.get('ret_sd') is not None else float('nan'):+.1f}" for x in self.ev_log))
            else:
                extra.append("S monthly gap change bp " + " ".join(f"{d.strftime('%y%m')}:{100 * g:+.0f}" for d, g in self.div_sig))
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
