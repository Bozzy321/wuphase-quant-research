# WuPhase XS-001 harness (Track D, 2026-12-01): independent return sources (carry, relative value) and a trend
# reference sleeve, standalone and combined in one USD 1M book. Registration: research/strategies/combined/registration.md
from AlgorithmImports import *
import math
import traceback
from collections import deque, defaultdict, Counter
from datetime import datetime, timedelta

import numpy as np

from xcfg import ARM, SLEEVES, START, END, STATS_FROM

CAPITAL = 1_000_000
TOTAL_VOL = 0.10
ROLL_BDAYS = 5
A_VOL = 1.0 / 61.0
MIN_VOBS = 60
COV_N = 252
BUFFER = 0.10
RISKX = 1.5
MARGIN_CAP = 0.40
NOTIONAL_CAP = 2.0
MICRO_VOL_MIN = 1000
MICRO_LAG = 63
CARRY_N, CARRY_MIN, CARRY_STALE = 252, 126, 5
RV_N, RV_OPEN, RV_HOLD, RV_FLOOR = 252, 2.0, 126, 0.25

MARKETS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
           "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
GROUP_OF = {tk: g for g, L in MARKETS.items() for tk in L}
CARRY_CLASS = {"equity": "equity", "rates": "rates", "fx": "fx", "metals": "comm", "energy": "comm", "ags": "comm"}
PHYSICAL = set(["ags", "metals", "rates"])
Q = [3, 6, 9, 12]
CYCLE = {"ES": Q, "NQ": Q, "RTY": Q, "NKD": Q, "ZT": Q, "ZF": Q, "ZN": Q, "ZB": Q, "6E": Q, "6J": Q, "6B": Q, "6A": Q,
         "GC": [2, 4, 6, 8, 10, 12], "SI": [3, 5, 7, 9, 12], "HG": [3, 5, 7, 9, 12], "CL": list(range(1, 13)),
         "NG": list(range(1, 13)), "ZW": [3, 5, 7, 9, 12], "ZC": [3, 5, 7, 9, 12], "ZS": [1, 3, 5, 7, 11]}
NEXT_MONTH = set(["CL", "NG"])
MICRO = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC",
         "SI": "SIL", "CL": "MCL"}
MICRO_START = {"MES": (2019, 5, 1), "MNQ": (2019, 5, 1), "M2K": (2019, 5, 1), "M6E": (2009, 3, 1), "M6B": (2009, 3, 1),
               "M6A": (2009, 3, 1), "MJY": (2010, 12, 1), "MGC": (2010, 10, 1), "SIL": (2013, 6, 1), "MCL": (2021, 7, 1)}
PARENT = {m: p for p, m in MICRO.items()}
PAIRS = [("ZT", "ZF"), ("ZF", "ZN"), ("ZN", "ZB"), ("ZC", "ZW"), ("ZS", "ZC"), ("GC", "SI"), ("6E", "6B")]


def cyc(tk):
    return CYCLE[PARENT.get(tk, tk)]


