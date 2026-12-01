# WuPhase SIMPLE-001 harness (2026-12-01). Registration: experiments/SIMPLE-001/registration.md
# 100-session close breakout, 4 x ATR(20) ratcheting trailing stop, fixed fraction risk per trade, whole contracts,
# margin ceiling 50% and open risk ceiling 20 x r. Optional CE sleeve: port of CE-M1-R0 (CE-002 CAP M1, R0 sizing).
# Contract choice, rolls, stitching, micro candidacy and XS-002 eligibility follow the XS-002 harness (main2.py).
# Sleeves keep virtual positions; orders are netted per contract. Fills capped to the bar's traded range (DD-007).
from AlgorithmImports import *
import math
import traceback
from collections import deque, defaultdict, Counter
from datetime import datetime, date

import numpy as np

from s1cfg import ARM, UNIV, RISK, CE_TV, START, END
import s1stats as _st

CAPITAL = 1_000_000
TRADE_FROM = date(2010, 7, 1)
ROLL_BDAYS = 5
N_BRK, N_ATR, K_STOP = 100, 20, 4.0
MARGIN_CEIL, RISK_CEIL = 0.50, 20.0
A_VOL = 1.0 / 61.0
MICRO_VOL_MIN, MICRO_LAG = 1000, 63
ELIG_N, VOL_NEAR, VOL_NEXT, LIQ_N, LIQ_SHARE = 252, 1000, 100, 21, 0.10
CARRY_N, CARRY_MIN, CARRY_STALE = 252, 126, 5
CE_IDM_CAP, CE_MAXN, CE_BUF, CE_RISKX, CE_MIN_OBS, CE_COV = 2.5, 2.0, 0.10, 1.5, 120, 252
CE_MIN_N, CE_MIN_SESS, CE_MIN_VOL, CE_TV_ELIG, CE_MAXD = 2.0, 63, 1000.0, 0.10, 2

Q = [3, 6, 9, 12]
CYCLE = {"ES": Q, "NQ": Q, "RTY": Q, "NKD": Q, "ZT": Q, "ZF": Q, "ZN": Q, "ZB": Q, "6E": Q, "6J": Q, "6B": Q, "6A": Q,
         "GC": [2, 4, 6, 8, 10, 12], "SI": [3, 5, 7, 9, 12], "HG": [3, 5, 7, 9, 12], "CL": list(range(1, 13)),
         "NG": list(range(1, 13)), "ZW": [3, 5, 7, 9, 12], "ZC": [3, 5, 7, 9, 12], "ZS": [1, 3, 5, 7, 11]}
NEXT_MONTH = set(["CL", "NG"])
A20 = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
B28 = ["ES", "NQ", "RTY", "ZT", "ZF", "ZN", "GE", "6E", "BTC", "VX", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS", "HE",
       "LE", "RB", "HO", "KE", "ZM", "ZL", "GF", "SB", "BZ"]
PHYS20 = set(["ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "ZW", "ZC", "ZS"])
PHYSB = set(["GE", "HE", "LE", "GF", "KE", "ZM", "ZL", "SB"])
CEGROUP = {"ES": "equity", "NQ": "equity", "RTY": "equity", "NKD": "equity", "ZT": "rates", "ZF": "rates", "ZN": "rates",
           "ZB": "rates", "6E": "fx", "6J": "fx", "6B": "fx", "6A": "fx", "GC": "metals", "SI": "metals", "HG": "metals",
           "CL": "energy", "NG": "energy", "ZW": "ags", "ZC": "ags", "ZS": "ags"}
DRIVER = {"ES": "equity", "NQ": "equity", "RTY": "equity", "NKD": "equity", "ZT": "rates", "ZF": "rates", "ZN": "rates",
          "ZB": "rates", "6E": "fx", "6J": "fx", "6B": "fx", "6A": "fx", "GC": "precious", "SI": "precious",
          "HG": "industrial", "CL": "energy", "NG": "energy", "ZW": "grains", "ZC": "grains", "ZS": "grains"}
MICRO_A = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC",
           "SI": "SIL", "CL": "MCL"}
MICRO_B = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "GC": "MGC", "SI": "SIL", "CL": "MCL", "BTC": "MBT"}
MSTART = {"MES": date(2019, 5, 1), "MNQ": date(2019, 5, 1), "M2K": date(2019, 5, 1), "M6E": date(2009, 3, 1),
          "M6B": date(2009, 3, 1), "M6A": date(2009, 3, 1), "MJY": date(2010, 12, 1), "MGC": date(2010, 10, 1),
          "SIL": date(2013, 6, 1), "MCL": date(2021, 7, 1), "MBT": date(2021, 5, 1)}
