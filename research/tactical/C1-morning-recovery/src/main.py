# C1 morning recovery: one native LEAN test at USD 1,000,000 (registration.md, committed 6ce68b6 before this code).
# Arms by cfg.py: A long PB/LR, B short mirrors, C random-day long placebo; COSTK scales fees and slippage ticks.
# Minute data, regular hours only, continuous futures (BACKWARDS_PANAMA_CANAL, OPEN_INTEREST per amendment 1). Signals from daily
# regular-hours bars of the standard contract built from the continuous minute feed (history refetched after rolls).
# Trades the mapped contract (standard or CE-002 micro). Results reported as runtime statistics (tables only).
from AlgorithmImports import *
import numpy as np, math, traceback
from collections import defaultdict, deque
from cfg import ARM, COSTK, START, END

MK = ["ES", "NQ", "NKD", "ZN", "ZB", "6E", "6J", "GC", "CL", "ZC"]
MIC = {"ES": "MES", "NQ": "MNQ", "6E": "M6E", "6J": "MJY", "GC": "MGC", "CL": "MCL"}
MSTART = {"MES": datetime(2019, 5, 1), "MNQ": datetime(2019, 5, 1), "M6E": datetime(2009, 3, 1), "MJY": datetime(2010, 12, 1),
          "MGC": datetime(2010, 10, 1), "MCL": datetime(2021, 7, 1)}
CAP, RISK, RCAP, WIN = 1_000_000, 5000.0, 0.025, 400


class TickSlip:
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation) * COSTK
        except Exception:
            return 0.0


class MultFee:
    def __init__(self):
        self.base = InteractiveBrokersFeeModel()

    def get_order_fee(self, parameters):
        f = self.base.get_order_fee(parameters)
        return OrderFee(CashAmount(float(f.value.amount) * COSTK, f.value.currency))


class Init(BrokerageModelSecurityInitializer):
    def __init__(self, bm, seeder):
        super().__init__(bm, seeder)

    def initialize(self, security):
        super().initialize(security)
        if security.type == SecurityType.FUTURE:
            security.set_slippage_model(TickSlip())
            security.set_fee_model(MultFee())


def onset(c):
    return c & ~np.r_[False, c[:-1]]


def refr(ev, k=10):
    out = np.zeros(len(ev), bool); last = -10 ** 9
    for i in np.flatnonzero(ev):
        if i - last >= k:
            out[i] = True; last = i
    return out


def signals(O, H, L, C):
    """ENTRY-001 PB and LR (both directions) for the last bar; returns dict and sd, T12 at the last bar."""
    n = len(C)
    dC = np.r_[np.nan, np.diff(C)]
    sd = np.empty(n); acc = np.nan
    for i in range(n):
        x = dC[i]
        if np.isnan(x):
            sd[i] = np.nan; continue
        acc = x * x if np.isnan(acc) else acc + (x * x - acc) / 61.0
        sd[i] = math.sqrt(acc)
    sd = np.where(sd > 0, sd, np.nan)
    r = dC / np.r_[np.nan, sd[:-1]]
    Cp = np.r_[np.nan, C[:-1]]
    TR = np.maximum(H, np.where(np.isnan(Cp), H, Cp)) - np.minimum(L, np.where(np.isnan(Cp), L, Cp))
    def lag(a, k):
        return np.r_[[np.nan] * k, a[:-k]]
    T12 = np.sign(C - lag(C, 252)); T60b = np.sign(lag(C, 5) - lag(C, 65))
    A20 = np.convolve(TR, np.ones(20) / 20, mode="full")[:n]; A20[:19] = np.nan
    r3 = np.convolve(np.nan_to_num(r), np.ones(3), mode="full")[:n]; r3[:3] = np.nan
    tr3 = np.array([np.max(TR[max(0, i - 2):i + 1]) for i in range(n)])
    a20b = lag(A20, 3)
    out = {}
    with np.errstate(invalid="ignore"):
        for d in (1, -1):
            c = (T12 == d) & (T60b == d) & (d * (C - lag(C, 5)) / sd <= -2)
            out[("PB", d)] = refr(onset(np.nan_to_num(c, nan=0).astype(bool)))[-1]
            s_ = onset(np.nan_to_num((-d * r3 >= 3) & (tr3 >= 2 * a20b), nan=0).astype(bool))
            e_ = np.zeros(n, bool)
            for s in np.flatnonzero(s_):
                for t in range(s + 1, min(s + 6, n)):
                    if d * (C[t] - C[t - 1]) > 0:
                        e_[t] = True; break
            out[("LR", d)] = refr(e_)[-1]
    return out, sd[-1], T12[-1]