class WuPhaseXS001(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CAPITAL)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.errors, self.cnt = [], Counter()
        self.F, self.tk_of = {}, {}
        for tk in list(GROUP_OF) + list(MICRO.values()):
            try:
                f = self.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.RAW,
                                    data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0)
                f.set_filter(0, 400)
                self.F[tk] = f
                self.tk_of[f.symbol] = tk
            except Exception as ex:
                self.errors.append(f"add_future {tk}: {str(ex)[:100]}")
        self.set_security_initializer(self._init_sec)
        self.chain = defaultdict(list)
        self.cc, self.cc_prev = {}, {}
        self.sigc = {}
        self.px = {tk: deque(maxlen=300) for tk in GROUP_OF}
        self.last_bar = {}
        self.var, self.nv = {}, Counter()
        self.zday, self.z = {}, deque(maxlen=COV_N)
        self.carry = {tk: deque(maxlen=CARRY_N) for tk in GROUP_OF}
        self.mvol = {m: deque(maxlen=MICRO_LAG) for m in MICRO.values()}
        self.mbars = Counter()
        self.inst = {tk: tk for tk in GROUP_OF}
        self.held = {}
        self.updated = False
        self.lastmo = None
        self.sig_t, self.sig_c = {}, {}
        self.rv = {p: dict(S=0.0, hist=deque(maxlen=RV_N), pos=0, age=0, opens=0) for p in PAIRS}
        self.eq, self.mr, self.res = [], [], []
        self.fees, self.slip, self.tick, self.ctr = 0.0, 0.0, 0.0, Counter()
        self.order_ref = {}
        self.rnd, self.rz0 = [], [0, 0]
        self.schedule.on(self.date_rules.every_day(), self.time_rules.at(19, 0), self._decide)

    def _init_sec(self, sec):
        try:
            if sec.symbol.security_type == SecurityType.FUTURE:
                sec.set_slippage_model(TickSlip())
        except Exception:
            pass

    # ---------- helpers ----------
    def _priced(self, sym):
        try:
            s = self.securities[sym]
            return bool(s.has_data) and float(s.price) != 0.0
        except Exception:
            return False

    def _m(self, sym):
        try:
            return float(self.securities[sym].symbol_properties.contract_multiplier)
        except Exception:
            return float("nan")

    def _cmonth(self, tk, exp):
        if PARENT.get(tk, tk) in NEXT_MONTH:
            return (exp.year + (exp.month // 12), exp.month % 12 + 1)
        return (exp.year, exp.month)

    def _roll_date(self, tk, exp):
        y, m = self._cmonth(tk, exp)
        if GROUP_OF[PARENT.get(tk, tk)] in PHYSICAL:
            first = np.datetime64(f"{y:04d}-{m:02d}-01")
            fnd = np.busday_offset(first, -1, roll="forward")
            return np.busday_offset(fnd, -ROLL_BDAYS, roll="backward")
        return np.busday_offset(np.datetime64(exp.date()), -ROLL_BDAYS, roll="backward")

    def _target(self, tk, today):
        best = None
        for sym, exp in self.chain[tk]:
            if self._cmonth(tk, exp)[1] not in cyc(tk):
                continue
            if self._roll_date(tk, exp) <= today:
                continue
            if best is None or exp < best[1]:
                best = (sym, exp)
        return best

    def _next(self, tk, near):
        best = None
        for sym, exp in self.chain[tk]:
            if exp <= near[1] or self._cmonth(tk, exp)[1] not in cyc(tk):
                continue
            if best is None or exp < best[1]:
                best = (sym, exp)
        return best

    def _sd(self, tk):
        v = self.var.get(tk)
        return math.sqrt(v) if (v and v > 0 and self.nv[tk] >= MIN_VOBS) else None

    # ---------- data ----------
    def on_order_event(self, oe):
        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:
            if oe.status == OrderStatus.INVALID:
                self.cnt["invalid"] += 1
            return
        try:
            sym, q, px = oe.symbol, float(oe.fill_quantity), float(oe.fill_price)
            self.fees += float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
            self.ctr[self.tk_of.get(sym.canonical, "?")] += abs(q)
            self.tick += float(self.securities[sym].symbol_properties.minimum_price_variation) * self._m(sym) * abs(q)
            ref = self.order_ref.pop(oe.order_id, None)
            if ref is not None:
                self.slip += (px - ref) * q * self._m(sym)
        except Exception:
            self.errors.append(traceback.format_exc()[-300:])

    def on_data(self, data):
        try:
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
                            self.cc[s] = (float(b.close), b.end_time, float(b.volume))
            tnp = np.datetime64(self.time.date())
            for tk in GROUP_OF:
                k = self.sigc.get(tk)
                if k is not None and data.bars.contains_key(k) and k in self.cc:
                    c_now, t_now, _ = self.cc[k]
                    if self.last_bar.get(tk) != t_now:
                        P = self.px[tk]
                        if not P:
                            self.last_bar[tk] = t_now
                            self._upd(tk, c_now, t_now)
                        elif self.cc_prev.get(k) is not None:
                            self.last_bar[tk] = t_now
                            self._upd(tk, P[-1] + (c_now - self.cc_prev[k][0]), t_now)
                        self._carry(tk, t_now)
                tg = self._target(tk, tnp)
                if tg is not None and (data.bars.contains_key(tg[0]) or k is None):
                    self.sigc[tk] = tg[0]
            for m in MICRO.values():
                tg = self._target(m, tnp)
                if tg is not None and data.bars.contains_key(tg[0]):
                    self.mbars[m] += 1
                    self.mvol[m].append(float(data.bars[tg[0]].volume))
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def _upd(self, tk, c, t):
        P = self.px[tk]
        if P:
            m = self._m(self.F[tk].symbol)
            r = (c - P[-1]) * m
            v = self.var.get(tk)
            if v and v > 0 and self.nv[tk] >= MIN_VOBS:
                self.zday.setdefault(t.date(), {})[tk] = r / math.sqrt(v)
            self.var[tk] = r * r if v is None else (1 - A_VOL) * v + A_VOL * r * r
            self.nv[tk] += 1
        P.append(c)
        self.updated = True

    def _carry(self, tk, t):
        near = None
        for sym, exp in self.chain[tk]:
            if sym == self.sigc.get(tk):
                near = (sym, exp)
        if near is None:
            return
        nxt = self._next(tk, near)
        if nxt is None or near[0] not in self.cc or nxt[0] not in self.cc:
            return
        p1, t1, _ = self.cc[near[0]]
        p2, t2, _ = self.cc[nxt[0]]
        days = (nxt[1] - near[1]).days
        if p2 <= 0 or p1 <= 0 or days < 20 or abs((t1 - t2).days) > CARRY_STALE or (t - t2).days > CARRY_STALE:
            return
        self.carry[tk].append((p1 - p2) / p2 * 365.0 / days)

    # ---------- decision ----------
    def _decide(self):
        if not self.updated:
            return
        self.updated = False
        try:
            self._decide_inner()
        except Exception:
            self.errors.append(traceback.format_exc()[-500:])

    def _corr(self, keys):
        rows = list(self.z)
        if len(rows) < 60 or not keys:
            return np.eye(len(keys))
        Z = np.array([[r.get(k, 0.0) for k in keys] for r in rows])
        sd = Z.std(axis=0)
        sd[sd == 0] = 1.0
        Zs = (Z - Z.mean(axis=0)) / sd
        C = (Zs.T @ Zs) / len(rows)
        np.fill_diagonal(C, 1.0)
        return C

    def _scale(self, d, keys, C, tv, tpv):
        x = np.array([d.get(k, 0.0) for k in keys])
        v = float(x @ C @ x)
        if v <= 1e-12:
            return {}
        K = tv * tpv / math.sqrt(252.0) / math.sqrt(v)
        return {k: K * d[k] for k in d if d[k] != 0}

    def _rv_step(self, row):
        for p in PAIRS:
            a, b = p
            if a not in row or b not in row:
                continue
            s = self.rv[p]
            s["S"] += row[a] - row[b]
            s["hist"].append(s["S"])
            if len(s["hist"]) < RV_N:
                continue
            h = np.array(s["hist"])
            sd = h.std()
            if sd <= 0:
                continue
            Z = (s["S"] - h.mean()) / sd
            if s["pos"] == 0:
                if Z >= RV_OPEN:
                    s["pos"], s["age"], s["opens"] = -1, 0, s["opens"] + 1
                elif Z <= -RV_OPEN:
                    s["pos"], s["age"], s["opens"] = 1, 0, s["opens"] + 1
            else:
                s["age"] += 1
                if (s["pos"] < 0 and Z <= 0) or (s["pos"] > 0 and Z >= 0) or s["age"] >= RV_HOLD:
                    self.cnt["rv_close_age" if s["age"] >= RV_HOLD else "rv_close_cross"] += 1
                    s["pos"], s["age"] = 0, 0

    def _decide_inner(self):
        today = self.time.date()
        tnp = np.datetime64(today)
        mo = (today.year, today.month)
        mday = mo != self.lastmo
        self.lastmo = mo
        for d in sorted(k for k in self.zday if k <= today):
            row = self.zday.pop(d)
            self.z.append(row)
            if "RV" in SLEEVES:
                self._rv_step(row)
        tpv = float(self.portfolio.total_portfolio_value)
        mu = float(self.portfolio.total_margin_used)
        self.eq.append((today, tpv))
        if today >= datetime(*STATS_FROM).date():
            self.mr.append(mu / tpv if tpv > 0 else 0.0)
            self.res.append((tpv - mu) / tpv if tpv > 0 else 0.0)
        # monthly: instrument review and frozen signals
        if mday:
            self._review(tnp)
            for tk in GROUP_OF:
                P = self.px[tk]
                self.sig_t[tk] = float(np.sign(P[-1] - P[-253])) if len(P) >= 253 else None
                C_ = self.carry[tk]
                self.sig_c[tk] = float(np.mean(C_)) if len(C_) >= CARRY_MIN else None
        # contract management
        tgt_sym = {}
        for tk in GROUP_OF:
            it = self.inst[tk]
            tg = self._target(it, tnp)
            tgt_sym[tk] = tg[0] if tg else None
            hs = self.held.get(tk)
            if hs is None:
                continue
            q = float(self.portfolio[hs].quantity)
            if q == 0:
                self.held.pop(tk, None)
                continue
            if self.tk_of.get(hs.canonical) != it:
                continue                       # instrument switch: handled in orders
            if tgt_sym[tk] is not None and tgt_sym[tk] != hs:
                if self._priced(tgt_sym[tk]) and self._priced(hs):
                    self._order(hs, -q, f"roll out {tk}")
                    self._order(tgt_sym[tk], q, f"roll in {tk}")
                    self.held[tk] = tgt_sym[tk]
                    self.cnt["rolls"] += 1
                elif self._roll_date(it, hs.id.date) <= tnp:
                    if self._priced(hs):
                        self._order(hs, -q, f"forced flat {tk}")
                    self.held.pop(tk, None)
                    self.cnt["forced_flat"] += 1
        # sleeves
        keys = [tk for tk in GROUP_OF if self._sd(tk) and tgt_sym.get(tk) is not None and self._priced(tgt_sym[tk])]
        C = self._corr(keys)
        ix = {k: i for i, k in enumerate(keys)}
        tv = TOTAL_VOL / math.sqrt(len(SLEEVES))
        npar = defaultdict(float)
        for s in SLEEVES:
            d = self._sleeve(s, keys, C, ix)
            if s == "RV":
                pos = d
            else:
                pos = self._scale(d, keys, C, tv, tpv)
            for k, u in pos.items():
                if s == "RV":
                    u = u * tv * tpv / math.sqrt(252.0) / math.sqrt(len(PAIRS))
                npar[k] += u / self._sd(k)
        # checks on the dollar-risk vector (parent units)
        y = np.array([npar.get(k, 0.0) * self._sd(k) for k in keys])
        tgt_d = TOTAL_VOL * tpv / math.sqrt(252.0)
        ex = math.sqrt(max(float(y @ C @ y), 0.0)) if keys else 0.0
        f = 1.0
        if ex > RISKX * tgt_d:
            f = tgt_d / ex
            self.cnt["risk_scale"] += 1
        hn, tn = 0.0, 0.0
        for k in keys:
            sym = tgt_sym[k]
            pn = abs(float(self.securities[self.sigc.get(k, sym)].price)) * self._m(self.F[k].symbol) if self.sigc.get(k) else 0.0
            if pn > 0 and abs(npar[k]) * f * pn > NOTIONAL_CAP * tpv:
                npar[k] = math.copysign(NOTIONAL_CAP * tpv / pn / f, npar[k])
                self.cnt["notional_cap"] += 1
            tn += abs(npar.get(k, 0.0)) * f * pn
            hs = self.held.get(k)
            if hs is not None:
                hn += abs(float(self.portfolio[hs].quantity)) * abs(float(self.securities[hs].price)) * self._m(hs)
        if mu > 0 and hn > 0 and mu * tn / hn > MARGIN_CAP * tpv:
            f *= MARGIN_CAP * tpv / (mu * tn / hn)
            self.cnt["margin_scale"] += 1
        forced = f < 1.0
        # orders
        for tk in GROUP_OF:
            sym = tgt_sym.get(tk)
            hs = self.held.get(tk)
            n_par = npar.get(tk, 0.0) * f
            if sym is None or not self._priced(sym):
                continue
            if hs is not None and hs != sym:
                if self.tk_of.get(hs.canonical) == self.inst[tk]:
                    continue                   # waiting for a priced roll
                q = float(self.portfolio[hs].quantity)
                if q != 0 and self._priced(hs):
                    self._order(hs, -q, f"switch out {tk}")
                    self.cnt["switch"] += 1
                self.held.pop(tk, None)
                hs = None
            n = n_par
            if self.inst[tk] != tk:
                sp = self.sigc.get(tk)
                pa = abs(float(self.securities[sp].price)) * self._m(sp) if sp is not None else 0.0
                pm = abs(float(self.securities[sym].price)) * self._m(sym)
                n = n_par * pa / pm if (pa > 0 and pm > 0) else 0.0
            cur = float(self.portfolio[sym].quantity)
            want = float(round(n))
            if abs(n) > 1e-9:
                self.rnd.append(abs(want - n) / abs(n))
                self.rz0[0] += 1
                self.rz0[1] += int(want == 0)
            if want == cur:
                continue
            go = abs(n - cur) > max(BUFFER * abs(n), 0.5) or np.sign(want) != np.sign(cur) or (forced and abs(want) < abs(cur))
            if go:
                self._order(sym, want - cur, f"{ARM} {tk}")
                if want != 0:
                    self.held[tk] = sym
                else:
                    self.held.pop(tk, None)

    def _order(self, sym, q, tag):
        if q == 0:
            return
        o = self.market_order(sym, q, tag=tag)
        try:
            self.order_ref[o.order_id] = float(self.securities[sym].price)
        except Exception:
            pass

    def _review(self, tnp):
        for p, m in MICRO.items():
            ok = False
            if m in self.F:
                st = np.busday_offset(np.datetime64(f"{MICRO_START[m][0]:04d}-{MICRO_START[m][1]:02d}-01"), MICRO_LAG,
                                      roll="forward")
                ok = (tnp >= st and self.mbars[m] >= MICRO_LAG and len(self.mvol[m]) >= MICRO_LAG
                      and float(np.median(self.mvol[m])) >= MICRO_VOL_MIN)
            new = m if ok else p
            if new != self.inst[p]:
                self.cnt[f"inst_{p}_{new}"] += 1
            self.inst[p] = new
        self.cnt["months"] += 1
        self.cnt["micro_months"] += sum(1 for p in MICRO if self.inst[p] != p)

    def _sleeve(self, s, keys, C, ix):
        d = {}
        if s == "T12":
            ks = [k for k in keys if self.sig_t.get(k)]
            gs = sorted(set(GROUP_OF[k] for k in ks))
            for k in ks:
                d[k] = self.sig_t[k] / (len(gs) * sum(1 for j in ks if GROUP_OF[j] == GROUP_OF[k]))
        elif s == "CTS":
            ks = [k for k in keys if self.sig_c.get(k) is not None and self.sig_c[k] != 0]
            gs = sorted(set(CARRY_CLASS[GROUP_OF[k]] for k in ks))
            for k in ks:
                g = CARRY_CLASS[GROUP_OF[k]]
                d[k] = float(np.sign(self.sig_c[k])) / (len(gs) * sum(1 for j in ks if CARRY_CLASS[GROUP_OF[j]] == g))
        elif s == "CXS":
            for g in ("equity", "rates", "fx", "comm"):
                ks = []
                for k in keys:
                    if CARRY_CLASS[GROUP_OF[k]] != g or self.sig_c.get(k) is None:
                        continue
                    pk = self.cc.get(self.sigc.get(k), (0.0,))[0]
                    av = self._sd(k) * math.sqrt(252.0) / (abs(pk) * self._m(self.F[k].symbol)) if pk else 0.0
                    if av > 0:
                        ks.append((self.sig_c[k] / av, k))
                if len(ks) < 2:
                    continue
                ks.sort()
                w = {k: (i + 1) - (len(ks) + 1) / 2.0 for i, (_, k) in enumerate(ks)}
                x = np.array([w.get(k, 0.0) for k in keys])
                v = float(x @ C @ x)
                if v <= 1e-12:
                    continue
                for k in w:
                    d[k] = d.get(k, 0.0) + w[k] / math.sqrt(v)
        elif s == "RV":
            for p in PAIRS:
                st = self.rv[p]
                a, b = p
                if st["pos"] == 0 or a not in ix or b not in ix:
                    continue
                rho = float(C[ix[a], ix[b]])
                u = st["pos"] / max(RV_FLOOR, math.sqrt(max(2.0 - 2.0 * rho, 0.0)))
                d[a] = d.get(a, 0.0) + u
                d[b] = d.get(b, 0.0) - u
        return d

    # ---------- report ----------
    def on_end_of_algorithm(self):
        try:
            d0 = datetime(2000, 1, 1).date()
            E = [(t, v) for t, v in self.eq]
            self.log(f"EQ0|{ARM}|{len(E)}|{'+'.join(SLEEVES)}")
            for i in range(0, len(E), 200):
                self.log("EQ|" + ",".join(f"{(t - d0).days}:{int(round(v))}" for t, v in E[i:i + 200]))
            yrs = max((E[-1][0] - datetime(*STATS_FROM).date()).days / 365.25, 1e-9)
            tot = sum(self.ctr.values())
            mr = np.array(self.mr) if self.mr else np.zeros(1)
            rs = np.array(self.res) if self.res else np.zeros(1)
            self.log(f"SUM|{ARM}|final {E[-1][1]:,.0f}|fees {self.fees:,.0f}|tick1 {self.tick:,.0f}|decision_to_fill {self.slip:,.0f}|contracts {tot:,.0f}"
                     f"|margin mean {mr.mean():.4f} max {mr.max():.4f}|reserve mean {rs.mean():.4f} min {rs.min():.4f}"
                     f"|round median {float(np.median(self.rnd)) if self.rnd else 0:.4f}|zero share "
                     f"{self.rz0[1] / max(self.rz0[0], 1):.4f}|yrs {yrs:.2f}")
            self.log(f"CNT|{ARM}|{dict(self.cnt)}")
            self.log("CTR|" + " ".join(f"{k}:{int(v)}" for k, v in sorted(self.ctr.items())))
            self.log("RV|" + " ".join(f"{a}/{b}:{self.rv[(a, b)]['opens']}" for a, b in PAIRS))
            self.log("CARRYN|" + " ".join(f"{k}:{len(self.carry[k])}:{(np.mean(self.carry[k]) if self.carry[k] else 0):.4f}"
                                         for k in GROUP_OF))
            self.log(f"ERR|{len(self.errors)}|" + " || ".join(self.errors[:4]))
            self.set_runtime_statistic("XS arm", ARM)
            self.set_runtime_statistic("XS errors", str(len(self.errors)))
        except Exception:
            self.log("ENDERR|" + traceback.format_exc()[-400:])


class TickSlip:
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation)
        except Exception:
            return 0.0
