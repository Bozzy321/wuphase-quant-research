# =============================================================================================================
# WUPHASE CTA-BASE-002 V1 (one file, QC backtest). No ObjectStore. Touches no other project.
#
# FROZEN BEFORE THE FIRST RUN (28 Nov 2026). Nothing below is tuned on results.
#
# DATA DISCIPLINE
#   Discovery window: data from Jun 2009 (QC futures start) to 31 Dec 2022. END is hard coded.
#   Sealed time holdout: 1 Jan 2023 onward. Not run until this file's spec is frozen and hashed. Exposure note:
#     CTA-BASE-001 builds 3-6 and the V0 pilot printed whole-period money tables, so no period is pristine for CTA
#     returns in general; no result of the risk engine below has ever been seen on any period.
#   Sealed market holdout (never loaded by any WuPhase run): 6C 6S ZL ZM HO RB PL PA YM HE.
#   Walk-forward: the only fitted object (HAR weights, variant H) is refitted on 1 January each year from resolved
#     past observations only, and scored on that year.
#
# EXECUTION (fixes V0 defects D2-D7)
#   Own contract selection from the chain: liquid cycle months only; roll 5 business days before first notice
#   (rates, metals, grains) or before expiry (everything else). One decision per day at 19:00 New York, after every
#   market's daily bar. A contract with no price is never ordered. Every fill is reconciled by an independent ledger.
#
# SIGNAL (same in every variant): CTA-BASE-001's forecast. f_h = (P_t - P_{t-h}) / (sigma_pts sqrt h), h = 20, 60,
#   130, 260 on the back-adjusted series; F = clip(1.568 x mean f_h, +/-2). sigma_pts from the baseline EWMA (com 60).
# SIZING: equal risk per asset class then per market, IDM = 1/sqrt(x'Cx) capped 2.5 (C: 252 sessions), 10% annual
#   target at |F| = 1, 2x notional cap per market, 10% buffer. The daily $ risk per contract that divides the target
#   is the ONLY thing that differs by VARIANT:
#     B   baseline: EWMA of squared $ changes, centre of mass 60 (CTA-BASE-001)
#     S   sigma*: equal-weight mean of EWMA variances with half-lives 1, 5, 10, 21 sessions (all updated every session)
#     SA  adverse sigma*: the same four horizons on moves against the position only (2 x semi-variance), floored at
#         half of sigma* so a one-way trend cannot produce an unbounded position
#     H   HAR walk-forward forecast of the next 21 sessions' variance (refitted yearly, past only)
#
# REGISTERED TESTS
#   R1  forecasting (all variants print it): QLIKE of the next 5 and 21 sessions' realised variance, S and H against B,
#       per market-year. PASS: mean yearly difference < 0, t <= -2 across years, negative in 2010-2015 and 2016-2022.
#       REJECTED: mean > 0 and t >= 2. Otherwise INCONCLUSIVE.
#   R2  sizing (compare the four runs): yearly return difference against B, same rule; plus winner capture (top 10% of
#       position episodes' share of positive P&L) and giveback. No variant is promoted on CAGR alone.
#   R3  volatility shape (exploratory, measurement only): for |F| >= 1, trend-aligned forward 21-session move in
#       volatility units when weekly vol is above monthly (expanding) against below (calming).
#   R4  correlation shock (exploratory, measurement only): mean pairwise correlation over 21 sessions minus over 126,
#       against the book's forward 21-session return.
# Output goes to runtime statistics (QC's 100 KB log cap is not used).
# =============================================================================================================
from AlgorithmImports import *
import math
import time as _time
import traceback
from collections import defaultdict, deque, Counter
from datetime import datetime, timedelta

import numpy as np

VERSION = "WuPhase CTA-BASE-002 V1 (28 Nov 2026)"
VARIANT = "B"
START, END = (2009, 6, 1), (2022, 12, 31)
MARKETS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
           "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