FXMASK = {}   # amendment 1: signals come from the held-contract chain (clean per DI-001), no FX mask
GE_CUT = date(2023, 4, 1)

S_ON = RISK > 0
CE_ON = CE_TV > 0
SU = (A20 if UNIV == "A" else B28) if S_ON else []
S_MICRO = (MICRO_A if UNIV == "A" else MICRO_B) if S_ON else {}
MKTS = list(dict.fromkeys(SU + (A20 if CE_ON else [])))
MICRO = {}
MICRO.update(S_MICRO)
if CE_ON:
    MICRO.update(MICRO_A)
PARENT = {m: p for p, m in MICRO.items()}
CE_KEYS = (A20 + [MICRO_A[p] for p in A20 if p in MICRO_A]) if CE_ON else []


def par(k):
    return PARENT.get(k, k)


def cyc(tk):
    return CYCLE.get(par(tk))


def phys(tk):
    p = par(tk)
    return p in PHYS20 if p in CYCLE else p in PHYSB


class WuPhaseSimple001(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CAPITAL)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.errors, self.cnt = [], Counter()
        self.F, self.tk_of = {}, {}
        for tk in MKTS + list(MICRO.values()):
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
        self.cvol = defaultdict(lambda: deque(maxlen=LIQ_N))
        self.cc, self.cc_prev = {}, {}
        self.sigc, self.last_bar = {}, {}
        self.px = {tk: deque(maxlen=300) for tk in MKTS}
        self.tr = {tk: deque(maxlen=N_ATR) for tk in MKTS}
        self.var, self.nv = {}, Counter()
        self.zday, self.z = {}, deque(maxlen=CE_COV)
        self.nobs = Counter()
        self.pvol = {tk: deque(maxlen=CE_MIN_SESS) for tk in MKTS}
        self.vn = {tk: deque(maxlen=ELIG_N) for tk in MKTS}
        self.vx = {tk: deque(maxlen=ELIG_N) for tk in MKTS}
        self.carry = {tk: deque(maxlen=CARRY_N) for tk in MKTS}
        self.elig = set(SU) if UNIV == "A" else set()
        self.elig_m = Counter()
        self.mvol = {m: deque(maxlen=MICRO_LAG) for m in MICRO.values()}
        self.mbars = Counter()
        self.inst = {tk: tk for tk in MKTS}
        self.fresh = set()
        self.updated = False
        self.lastmo = None
        self.vq = {"S": defaultdict(float), "C": defaultdict(float)}
        self.parts, self.cash = {}, defaultdict(float)
        self.trades, self.sopen, self.tid = [], {}, 0
        self.eq, self.mr = [], []
        self.fees, self.tick, self.costf, self.ctr = 0.0, 0.0, 0.0, Counter()
        self.capd = 0.0
        self.ratio = {}
        # CE sleeve state
        self.ce_sd = defaultdict(lambda: deque(maxlen=CE_COV))
        self.ce_first = {}
        self.ce_active = None
        self.ce_held = {}
        self.Fm = {}
        self.ce_p1, self.ce_capq = {}, {}
        self.ce_sets = []
        self.schedule.on(self.date_rules.every_day(), self.time_rules.at(19, 0), self._decide)

    def _init_sec(self, sec):
        try:
            if sec.symbol.security_type == SecurityType.FUTURE:
                sec.set_slippage_model(TickSlip())
                sec.set_fill_model(CapFill(self))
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
        if par(tk) in NEXT_MONTH:
            return (exp.year + (exp.month // 12), exp.month % 12 + 1)
        return (exp.year, exp.month)

    def _roll_date(self, tk, exp):
        y, m = self._cmonth(tk, exp)
        if phys(tk):
            first = np.datetime64(f"{y:04d}-{m:02d}-01")
            fnd = np.busday_offset(first, -1, roll="forward")
            return np.busday_offset(fnd, -ROLL_BDAYS, roll="backward")
        return np.busday_offset(np.datetime64(exp.date()), -ROLL_BDAYS, roll="backward")

    def _liquid(self, tk, today):
        L = []
        for sym, exp in self.chain[tk]:
            if self._roll_date(tk, exp) <= today:
                continue
            v = self.cvol.get(sym)
            L.append((exp, sym, float(np.median(v)) if v else 0.0))
        L.sort(key=lambda x: x[0])
        mx = max([x[2] for x in L], default=0.0)
        return [(s_, e_) for e_, s_, m_ in L if mx > 0 and m_ >= LIQ_SHARE * mx]

    def _target(self, tk, today):
        if cyc(tk) is None:
            L = self._liquid(tk, today)
            return L[0] if L else None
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
        if cyc(tk) is None:
            for s_, e_ in self._liquid(tk, np.datetime64(self.time.date())):
                if e_ > near[1]:
                    return (s_, e_)
            return None
        best = None
        for sym, exp in self.chain[tk]:
            if exp <= near[1] or self._cmonth(tk, exp)[1] not in cyc(tk):
                continue
            if best is None or exp < best[1]:
                best = (sym, exp)
        return best

    def _atr(self, tk):
        T = self.tr[tk]
        return float(np.mean(T)) if len(T) >= N_ATR else None

    # ---------- data ----------
    def on_order_event(self, oe):
        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:
            if oe.status == OrderStatus.INVALID:
                self.cnt["invalid"] += 1
                self.errors.append(f"invalid {oe.symbol.value} {self.time.date()} {str(oe.message)[:80]}")
            return
        try:
            sym, q, px = oe.symbol, float(oe.fill_quantity), float(oe.fill_price)
            m = self._m(sym)
            fee = float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
            tk1 = float(self.securities[sym].symbol_properties.minimum_price_variation) * m * abs(q)
            self.fees += fee
            self.tick += tk1
            tpv = float(self.portfolio.total_portfolio_value)
            if tpv > 0 and self.time.date() >= TRADE_FROM:
                self.costf += (fee + tk1) / tpv
            self.ctr[self.tk_of.get(sym.canonical, "?")] += abs(q)
            P = self.parts.get(oe.order_id)
            if P:
                tot = sum(abs(x[1]) for x in P) or 1.0
                for tid, qp in P:
                    if tid is not None:
                        self.cash[tid] += -qp * px * m - fee * abs(qp) / tot
        except Exception:
            self.errors.append("ooe " + traceback.format_exc()[-300:])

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
                            self.cc[s] = (float(b.close), b.end_time, float(b.volume), float(b.high), float(b.low))
                            self.cvol[s].append(float(b.volume))
            tnp = np.datetime64(self.time.date())
            for tk in MKTS:
                k = self.sigc.get(tk)
                if k is not None and data.bars.contains_key(k) and k in self.cc:
                    c_now, t_now, v_now, h_now, l_now = self.cc[k]
                    if self.last_bar.get(tk) != t_now:
                        P = self.px[tk]
                        if not P:
                            self.last_bar[tk] = t_now
                            self._upd(tk, c_now, h_now, l_now, v_now, t_now)
                        elif self.cc_prev.get(k) is not None:
                            self.last_bar[tk] = t_now
                            c = P[-1] + (c_now - self.cc_prev[k][0])
                            off = c - c_now
                            self._upd(tk, c, h_now + off, l_now + off, v_now, t_now)
                        self._carry(tk, t_now)
                tg = self._target(tk, tnp)
                if tg is not None and (data.bars.contains_key(tg[0]) or k is None):
                    self.sigc[tk] = tg[0]
            for mc in MICRO.values():
                tg = self._target(mc, tnp)
                if tg is not None and data.bars.contains_key(tg[0]):
                    self.mbars[mc] += 1
                    self.mvol[mc].append(float(data.bars[tg[0]].volume))
                    self.ce_first.setdefault(mc, self.time.date())
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def _upd(self, tk, c, h, l, vol, t):
        P = self.px[tk]
        if P:
            m = self._m(self.F[tk].symbol)
            r = (c - P[-1]) * m
            v = self.var.get(tk)
            if v and v > 0:
                self.zday.setdefault(t.date(), {})[tk] = r / math.sqrt(v)
            self.var[tk] = r * r if v is None else (1 - A_VOL) * v + A_VOL * r * r
            self.nv[tk] += 1
            self.tr[tk].append(max(h, P[-1]) - min(l, P[-1]))
        P.append(c)
        self.nobs[tk] += 1
        self.pvol[tk].append(vol)
        self.ce_first.setdefault(tk, t.date())
        self.fresh.add(tk)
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
        p1, t1, v1 = self.cc[near[0]][:3]
        p2, t2, v2 = self.cc[nxt[0]][:3]
        if t1 == t:
            self.vn[tk].append(v1)
            self.vx[tk].append(v2 if t2 == t else 0.0)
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

    def _review(self, tnp):
        for p, mc in MICRO.items():
            st = np.busday_offset(np.datetime64(MSTART[mc]), MICRO_LAG, roll="forward")
            ok = (mc in self.F and tnp >= st and self.mbars[mc] >= MICRO_LAG and len(self.mvol[mc]) >= MICRO_LAG
                  and float(np.median(self.mvol[mc])) >= MICRO_VOL_MIN)
            self.inst[p] = mc if ok else p
        self.cnt["months"] += 1

    def _ratio(self, mc, tgt_sym):
        p = PARENT[mc]
        a, b = tgt_sym.get(mc), tgt_sym.get(p)
        if a is not None and b is not None and self._priced(a) and self._priced(b):
            nm = abs(float(self.securities[a].price)) * self._m(a)
            np_ = abs(float(self.securities[b].price)) * self._m(b)
            if nm > 0 and np_ > 0:
                self.ratio[mc] = nm / np_
        return self.ratio.get(mc)

    def _decide_inner(self):
        today = self.time.date()
        tnp = np.datetime64(today)
        mo = (today.year, today.month)
        mday = mo != self.lastmo
        self.lastmo = mo
        for d in sorted(k for k in self.zday if k <= today):
            self.z.append(self.zday.pop(d))
        tpv = float(self.portfolio.total_portfolio_value)
        mu = float(self.portfolio.total_margin_used)
        self.eq.append((today, tpv))
        if today >= TRADE_FROM:
            self.mr.append(mu / tpv if tpv > 0 else 0.0)
        # book check: real holdings versus the sum of the virtual books
        allv = defaultdict(float)
        for b in self.vq.values():
            for s_, q_ in b.items():
                allv[s_] += q_
        for kv in self.portfolio:
            h = kv.value
            if h.symbol.security_type == SecurityType.FUTURE and h.quantity != 0:
                allv.setdefault(h.symbol, 0.0)
        mis = sum(1 for s_, q_ in allv.items() if abs(float(self.portfolio[s_].quantity) - q_) > 1e-9)
        if mis:
            self.cnt["mismatch_days"] += 1
        if mday:
            self._review(tnp)
            if UNIV == "B" and S_ON:
                self.elig = set(k for k in SU if self.nobs[k] >= ELIG_N and len(self.vn[k]) >= ELIG_N
                                and float(np.median(self.vn[k])) >= VOL_NEAR and float(np.median(self.vx[k])) >= VOL_NEXT
                                and len(self.carry[k]) >= CARRY_MIN)
            for k in self.elig:
                self.elig_m[k] += 1
        keys_all = MKTS + list(MICRO.values())
        tgt_sym = {}
        for tk in keys_all:
            tg = self._target(tk, tnp)
            tgt_sym[tk] = tg[0] if tg else None
        for mc in MICRO.values():
            self._ratio(mc, tgt_sym)
        intents = []
        if S_ON:
            self._simple(today, tnp, tpv, mu, tgt_sym, intents)
        if CE_ON:
            self._ce(today, tnp, tpv, mday, tgt_sym, intents)
        self.fresh = set()
        # netting and orders
        agg = defaultdict(list)
        for tid, sym, q in intents:
            if q != 0:
                agg[sym].append((tid, q))
        for sym, P in agg.items():
            net = sum(q for _, q in P)
            if net != 0:
                o = self.market_order(sym, net, tag=ARM)
                self.parts[o.order_id] = P
            else:
                px = float(self.securities[sym].price)
                m = self._m(sym)
                for tid, q in P:
                    if tid is not None:
                        self.cash[tid] += -q * px * m
                self.cnt["cross"] += 1

    # ---------- SIMPLE sleeve ----------
    def _close(self, T, today, why, intents):
        intents.append((T["id"], T["sym"], -T["side"] * T["n"]))
        self.vq["S"][T["sym"]] -= T["side"] * T["n"]
        T["d1"], T["why"] = today, why
        self.sopen.pop(T["tk"], None)
        self.cnt["exit_" + why] += 1

    def _simple(self, today, tnp, tpv, mu, tgt_sym, intents):
        for tk in sorted(self.sopen):
            T = self.sopen[tk]
            tg = tgt_sym.get(T["key"])
            if tg is not None and tg != T["sym"]:
                if self._priced(tg) and self._priced(T["sym"]):
                    q = T["side"] * T["n"]
                    intents.append((T["id"], T["sym"], -q))
                    intents.append((T["id"], tg, q))
                    self.vq["S"][T["sym"]] -= q
                    self.vq["S"][tg] += q
                    T["sym"] = tg
                    self.cnt["rolls"] += 1
                elif self._roll_date(T["key"], T["sym"].id.date) <= tnp:
                    if self._priced(T["sym"]):
                        self._close(T, today, "forced", intents)
                    else:
                        self.cnt["stuck"] += 1
        if UNIV == "B" and "GE" in self.sopen and today >= GE_CUT and self._priced(self.sopen["GE"]["sym"]):
            self._close(self.sopen["GE"], today, "data_GE", intents)
        # exits on the close
        for tk in sorted(self.sopen):
            T = self.sopen[tk]
            if tk in self.fresh:
                c, a = self.px[tk][-1], self._atr(tk)
                s = T["side"]
                if s * (c - T["best"]) > 0:
                    T["best"] = c
                if a:
                    T["stop"] = max(T["stop"], T["best"] - K_STOP * a) if s > 0 else min(T["stop"], T["best"] + K_STOP * a)
                if s * (c - T["stop"]) <= 0:
                    T["pend"] = True
            if T.get("pend"):
                if self._priced(T["sym"]):
                    self._close(T, today, "stop", intents)
                else:
                    self.cnt["exit_wait"] += 1
        if today < TRADE_FROM:
            return
        orisk = 0.0
        for tk, T in self.sopen.items():
            orisk += max(0.0, T["side"] * (self.px[tk][-1] - T["stop"])) * T["n"] * T["dpp"]
        pend_m = 0.0
        for tk in sorted(self.fresh):
            if tk not in SU or tk in self.sopen:
                continue
            P = self.px[tk]
            a = self._atr(tk)
            if len(P) < N_BRK + 1 or not a or a <= 0:
                continue
            L = list(P)[-(N_BRK + 1):-1]
            c = P[-1]
            side = 1 if c > max(L) else (-1 if c < min(L) else 0)
            if side == 0:
                continue
            self.cnt["signals"] += 1
            if tk not in self.elig:
                self.cnt["skip_inelig"] += 1
                continue
            if tk in FXMASK and today < FXMASK[tk]:
                self.cnt["skip_fxmask"] += 1
                continue
            if tk == "GE" and today >= GE_CUT:
                self.cnt["skip_ge"] += 1
                continue
            key = self.inst.get(tk, tk)
            sym = tgt_sym.get(key)
            if sym is None or not self._priced(sym):
                self.cnt["skip_unpriced"] += 1
                continue
            mp = self._m(self.F[tk].symbol)
            if key != tk:
                rt = self.ratio.get(key)
                if not rt:
                    self.cnt["skip_noratio"] += 1
                    continue
                dpp = mp * rt
            else:
                dpp = mp
            per = K_STOP * a * dpp
            n = math.floor(RISK * tpv / per) if per > 0 else 0
            if n < 1:
                self.cnt["skip_size"] += 1
                continue
            r0 = n * per
            if orisk + r0 > RISK_CEIL * RISK * tpv:
                self.cnt["skip_risk"] += 1
                continue
            try:
                sec = self.securities[sym]
                im = float(sec.buying_power_model.get_initial_margin_requirement(InitialMarginParameters(sec, float(n))).value)
            except Exception:
                im = 0.0
                self.cnt["margin_unknown"] += 1
            if mu + pend_m + im > MARGIN_CEIL * tpv:
                self.cnt["skip_margin"] += 1
                continue
            self.tid += 1
            T = dict(id=self.tid, tk=tk, key=key, sym=sym, side=side, n=n, dpp=dpp, best=c, stop=c - side * K_STOP * a,
                     d0=today, d1=None, why=None, r0=r0 / tpv)
            self.trades.append(T)
            self.sopen[tk] = T
            intents.append((T["id"], sym, side * n))
            self.vq["S"][sym] += side * n
            orisk += r0
            pend_m += im
            self.cnt["entries"] += 1
            self.cnt["entries_micro"] += int(key != tk)

    # ---------- CE sleeve (port of CE-M1-R0) ----------
    def _ce_sig(self, p):
        P = self.px.get(p)
        if P is None or self.nv[p] < CE_MIN_OBS or len(P) <= 260 or not self.var.get(p):
            return None
        return float(np.sign(P[-1] - P[-253]))

    def _corr(self, keys, n):
        rows = list(self.z)[-n:]
        if len(rows) < max(20, n // 2):
            return None
        Z = np.array([[r.get(par(k), 0.0) for k in keys] for r in rows])
        with np.errstate(all="ignore"):
            C = np.corrcoef(Z.T)
        C = np.where(np.isfinite(C), C, 0.0)
        C = np.atleast_2d(C)
        np.fill_diagonal(C, 1.0)
        return C

    def _ce_cand(self, x, today):
        if x in PARENT:
            ok = self.mbars[x] >= CE_MIN_SESS and len(self.mvol[x]) >= CE_MIN_SESS and float(np.median(self.mvol[x])) >= CE_MIN_VOL
            return ok and np.busday_count(MSTART[x], today) >= CE_MIN_SESS
        return self.nobs[x] >= CE_MIN_SESS and len(self.pvol[x]) >= CE_MIN_SESS and float(np.median(self.pvol[x])) >= CE_MIN_VOL

    def _ce_medsd(self, x):
        p = par(x)
        s = self.ce_sd[p]
        if len(s) < CE_MIN_SESS:
            return None
        m = float(np.median(s))
        if x != p:
            r = self.ratio.get(x)
            return m * r if r else None
        return m

    def _ce_sizes(self, S, md):
        cls = defaultdict(list)
        for k in S:
            cls[CEGROUP[par(k)]].append(k)
        a = {k: 1.0 / (len(cls) * len(cls[CEGROUP[par(k)]])) for k in S}
        C = self._corr(S, CE_COV) if len(S) > 1 else None
        x = np.array([a[k] for k in S])
        pv = math.sqrt(max(float(x @ C @ x), 0.0)) if C is not None else 0.0
        idm = min(CE_IDM_CAP, 1.0 / pv) if pv > 0 else 1.0
        return {k: a[k] * idm * CE_TV_ELIG * CAPITAL / math.sqrt(252.0) / md[k] for k in S}

    def _ce_review(self, today):
        rep = {}
        for p in A20:
            mc = MICRO_A.get(p)
            if mc is not None and mc in self.F and self._ce_cand(mc, today) and self._ce_medsd(mc):
                rep[p] = mc
            elif p in self.F and self._ce_cand(p, today) and self._ce_medsd(p):
                rep[p] = p
        md = {x: self._ce_medsd(x) for x in rep.values()}
        S = sorted(rep.values())
        while True:
            while S:
                n = self._ce_sizes(S, md)
                low = [k for k in S if n[k] < CE_MIN_N]
                if not low:
                    break
                S.remove(sorted(low, key=lambda k: (n[k], -md[k], k))[0])
            byd = defaultdict(list)
            for k in S:
                byd[DRIVER[par(k)]].append(k)
            drop = []
            for d_, L in byd.items():
                if len(L) > CE_MAXD:
                    L = sorted(L, key=lambda k: (md[k], self.ce_first.get(k, today), k))
                    drop += L[CE_MAXD:]
            if not drop:
                break
            S = [k for k in S if k not in drop]
        return S

    def _ce(self, today, tnp, tpv, mday, tgt_sym, intents):
        V = self.vq["C"]
        if mday:
            self.Fm = {p: self._ce_sig(p) for p in A20}
        for p in A20:
            if self.var.get(p):
                self.ce_sd[p].append(math.sqrt(self.var[p]))
        if mday:
            S = self._ce_review(today)
            self.ce_active = set(S)
            if today.month == 1:
                self.ce_sets.append(f"{today:%Y-%m}:" + ".".join(S))
            self.cnt["ce_active_sum"] += len(S)
            self.cnt["ce_reviews"] += 1
        # rolls of held CE contracts
        for k in list(self.ce_held):
            hs = self.ce_held[k]
            q = V[hs]
            if q == 0:
                self.ce_held.pop(k, None)
                continue
            tg = tgt_sym.get(k)
            if tg is not None and tg != hs:
                if self._priced(tg) and self._priced(hs):
                    intents.append((None, hs, -q))
                    intents.append((None, tg, q))
                    V[hs] -= q
                    V[tg] += q
                    self.ce_held[k] = tg
                    self.cnt["ce_rolls"] += 1
                elif self._roll_date(k, hs.id.date) <= tnp:
                    if self._priced(hs):
                        intents.append((None, hs, -q))
                        V[hs] -= q
                    self.ce_held.pop(k, None)
                    self.cnt["ce_forced"] += 1
        keys = [k for k in CE_KEYS if self._ce_sig(par(k)) is not None and tgt_sym.get(k) is not None
                and self._priced(tgt_sym[k]) and self.ce_active is not None and k in self.ce_active]
        FP = {k: self.Fm.get(par(k)) for k in keys}
        keys = [k for k in keys if FP[k] is not None]
        tgt = {}
        if keys:
            groups = sorted(set(CEGROUP[par(k)] for k in keys))
            a = {k: 1.0 / (len(groups) * sum(1 for j in keys if CEGROUP[par(j)] == CEGROUP[par(k)])) for k in keys}
            C = self._corr(keys, CE_COV)
            xh = np.array([a[k] * np.sign(FP[k]) for k in keys])
            pv = math.sqrt(max(float(xh @ C @ xh), 0.0)) if C is not None else 0.0
            idm = min(CE_IDM_CAP, 1.0 / pv) if pv > 0 else 1.0
            kk = CE_TV / math.sqrt(252.0) * tpv * idm
            for k in keys:
                v = self.var.get(par(k))
                if k != par(k):
                    r = self.ratio.get(k)
                    v = v * r * r if (v and r) else None
                if not v or v <= 0:
                    continue
                n = a[k] * FP[k] * kk / math.sqrt(v)
                n1 = a[k] * kk / math.sqrt(v)
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                cap = CE_MAXN * tpv / pxn if pxn > 0 else 1e18
                n = max(-cap, min(cap, n))
                n1 = min(cap, n1)
                tgt[k] = n
                self.ce_p1[k] = n1
                self.ce_capq[k] = cap
        for k in CE_KEYS:
            sym = tgt_sym.get(k)
            hs = self.ce_held.get(k)
            cur_sym = hs if hs is not None else sym
            cur = V[cur_sym] if cur_sym is not None else 0.0
            t_ = tgt.get(k, 0.0)
            want = float(round(t_))
            if sym is None or not self._priced(sym):
                continue
            if hs is not None and hs != sym:
                continue
            if (not mday and cur != 0 and want != 0 and np.sign(want) == np.sign(cur)
                    and abs(cur) <= self.ce_capq.get(k, 1e18) and abs(cur) <= CE_RISKX * abs(want)):
                continue
            if want == cur:
                continue
            if abs(t_ - cur) > max(CE_BUF * (self.ce_p1.get(k, 0.0) if k in keys else 0.0), 0.5):
                intents.append((None, sym, want - cur))
                V[sym] += want - cur
                if want != 0:
                    self.ce_held[k] = sym
                else:
                    self.ce_held.pop(k, None)
                self.cnt["ce_trades"] += 1

    # ---------- report ----------
    def on_end_of_algorithm(self):
        try:
            _st.report(self)
        except Exception:
            self.log("ENDERR|" + traceback.format_exc()[-600:])


class TickSlip:
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation)
        except Exception:
            return 0.0


class CapFill(FutureFillModel):
    """DD-007: the fill price before slippage is capped to the traded high and low of the bar it fills on."""
    def __init__(self, algo):
        super().__init__()
        self.algo = algo

    def market_fill(self, asset, order):
        fill = super().market_fill(asset, order)
        try:
            if fill.status != OrderStatus.FILLED:
                return fill
            try:
                tb = asset.cache.get_data[TradeBar]()
            except Exception:
                tb = None
            if tb is None:
                self.algo.cnt["cap_nobar"] += 1
                return fill
            hi, lo = float(tb.high), float(tb.low)
            if not hi >= lo:
                self.algo.cnt["cap_badbar"] += 1
                return fill
            if (self.algo.time - tb.end_time).days > 4:
                self.algo.cnt["cap_stale"] += 1
            tick = float(asset.symbol_properties.minimum_price_variation)
            s = 1.0 if order.quantity > 0 else -1.0
            raw = float(fill.fill_price) - s * tick
            cl = min(max(raw, lo), hi)
            self.algo.cnt["cap_checked"] += 1
            if cl != raw:
                fill.fill_price = cl + s * tick
                self.algo.cnt["cap_n"] += 1
                self.algo.capd += (raw - cl) * s * abs(float(order.quantity)) * float(asset.symbol_properties.contract_multiplier)
        except Exception:
            self.algo.cnt["cap_err"] += 1
        return fill