class C1MorningRecovery(QCAlgorithm):
    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CAP)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.set_security_initializer(Init(self.brokerage_model, FuncSecuritySeeder(self.get_last_known_prices)))
        self.F, self.M, self.tk_of = {}, {}, {}
        for tk in MK:
            f = self.add_future(tk, Resolution.MINUTE, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                                data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0, extended_market_hours=False)
            f.set_filter(0, 182)
            self.F[tk] = f; self.tk_of[f.symbol] = tk
            if tk in MIC:
                m = self.add_future(MIC[tk], Resolution.MINUTE, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                                    data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0, extended_market_hours=False)
                m.set_filter(0, 182)
                self.M[tk] = m
        self.win = {tk: None for tk in MK}
        self.refetch = {tk: True for tk in MK}
        self.agg = {}
        self.pend = {}
        self.adays = {tk: deque(maxlen=10) for tk in MK}
        self.sess = defaultdict(int)
        self.rng = np.random.default_rng(20261201)
        self.trd, self.done = {}, []
        self.bysym = {}
        self.lastbar = {}
        self.dbg = []
        self.cnt = defaultdict(int)
        self.err = []
        self.maxmar = 0.0
        self.monthly = defaultdict(float)
        for tk in MK:
            s = self.F[tk].symbol
            self.schedule.on(self.date_rules.every_day(s), self.time_rules.after_market_open(s, 1), lambda tk=tk: self._enter(tk))
            self.schedule.on(self.date_rules.every_day(s), self.time_rules.before_market_close(s, 1), lambda tk=tk: self._flat(tk, "close"))
        self.schedule.on(self.date_rules.every_day(), self.time_rules.at(18, 0), self._decide)

    # ---------- daily bars ----------
    def _hist(self, tk):
        h = self.history(self.F[tk].symbol, WIN, Resolution.DAILY)
        if h is None or len(h) == 0:
            return None
        h = h.reset_index()
        g = h.groupby("time")[["open", "high", "low", "close"]].last().astype(float).dropna()
        d = [t.date() for t in g.index]
        return dict(d=deque(d, maxlen=WIN), O=deque(g.open.values, maxlen=WIN), H=deque(g.high.values, maxlen=WIN),
                    L=deque(g.low.values, maxlen=WIN), C=deque(g.close.values, maxlen=WIN))

    def on_data(self, data):
        try:
            for s, e in data.symbol_changed_events.items():
                tk = self.tk_of.get(s)
                if tk:
                    self.refetch[tk] = True
            for b in data.bars.values():
                self.lastbar[b.symbol] = self.time
            for tk, f in self.F.items():
                b = data.bars.get(f.symbol)
                if b is None:
                    continue
                dt = self.securities[f.symbol].local_time.date()
                a = self.agg.get(tk)
                if a is None or a[0] != dt:
                    self.agg[tk] = [dt, b.open, b.high, b.low, b.close]
                else:
                    a[2] = max(a[2], b.high); a[3] = min(a[3], b.low); a[4] = b.close
            for tk, x in list(self.trd.items()):
                sec = self.securities[x["sym"]]
                b = data.bars.get(x["sym"])
                if b is None or x["ep"] is None:
                    continue
                lt = sec.local_time
                if lt <= x["xt"]:
                    x["hi"] = max(x["hi"], b.high); x["lo"] = min(x["lo"], b.low)
                    if not x["stopped"]:
                        x["mfe"] = max(x["mfe"], (b.high - x["ep"]) * x["s"] if x["s"] > 0 else (x["ep"] - b.low))
                        x["mae"] = min(x["mae"], (b.low - x["ep"]) if x["s"] > 0 else (x["ep"] - b.high))
                    x["pxx"] = b.close
                x["last"] = b.close
                if lt >= x["xt"] and not x["exited"]:
                    self._flat(tk, "time")
            tm = self.portfolio.total_margin_used / max(self.portfolio.total_portfolio_value, 1.0)
            if tm > self.maxmar:
                self.maxmar = tm
        except Exception:
            self.err.append(traceback.format_exc()[-300:])

    def _decide(self):
        try:
            self._sweep()
            if self.time.weekday() >= 5:
                return
            for tk in MK:
                a = self.agg.get(tk)
                if a is None or a[0] != self.time.date():
                    continue
                w = self.win[tk]
                if self.refetch[tk] or w is None:
                    w = self._hist(tk); self.win[tk] = w; self.refetch[tk] = False; self.cnt["refetch"] += 1
                    if w is None:
                        continue
                    if w["d"][-1] != a[0]:
                        w["d"].append(a[0]); w["O"].append(a[1]); w["H"].append(a[2]); w["L"].append(a[3]); w["C"].append(a[4])
                elif w["d"][-1] != a[0]:
                    w["d"].append(a[0]); w["O"].append(a[1]); w["H"].append(a[2]); w["L"].append(a[3]); w["C"].append(a[4])
                self.sess[tk] += 1
                if len(w["C"]) < 300:
                    continue
                sig, sd, t12 = signals(np.array(w["O"]), np.array(w["H"]), np.array(w["L"]), np.array(w["C"]))
                if not (sd == sd and sd > 0):
                    continue
                along = sig[("PB", 1)] or sig[("LR", 1)]
                u = self.rng.random()
                if along:
                    self.adays[tk].append(self.sess[tk])
                if ARM == "A" and along:
                    self.pend[tk] = (1, sd, "PB" if sig[("PB", 1)] else "LR")
                elif ARM == "B" and (sig[("PB", -1)] or sig[("LR", -1)]):
                    self.pend[tk] = (-1, sd, "PB" if sig[("PB", -1)] else "LR")
                elif ARM == "C" and (not along) and t12 > 0 and not any(self.sess[tk] - z <= 5 for z in self.adays[tk]) and u < 0.03:
                    self.pend[tk] = (1, sd, "RD")
                if tk in self.pend:
                    self.cnt[f"sig_{self.pend[tk][2]}"] += 1
        except Exception:
            self.err.append(traceback.format_exc()[-300:])

    # ---------- trading ----------
    def _enter(self, tk):
        try:
            p = self.pend.pop(tk, None)
            if p is None or tk in self.trd:
                return
            s, sd, kind = p
            f = self.F[tk]; sym = f.mapped
            if sym is None or not self.securities.contains_key(sym):
                self.cnt["no_contract"] += 1; return
            mult = float(self.securities[sym].symbol_properties.contract_multiplier)
            n = int(math.floor(RISK / (sd * mult)))
            use = sym
            if n < 2 and tk in self.M:
                m = self.M[tk]; ms = m.mapped
                if ms is not None and self.securities.contains_key(ms) and self.time >= MSTART[MIC[tk]] and float(self.securities[ms].price) > 0:
                    mm = float(self.securities[ms].symbol_properties.contract_multiplier)
                    nm = int(math.floor(RISK / (sd * mm)))
                    if nm >= 1:
                        use, n, mult = ms, nm, mm
            if n < 1:
                self.cnt["skip_size"] += 1; return
            if float(self.securities[use].price) <= 0:
                self.cnt["no_price"] += 1; return
            ld = self.securities[use].get_last_data()
            if ld is None or (self.securities[use].local_time - ld.end_time).total_seconds() > 600:
                self.cnt["stale"] += 1; return
            openrisk = sum(x["q"] * x["mult"] * x["sd"] for x in self.trd.values() if not x["exited"])
            if openrisk + n * mult * sd > RCAP * self.portfolio.total_portfolio_value:
                self.cnt["skip_risk"] += 1; return
            lt = self.securities[use].local_time
            op = lt - timedelta(minutes=1)
            first_end = (op.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1))
            xt = first_end + timedelta(hours=3)
            self.bysym[use] = tk
            self.trd[tk] = dict(op=op, tk=tk, sym=use, s=s, q=n, mult=mult, sd=sd, kind=kind, xt=xt, d0=self.time, ep=None, emid=None,
                               hi=-1e18, lo=1e18, mfe=0.0, mae=0.0, pxx=None, last=None, stopped=False, exited=False, stop=None,
                               fees=0.0, exec=0.0, cash=0.0, xmid=None, micro=use != sym)
            self.market_order(use, s * n, tag=f"entry {kind}")
            self.cnt["entries"] += 1
        except Exception:
            self.err.append(traceback.format_exc()[-300:])

    def _flat(self, tk, why):
        x = self.trd.get(tk)
        if x is None or x["exited"]:
            return
        try:
            self.transactions.cancel_open_orders(x["sym"])
            q = self.portfolio[x["sym"]].quantity
            x["exited"] = True; x["why"] = "stop" if x["stopped"] else why
            if q != 0:
                self.market_order(x["sym"], -q, tag=f"exit {why}")
            if why == "close" or x["stopped"]:
                pass
        except Exception:
            self.err.append(traceback.format_exc()[-300:])

    def on_order_event(self, oe):
        try:
            if oe.status not in (OrderStatus.FILLED, OrderStatus.PARTIALLY_FILLED) or oe.fill_quantity == 0:
                return
            tk = self.bysym.get(oe.symbol)
            if len(self.dbg) < 40:
                self.dbg.append(f"{self.time:%m%d%H%M} {oe.symbol.value} {tk} q{oe.fill_quantity:+.0f} p{oe.fill_price} id{oe.order_id} x{'Y' if (tk and tk in self.trd) else 'N'}")
            x = self.trd.get(tk) if tk else None
            if x is None:
                return
            sec = self.securities[oe.symbol]
            q, px = float(oe.fill_quantity), float(oe.fill_price)
            fee = float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
            bid, ask = float(sec.bid_price), float(sec.ask_price)
            mid = (bid + ask) / 2 if bid > 0 and ask > 0 and ask >= bid else px
            x["fees"] += fee; x["cash"] += -q * px * x["mult"]
            x["exec"] += (px - mid) * q * x["mult"]
            x["slip"] = x.get("slip", 0.0) + COSTK * float(sec.symbol_properties.minimum_price_variation) * abs(q) * x["mult"]
            if x["ep"] is None:
                x["delay"] = (sec.local_time - x["op"]).total_seconds() / 60.0
                x["ep"], x["emid"] = px, mid
                sp = px - x["s"] * x["sd"]
                st = self.stop_market_order(x["sym"], -x["s"] * x["q"], sp, tag="stop")
                x["stop"] = st
            else:
                if x["stop"] is not None and oe.order_id == x["stop"].order_id:
                    x["stopped"] = True
                    if not x["exited"]:
                        x["exited"] = True; x["why"] = "stop"
                        self.transactions.cancel_open_orders(x["sym"])
                x["xmid"] = mid
                if self.portfolio[x["sym"]].quantity == 0:
                    x["closed_at"] = self.time
        except Exception:
            self.err.append(traceback.format_exc()[-300:])

    def _finalize(self, x):
        pnl = x["cash"] - x["fees"]
        gross = pnl + x["fees"] + x["exec"]
        sdv = x["sd"]
        rec = dict(d0=x["d0"], s=x["s"], kind=x["kind"], tk=x["tk"], pnl=pnl, gross=gross, fees=x["fees"], exec=x["exec"],
                   mfe=x["mfe"] / sdv, mae=x["mae"] / sdv, sd=sdv, why=x.get("why", "?"), micro=x["micro"], q=x["q"], mult=x["mult"],
                   notional=abs(x["q"]) * x["mult"] * (x["ep"] or 0.0) * 2, risk=abs(x["q"]) * x["mult"] * sdv,
                   slip=x.get("slip", 0.0), delay=x.get("delay", np.nan),
                   up4=(x["pxx"] - x["ep"]) * x["s"] if x["pxx"] is not None and x["ep"] is not None else np.nan,
                   upc=(x["last"] - x["ep"]) * x["s"] if x["last"] is not None and x["ep"] is not None else np.nan)
        self.done.append(rec)
        self.monthly[x["d0"].strftime("%y%m")] += pnl

    def on_end_of_day(self, symbol):
        pass

    def on_end_of_algorithm(self):
        try:
            for tk, x in list(self.trd.items()):
                if x["ep"] is not None:
                    self._finalize(x)
            self.trd = {}
        except Exception:
            self.err.append(traceback.format_exc()[-300:])
        self._report()

    def _sweep(self):
        for tk, x in list(self.trd.items()):
            if x["exited"] and self.portfolio[x["sym"]].quantity == 0 and self.time.date() > x["d0"].date():
                if x["ep"] is not None:
                    self._finalize(x)
                del self.trd[tk]

    def _report(self):
        st = self.set_runtime_statistic
        try:
            D = self.done
            def per(r):
                y = r["d0"].year
                return "10-16" if y <= 2016 else ("17-22" if y <= 2022 else "23-26")
            st("C1 arm", f"{ARM} costk {COSTK} trades {len(D)} counts {dict(self.cnt)}"[:200])
            for p in ("10-16", "17-22", "23-26", "all"):
                X = [r for r in D if p == "all" or per(r) == p]
                if not X:
                    continue
                net = sum(r["pnl"] for r in X); gr = sum(r["gross"] for r in X); fe = sum(r["fees"] for r in X); ex = sum(r["exec"] for r in X)
                win = np.mean([r["pnl"] > 0 for r in X])
                st(f"C1 {p}", f"n {len(X)} net {net:,.0f} gross {gr:,.0f} fees {fe:,.0f} exec {ex:,.0f} win {win:.0%} meanR {net / len(X) / RISK:+.3f}")
                up = [r for r in X if r["up4"] == r["up4"]]
                rec = np.mean([r["up4"] > 0 for r in up]) if up else np.nan
                cap = sum(r["pnl"] for r in X) / max(sum(max(r["mfe"], 0) * r["sd"] * r["q"] * r["mult"] for r in X), 1e-9)
                st(f"C1 {p} path", f"recovered@4h {rec:.0%} MFE {np.mean([r['mfe'] for r in X]):.2f}sd MAE {np.mean([r['mae'] for r in X]):.2f}sd stops {np.mean([r['why'] == 'stop' for r in X]):.0%} capture {cap:+.2f} micro {np.mean([r['micro'] for r in X]):.0%}")
                L_ = [r for r in X if r["pnl"] < 0]
                cats = defaultdict(lambda: [0, 0.0])
                for r in L_:
                    if r["gross"] >= 0:
                        c = "execution"
                    elif r["pnl"] < -2 * RISK:
                        c = "sizing"
                    elif (r["why"] == "stop" and r["up4"] > 0) or r["mfe"] >= 0.5:
                        c = "management"
                    elif r["upc"] > 0:
                        c = "timing"
                    else:
                        c = "direction"
                    cats[c][0] += 1; cats[c][1] += r["pnl"]
                st(f"C1 {p} losers", f"n {len(L_)} " + " ".join(f"{c} {v[0]}/{v[1] / 1e3:+.0f}k" for c, v in sorted(cats.items())))
            for kind in ("PB", "LR", "RD"):
                X = [r for r in D if r["kind"] == kind]
                if X:
                    st(f"C1 kind {kind}", f"n {len(X)} net {sum(r['pnl'] for r in X):,.0f} gross {sum(r['gross'] for r in X):,.0f}")
            Dn = len(D) or 1
            st("C1 risk", f"trades/yr {len(D) / 16.83:.1f} mean risk {np.mean([r['risk'] for r in D]) if D else 0:,.0f} total risk {sum(r['risk'] for r in D):,.0f} net/risk {sum(r['pnl'] for r in D) / max(sum(r['risk'] for r in D), 1):+.4f} gross/risk {sum(r['gross'] for r in D) / max(sum(r['risk'] for r in D), 1):+.4f}")
            st("C1 costs", f"fees {sum(r['fees'] for r in D):,.0f} slip {sum(r['slip'] for r in D):,.0f} spread {sum(r['exec'] - r['slip'] for r in D):,.0f} entry delay min mean {np.nanmean([r['delay'] for r in D]) if D else 0:.1f} p90 {np.nanpercentile([r['delay'] for r in D], 90) if D else 0:.1f}")
            cells = defaultdict(lambda: [0, 0.0, 0.0])
            for r in D:
                c = cells[(r["tk"], per(r))]; c[0] += 1; c[1] += r["pnl"]; c[2] += r["risk"]
            cs = " ".join(f"{k[0]}|{k[1][:2]}:{v[0]}/{v[1] / 1e3:+.1f}/{v[2] / 1e3:.0f}" for k, v in sorted(cells.items()))
            for i in range(0, len(cs), 190):
                st(f"C1 cell{i // 190:02d}", cs[i:i + 190])
            bym = defaultdict(lambda: [0, 0.0, 0.0])
            for r in D:
                bym[r["tk"]][0] += 1; bym[r["tk"]][1] += r["pnl"]; bym[r["tk"]][2] += r["gross"]
            st("C1 by market", " ".join(f"{k}:{v[0]}/{v[1] / 1e3:+.0f}k" for k, v in sorted(bym.items()))[:200])
            yrs = 16.83
            st("C1 turnover", f"contracts/yr {sum(abs(r['q']) * 2 for r in D) / yrs:,.0f} notional/cap/yr {sum(r['notional'] for r in D) / CAP / yrs:.1f} maxmargin {self.maxmar:.1%}")
            ms = " ".join(f"{k}:{v / 1e3:+.1f}" for k, v in sorted(self.monthly.items()))
            for i in range(0, len(ms), 190):
                st(f"C1 M{i // 190:02d}", ms[i:i + 190])
            dd = " | ".join(self.dbg)
            for i in range(0, min(len(dd), 1900), 190):
                st(f"C1 dbg{i // 190:02d}", dd[i:i + 190])
            st("C1 errors", (str(len(self.err)) + " " + (self.err[0] if self.err else ""))[:200])
        except Exception:
            st("C1 report error", traceback.format_exc()[-200:])