PHYSICAL = {"rates", "metals", "ags"}
CYCLE = {"ES": (3, 6, 9, 12), "NQ": (3, 6, 9, 12), "RTY": (3, 6, 9, 12), "NKD": (3, 6, 9, 12),
         "ZT": (3, 6, 9, 12), "ZF": (3, 6, 9, 12), "ZN": (3, 6, 9, 12), "ZB": (3, 6, 9, 12),
         "6E": (3, 6, 9, 12), "6J": (3, 6, 9, 12), "6B": (3, 6, 9, 12), "6A": (3, 6, 9, 12),
         "GC": (2, 4, 6, 8, 10, 12), "SI": (3, 5, 7, 9, 12), "HG": (3, 5, 7, 9, 12),
         "CL": tuple(range(1, 13)), "NG": tuple(range(1, 13)),
         "ZW": (3, 5, 7, 9, 12), "ZC": (3, 5, 7, 9, 12), "ZS": (1, 3, 5, 7, 11)}
NEXT_MONTH_CONTRACT = {"CL", "NG"}          # expiry falls in the month before the contract month
ROLL_BDAYS = 5
SPEEDS = (20, 60, 130, 260)
_E = math.sqrt(2.0 / math.pi)
SCALE_MAIN = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS for b in SPEEDS)) / len(SPEEDS))
CLIP, TARGET_VOL, IDM_CAP, MAX_NOTIONAL, BUFFER = 2.0, 0.10, 2.5, 2.0, 0.10
HL = (1, 5, 10, 21)
ALPHA = [1.0 - 0.5 ** (1.0 / h) for h in HL]
A_BASE = 1.0 / 61.0
MIN_OBS = 120
FC_H = (5, 21)
COV_N = 252
CAPITAL = 10_000_000
GROUP_OF = {tk: g for g, L in MARKETS.items() for tk in L}
HALF1, HALF2 = range(2010, 2016), range(2016, 2023)


def qlike(y, f):
    if not (y > 0 and f > 0):
        return None
    x = y / f
    return x - math.log(x) - 1.0


def tstat(xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    if len(xs) < 3:
        return float("nan"), float("nan"), len(xs)
    a = np.array(xs)
    sd = a.std(ddof=1)
    return float(a.mean()), float(a.mean() / (sd / math.sqrt(len(a)))) if sd > 0 else float("nan"), len(a)


def verdict(by_year):
    """Registered rule (R1, R2): yearly series of differences (negative = better than baseline)."""
    m, t, n = tstat(list(by_year.values()))
    h1 = [v for y, v in by_year.items() if y in HALF1]
    h2 = [v for y, v in by_year.items() if y in HALF2]
    m1 = float(np.mean(h1)) if h1 else float("nan")
    m2 = float(np.mean(h2)) if h2 else float("nan")
    if np.isfinite(t) and m < 0 and t <= -2 and m1 < 0 and m2 < 0:
        v = "PASS"
    elif np.isfinite(t) and m > 0 and t >= 2:
        v = "REJECTED"
    else:
        v = "INCONCLUSIVE"
    return f"{v} mean {m:+.4f} t {t:+.2f} n {n} halves {m1:+.4f}/{m2:+.4f}"


class Risk:
    """Multi-horizon risk for one market, in $ per contract per session. Every horizon updates every session."""
    def __init__(self):
        self.v, self.d, self.u = [None] * 4, [None] * 4, [None] * 4
        self.vb, self.n = None, 0
        self.r2 = deque(maxlen=21)

    def update(self, r):
        q = r * r
        dn = 2 * q if r < 0 else (q if r == 0 else 0.0)
        up = 2 * q if r > 0 else (q if r == 0 else 0.0)
        for i, a in enumerate(ALPHA):
            self.v[i] = q if self.v[i] is None else (1 - a) * self.v[i] + a * q
            self.d[i] = dn if self.d[i] is None else (1 - a) * self.d[i] + a * dn
            self.u[i] = up if self.u[i] is None else (1 - a) * self.u[i] + a * up
        self.vb = q if self.vb is None else (1 - A_BASE) * self.vb + A_BASE * q
        self.r2.append(q)
        self.n += 1

    def star(self):
        return float(np.mean(self.v))

    def adverse(self, sign):
        """Variance of moves against the position, floored at a quarter of sigma*'s variance (half its volatility)."""
        x = float(np.mean(self.d if sign > 0 else self.u))
        return max(x, 0.25 * self.star())

    def har_x(self):
        r = list(self.r2)
        return np.array([1.0, r[-1], float(np.mean(r[-5:])), float(np.mean(r))])

    def shape(self):
        return 0.5 * math.log(self.v[1] / self.v[3]) if self.v[1] and self.v[3] else 0.0


class Forecasts:
    """Walk-forward forecast scoring for one market (R1). Forecasts made at t are scored only after h more sessions;
    HAR weights are refitted on 1 January from resolved pairs only."""
    def __init__(self):
        self.pend = []
        self.XtX = {h: np.zeros((4, 4)) for h in FC_H}
        self.Xty = {h: np.zeros(4) for h in FC_H}
        self.nfit = {h: 0 for h in FC_H}
        self.beta = {h: None for h in FC_H}
        self.acc = defaultdict(lambda: [0.0, 0.0, 0.0, 0, 0.0, 0.0, 0])   # qB qS n | qB_h qH nH (per year, h)
        self.fallback = 0
        self.year = None

    def har(self, h, x, vb):
        b = self.beta[h]
        if b is None:
            return None
        f = float(x @ b)
        if f <= 0:
            self.fallback += 1
            return vb
        return f

    def step(self, r, risk, year):
        q = r * r
        keep = []
        for p in self.pend:
            p[0] += q
            p[1] += 1
            if p[1] < p[2]:
                keep.append(p)
                continue
            y = p[0] / p[2]
            h, yr, fB, fS, fH, x = p[2], p[3], p[4], p[5], p[6], p[7]
            a = self.acc[(yr, h)]
            lb, ls = qlike(y, fB), qlike(y, fS)
            if lb is not None and ls is not None:
                a[0] += lb
                a[1] += ls
                a[2] += 1
                if fH is not None:
                    lh = qlike(y, fH)
                    if lh is not None:
                        a[3] += lb
                        a[4] += lh
                        a[5] += 1
            self.XtX[h] += np.outer(x, x)
            self.Xty[h] += x * y
            self.nfit[h] += 1
        self.pend = keep
        if self.year is not None and year != self.year:
            for h in FC_H:
                if self.nfit[h] >= 250:
                    try:
                        self.beta[h] = np.linalg.solve(self.XtX[h] + 1e-12 * np.eye(4) * np.trace(self.XtX[h]), self.Xty[h])
                    except Exception:
                        pass
        self.year = year
        risk.update(r)
        if risk.n >= MIN_OBS and len(risk.r2) == 21:
            x = risk.har_x()
            for h in FC_H:
                self.pend.append([0.0, 0, h, year, risk.vb, risk.star(), self.har(h, x, risk.vb), x])


class CtaBase002V1(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(CAPITAL)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.t0 = _time.time()
        self.errors = []
        self.F, self.tk_of = {}, {}
        for tk in GROUP_OF:
            try:
                f = self.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                                    data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0)
                f.set_filter(0, 400)
                self.F[tk] = f
                self.tk_of[f.symbol] = tk
            except Exception as ex:
                self.errors.append(f"add_future {tk}: {str(ex)[:120]}")
        self.set_security_initializer(self._init_sec)
        self.mult = {}
        self.px = {tk: deque(maxlen=270) for tk in self.F}
        self.last_bar = {}
        self.risk = {tk: Risk() for tk in self.F}
        self.fc = {tk: Forecasts() for tk in self.F}
        self.sig = {}
        self.chain = {tk: [] for tk in self.F}
        self.held = {}
        self.z = deque(maxlen=COV_N)
        self.zday = {}
        self.updated = False
        # R3
        self.shape_pend = defaultdict(list)
        self.shape_acc = defaultdict(lambda: [0.0, 0, 0.0, 0])
        # ledger and attribution
        self.pos, self.mark = defaultdict(float), {}
        self.ledger, self.pnl_mkt = 0.0, defaultdict(float)
        self.fees, self.fill_ticks = 0.0, []
        self.order_ref = {}
        self.cnt = Counter()
        self.expired = []
        self.eq = []
        self.shock = []
        self.ep = {}
        self.episodes = []
        self.led_diff = []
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

    def _contract_month(self, tk, exp):
        if tk in NEXT_MONTH_CONTRACT:
            return (exp.year + (exp.month // 12), exp.month % 12 + 1)
        return (exp.year, exp.month)

    def _roll_date(self, tk, exp):
        y, m = self._contract_month(tk, exp)
        if GROUP_OF[tk] in PHYSICAL:
            first = np.datetime64(f"{y:04d}-{m:02d}-01")
            fnd = np.busday_offset(first, -1, roll="forward")
            return np.busday_offset(fnd, -ROLL_BDAYS, roll="backward")
        return np.busday_offset(np.datetime64(exp.date()), -ROLL_BDAYS, roll="backward")

    def _target(self, tk, today):
        best = None
        for sym, exp in self.chain[tk]:
            if self._contract_month(tk, exp)[1] not in CYCLE[tk]:
                continue
            if self._roll_date(tk, exp) <= today:
                continue
            if best is None or exp < best[1]:
                best = (sym, exp)
        return best

    # ---------- data ----------
    def on_order_event(self, oe):
        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:
            return
        try:
            sym, q, px = oe.symbol, float(oe.fill_quantity), float(oe.fill_price)
            fee = float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
            m = self._m(sym)
            mk = self.mark.get(sym, float(self.securities[sym].price))
            tk = self.tk_of.get(sym.canonical, "?")
            d = q * (mk - px) * m - fee
            self.ledger += d
            self.pnl_mkt[tk] += d
            self.mark[sym] = mk
            self.pos[sym] += q
            self.fees += fee
            ref = self.order_ref.pop(oe.order_id, None)
            t = float(self.securities[sym].symbol_properties.minimum_price_variation)
            if ref is not None and t > 0:
                self.fill_ticks.append(abs(px - ref) / t)
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def on_data(self, data):
        try:
            for sym in list(self.pos.keys()):
                if data.bars.contains_key(sym):
                    c = float(data.bars[sym].close)
                    if sym in self.mark and self.pos[sym] != 0:
                        d = self.pos[sym] * (c - self.mark[sym]) * self._m(sym)
                        self.ledger += d
                        self.pnl_mkt[self.tk_of.get(sym.canonical, "?")] += d
                    self.mark[sym] = c
            for kv in data.future_chains:
                tk = self.tk_of.get(kv.key)
                if tk is not None:
                    self.chain[tk] = [(c.symbol, c.expiry) for c in kv.value]
            for tk, f in self.F.items():
                cs = f.symbol
                if not data.bars.contains_key(cs):
                    continue
                b = data.bars[cs]
                if self.last_bar.get(tk) == b.end_time:
                    continue
                self.last_bar[tk] = b.end_time
                self._market_update(tk, float(b.close), b.end_time)
        except Exception:
            self.errors.append(traceback.format_exc()[-500:])

    def _market_update(self, tk, c, t):
        if tk not in self.mult:
            m = self._m(self.F[tk].symbol)
            if not (m > 0):
                return
            self.mult[tk] = m
        m = self.mult[tk]
        P = self.px[tk]
        R = self.risk[tk]
        if P:
            r = (c - P[-1]) * m
            vb_prev = R.vb
            self.fc[tk].step(r, R, t.year)
            if vb_prev and vb_prev > 0:
                self.zday.setdefault(t.date(), {})[tk] = r / math.sqrt(vb_prev)
            # R3 resolution
            keep = []
            for e in self.shape_pend[tk]:
                e[0] -= 1
                if e[0] > 0:
                    keep.append(e)
                    continue
                fwd = e[1] * (c - e[2]) * m / (e[3] * math.sqrt(21))
                a = self.shape_acc[(e[4], e[5])]
                a[0] += fwd
                a[1] += 1
            self.shape_pend[tk] = keep
        P.append(c)
        self.updated = True
        F = None
        if R.n >= MIN_OBS and len(P) > SPEEDS[-1] and R.vb and R.vb > 0:
            sp = math.sqrt(R.vb) / m
            fs = [(P[-1] - P[-1 - h]) / (sp * math.sqrt(h)) for h in SPEEDS]
            F = max(-CLIP, min(CLIP, SCALE_MAIN * float(np.mean(fs))))
            if abs(F) >= 1.0:
                self.shape_pend[tk].append([21, float(np.sign(F)), c, math.sqrt(R.vb), t.year, R.shape() > 0])
        self.sig[tk] = F

    # ---------- the daily decision ----------
    def _decide(self):
        if not self.updated:
            return
        self.updated = False
        try:
            self._decide_inner()
        except Exception:
            self.errors.append(traceback.format_exc()[-500:])

    def _corr(self, keys, n):
        rows = list(self.z)[-n:]
        if len(rows) < max(20, n // 2):
            return None
        Z = np.array([[r.get(k, 0.0) for k in keys] for r in rows])
        with np.errstate(all="ignore"):
            C = np.corrcoef(Z.T)
        C = np.where(np.isfinite(C), C, 0.0)
        np.fill_diagonal(C, 1.0)
        return C

    def _decide_inner(self):
        today = self.time.date()
        tnp = np.datetime64(today)
        # z rows for correlation: one row per bar date seen
        for d in sorted(k for k in self.zday if k <= today):
            self.z.append(self.zday.pop(d))
        tpv = float(self.portfolio.total_portfolio_value)
        lean = tpv - CAPITAL
        self.led_diff.append(abs(lean - self.ledger))
        self.eq.append((today, tpv))
        for kv in self.portfolio:
            h = kv.value
            if h.quantity != 0 and h.symbol.security_type == SecurityType.FUTURE and h.symbol.id.date.date() < today:
                self.expired.append(f"{h.symbol.value} {today}")
        # 1. contract management: roll held contracts into the target, never into an unpriced contract
        tgt_sym = {}
        for tk in self.F:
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
                    self.market_order(hs, -q, tag=f"roll out {tk}")
                    self.market_order(tgt_sym[tk], q, tag=f"roll in {tk}")
                    self.held[tk] = tgt_sym[tk]
                    self.cnt["rolls"] += 1
                else:
                    if self._roll_date(tk, hs.id.date) <= tnp:
                        if self._priced(hs):
                            self.market_order(hs, -q, tag=f"forced flat {tk}")
                        self.held.pop(tk, None)
                        self.cnt["forced_flat_unpriced"] += 1
                    else:
                        self.cnt["roll_wait_unpriced"] += 1
        # 2. targets
        keys = [tk for tk in self.F if self.sig.get(tk) is not None and tgt_sym.get(tk) is not None
                and self._priced(tgt_sym[tk])]
        for tk in self.F:
            if self.sig.get(tk) is not None and tk not in keys:
                self.cnt["signal_no_priced_contract"] += 1
        tgt = {tk: 0.0 for tk in self.F}
        if keys:
            groups = sorted(set(GROUP_OF[k] for k in keys))
            a = {k: 1.0 / (len(groups) * sum(1 for j in keys if GROUP_OF[j] == GROUP_OF[k])) for k in keys}
            C = self._corr(keys, COV_N)
            xh = np.array([a[k] * np.sign(self.sig[k]) for k in keys])
            pv = math.sqrt(max(float(xh @ C @ xh), 0.0)) if C is not None else 0.0
            idm = min(IDM_CAP, 1.0 / pv) if pv > 0 else 1.0
            kk = TARGET_VOL / math.sqrt(252.0) * tpv * idm
            for k in keys:
                R, F = self.risk[k], self.sig[k]
                if VARIANT == "S":
                    v = R.star()
                elif VARIANT == "SA":
                    v = R.adverse(np.sign(F))
                elif VARIANT == "H":
                    v = self.fc[k].har(21, R.har_x(), R.vb) if len(R.r2) == 21 else None
                    v = v if v else R.vb
                else:
                    v = R.vb
                if not v or v <= 0:
                    continue
                n = a[k] * F * kk / math.sqrt(v)
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                if pxn > 0:
                    cap = MAX_NOTIONAL * tpv / pxn
                    n = max(-cap, min(cap, n))
                tgt[k] = n
            # R4 measurement
            Cs, Cl = self._corr(keys, 21), self._corr(keys, 126)
            if Cs is not None and Cl is not None and len(keys) > 2:
                iu = np.triu_indices(len(keys), 1)
                self.shock.append((len(self.eq) - 1, float(Cs[iu].mean() - Cl[iu].mean())))
        # 3. orders in the target contract
        for tk in self.F:
            sym = tgt_sym.get(tk)
            hs = self.held.get(tk)
            cur_sym = hs if hs is not None else sym
            cur = float(self.portfolio[cur_sym].quantity) if cur_sym is not None else 0.0
            want = float(round(tgt[tk]))
            if sym is None or not self._priced(sym):
                continue
            if hs is not None and hs != sym:
                continue                                  # waiting for a priced roll
            if want == cur:
                self._episode(tk, want)
                continue
            if abs(tgt[tk] - cur) > max(BUFFER * abs(tgt[tk]), 0.5) or np.sign(want) != np.sign(cur):
                o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")
                try:
                    self.order_ref[o.order_id] = float(self.securities[sym].price)
                except Exception:
                    pass
                if want != 0:
                    self.held[tk] = sym
                else:
                    self.held.pop(tk, None)
                self._episode(tk, want)
            else:
                self._episode(tk, cur)

    def _episode(self, tk, q):
        s = int(np.sign(q))
        e = self.ep.get(tk)
        cum = self.pnl_mkt[tk]
        if e is not None:
            e[2] = max(e[2], cum - e[1])
            if s != e[0]:
                self.episodes.append((tk, e[0], cum - e[1], e[2], len(self.eq) - e[3]))
                e = None
                self.ep.pop(tk, None)
        if e is None and s != 0:
            self.ep[tk] = [s, cum, 0.0, len(self.eq)]

    # ---------- results ----------
    def on_end_of_algorithm(self):
        st = self.set_runtime_statistic
        try:
            for tk, e in list(self.ep.items()):
                cum = self.pnl_mkt[tk]
                self.episodes.append((tk, e[0], cum - e[1], max(e[2], cum - e[1]), len(self.eq) - e[3]))
            E = np.array([v for _, v in self.eq])
            D = [d for d, _ in self.eq]
            ret = E[1:] / E[:-1] - 1 if len(E) > 2 else np.array([0.0])
            yrs = max((D[-1] - D[0]).days / 365.25, 1e-9)
            dd = float((E / np.maximum.accumulate(E) - 1).min())
            st("A run", f"{VERSION} variant {VARIANT}; {D[0]} to {D[-1]}; decisions {len(E)}; errors {len(self.errors)}; {_time.time() - self.t0:,.0f}s")
            st("A perf", f"CAGR {100 * ((E[-1] / E[0]) ** (1 / yrs) - 1):+.2f}% vol {100 * ret.std() * math.sqrt(252):.2f}% "
               f"Sharpe {ret.mean() / ret.std() * math.sqrt(252) if ret.std() > 0 else float('nan'):.2f} maxDD {100 * dd:.1f}% "
               f"fees {self.fees:,.0f} final {E[-1]:,.0f}")
            yr = defaultdict(lambda: 1.0)
            for (d, _), r in zip(self.eq[1:], ret):
                yr[d.year] *= 1 + r
            self.yearly = {y: v - 1 for y, v in yr.items()}
            st("A years", " ".join(f"{y}:{100 * v:+.1f}" for y, v in sorted(self.yearly.items())))
            g = defaultdict(float)
            for tk, v in self.pnl_mkt.items():
                g[GROUP_OF.get(tk, "?")] += v
            st("A class $k", " ".join(f"{k}:{v / 1e3:+,.0f}" for k, v in sorted(g.items())))
            mk = sorted(self.pnl_mkt.items(), key=lambda kv: kv[1])
            st("A mkts $k", " ".join(f"{k}:{v / 1e3:+,.0f}" for k, v in mk))
            ep = sorted(self.episodes, key=lambda e: -e[2])
            pos = [e[2] for e in ep if e[2] > 0]
            top = ep[:max(1, len(ep) // 10)]
            gb = [(e[3] - e[2]) / e[3] for e in ep if e[3] > 0 and e[2] > 0]
            st("A winners", f"episodes {len(ep)}; top10% share of positive P&L {sum(max(e[2], 0) for e in top) / max(sum(pos), 1):.3f}; "
               f"net P&L top10% {sum(e[2] for e in top) / 1e3:,.0f}k rest {sum(e[2] for e in ep[len(top):]) / 1e3:,.0f}k; "
               f"median giveback of winners {np.median(gb) if gb else float('nan'):.3f}; long-lived (>126 decisions) P&L "
               f"{sum(e[2] for e in ep if e[4] > 126) / 1e3:,.0f}k")
            ft = np.array(self.fill_ticks) if self.fill_ticks else np.array([np.nan])
            ld = np.array(self.led_diff) if self.led_diff else np.array([0.0])
            st("A exec", f"{dict(self.cnt)}; expired {len(self.expired)} {self.expired[:2]}; fill ticks median {np.nanmedian(ft):.1f} "
               f"p90 {np.nanpercentile(ft, 90):.1f}; ledger diff final {ld[-1]:,.0f} max {ld.max():,.0f}")
            # R1
            for h in FC_H:
                dS, dH = defaultdict(list), defaultdict(list)
                win, tot, fb = 0, 0, 0
                for tk, fc in self.fc.items():
                    fb += fc.fallback
                    for (y, hh), a in fc.acc.items():
                        if hh != h or a[2] < 20:
                            continue
                        dS[y].append(a[1] / a[2] - a[0] / a[2])
                        win += int(a[1] < a[0])
                        tot += 1
                        if a[5] >= 20:
                            dH[y].append(a[4] / a[5] - a[3] / a[5])
                yS = {y: float(np.mean(v)) for y, v in dS.items()}
                yH = {y: float(np.mean(v)) for y, v in dH.items()}
                st(f"R1 h{h} S-B", verdict(yS) + f"; market-years S better {win}/{tot}")
                st(f"R1 h{h} H-B", verdict(yH) + f"; HAR fallbacks {fb}")
            permk = []
            for tk, fc in self.fc.items():
                s = [a[1] / a[2] - a[0] / a[2] for (y, hh), a in fc.acc.items() if hh == 21 and a[2] >= 20]
                permk.append(f"{tk}:{np.mean(s):+.3f}" if s else f"{tk}:na")
            st("R1 h21 by market S-B", " ".join(permk))
            # R3
            diff = {}
            for y in sorted(set(k[0] for k in self.shape_acc)):
                a1, a0 = self.shape_acc[(y, True)], self.shape_acc[(y, False)]
                if a1[1] >= 30 and a0[1] >= 30:
                    diff[y] = a1[0] / a1[1] - a0[0] / a0[1]
            n1 = sum(v[1] for k, v in self.shape_acc.items() if k[1])
            n0 = sum(v[1] for k, v in self.shape_acc.items() if not k[1])
            m, t, n = tstat(list(diff.values()))
            st("R3 shape", f"expanding minus calming fwd 21 (vol units): mean {m:+.4f} t {t:+.2f} years {n} "
               f"halves {np.mean([v for y, v in diff.items() if y in HALF1]):+.4f}/{np.mean([v for y, v in diff.items() if y in HALF2]):+.4f}; "
               f"obs expanding {n1} calming {n0} (overlapping daily)")
            # R4
            if len(self.shock) > 100:
                eqv = E
                xs, ys = [], []
                for i, s in self.shock:
                    if i + 21 < len(eqv):
                        xs.append(s)
                        ys.append(eqv[i + 21] / eqv[i] - 1)
                xs, ys = np.array(xs), np.array(ys)
                hi = xs >= np.quantile(xs, 0.8)
                st("R4 corr shock", f"corr(shock, fwd21) {np.corrcoef(xs, ys)[0, 1]:+.3f}; fwd21 mean top quintile "
                   f"{100 * ys[hi].mean():+.2f}% rest {100 * ys[~hi].mean():+.2f}%; n {len(xs)} (overlapping)")
            st("Z err", self.errors[0][-300:] if self.errors else "none")
        except Exception:
            st("Z end error", traceback.format_exc()[-400:])


class TickSlip:
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation)
        except Exception:
            return 0.0
