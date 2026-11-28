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
# CTA-BASE-003 C1 adds two corrections, each behind a flag (both False reproduces frozen B exactly):
#   DATAFIX  The OPEN_INTEREST continuous series is flat on 20% of FX sessions and 12% of SI sessions because LEAN maps
#            to thin off-cycle contracts. With DATAFIX the forecast and risk series are built from day-on-day changes of
#            the contract our own roll rule selects (liquid cycle months, the contract we trade). On a roll the change
#            is still measured on the outgoing contract, so no roll gap enters the series. A day with no bar for that
#            contract adds nothing (no invented flat day); the next bar carries the whole move.
#   BUFFIX   Frozen B traded whenever the rounded target changed sign, bypassing the buffer, and sized the buffer as
#            10% of the current target (which shrinks to nothing near F = 0). With BUFFIX the buffer is 10% of the
#            position the market would hold at |F| = 1 (the spec's own sizing unit), floor 0.5 contract, applied the
#            same way whatever the sign. The 10% is the frozen spec's number; nothing is retuned.
# ============================== L2 PROTOCOL (frozen before any L2 output was seen) ==============================
# Data, forecast, risk sizing, execution and every portfolio control are the corrected base (DATAFIX + BUFFIX).
# UNITS  U0 = daily price sigma at entry (EWMA com 60) x sqrt 21, fixed for the trade: all trade-progress measures.
#        Current sigma keeps governing sizing and portfolio risk. Progress = s (P - P_entry) / U0. Pullback = (best
#        progress - progress). Adverse = -progress. Age = sessions of that market since the entry decision.
# STATES young: from entry until graduation. Graduation (persistent until the position is closed): the first session
#        with age >= 21 and progress >= LVL. No demotion after pullbacks.
# A1a    young and progress <= -LVL: mandatory exit at the next decision.
# A1b    young and pullback >= LVL: mandatory exit at the next decision.
# RE-ENTRY after any mandatory exit (A1 or A2 slow exit): a same-direction position may not open until either the
#        combined forecast F has had the opposite sign at a session (a new observation episode), or price has made a
#        new extreme beyond the exited trade's best price in that direction. Opposite-direction positions follow the
#        base rule.
# SLOW   Fs = clip(SCALE_SLOW x mean(f130, f260), +/-2), SCALE_SLOW from the same formula as SCALE_MAIN.
# A2D    established: direction governed by Fs. Mandatory exit when sign(Fs) differs from the position. Magnitude =
#        max(|F| if F agrees else 0, FLOOR). So when F approaches zero or flips while Fs supports the trade, the
#        position holds FLOOR forecast units in the trade's direction (never mechanically zero).
# A2S    established: direction from F as in the base (a sign change of F reverses as usual). Magnitude = max(|F|,
#        |Fs| if Fs agrees else 0): exposure does not shrink when only the fast components fade.
# A2DS   established: direction governed by Fs (exit as A2D); magnitude = max(|F| if F agrees else 0, |Fs|, FLOOR).
# A3     A1b + A2DS. Sensitivity: A3 with LVL 0.5 and 2.0, reported as robustness only (LVL 1.0 is the candidate).
# SIZE   n = a_class x signed policy forecast x k / sigma (same formula, same IDM from policy directions, same 2.5 IDM
#        cap, 2x notional cap, 10% buffer). Mandatory exits ignore the buffer. All other controls unchanged.
# MEASUREMENT (BASE run, no trading effect)
#  M1 entry qualification: virtual observation episodes start at every sign change of F and end at the next one. For
#     theta 0, 0.5, 1.0 a virtual trade enters at the first session in the episode with s F >= theta (close of that
#     session) and exits at the episode end, so only entry differs. Units: U0 of the episode start. Costs: per side
#     2 ticks (measured median fill deviation; 1 tick also shown) + the market's measured fee per contract; each
#     roll = 2 sides. Cohort: top 5% of theta-0 trades by gross move. Episodes that never qualify are reported.
#  M2 incremental lifecycle P&L by age band 0-5, 6-20, 21-60, 61-130, 131+ for every trade (survivors counted at
#     each band start), net and gross, episode- and session-weighted, all trades / top-5% cohort / the rest, by year.
#  M3 medium exit counterfactuals on the same entries: exit at age 60; exit when f60 first opposes the trade. Exit
#     cost = 2 ticks + fee per contract. Incremental value of continuation = actual - counterfactual.
#  M4 trades reaching age 60: from age 60 to exit, actual gross vs constant contracts (CC), constant risk (CR:
#     contracts x sigma60/sigma_t) and frozen forecast (CF: CR x portfolio factor_t / factor60, factor = class weight x
#     target x IDM x notional-cap ratio). Vol effect = CR - CC; portfolio effect = CF - CR; forecast effect (incl.
#     buffer and rounding) = actual gross - CF; costs; post-exit 63-session move at age-60 contracts.
#     Groups: progress at 60 in U0 (<1, 1-3, 3+) and the earlier current-vol 3+ selection (the 47).
#  M5 maturity x pullback interaction: forward 21 and 63 session market move in U0 by state (young age <= 20 vs
#     established) and pullback (<0.5 vs 1-2 U0); per-year difference-in-differences, t across years (years are the
#     independent units: absorbs overlap and cross-market dependence); also a 21-session spaced sample.
# L1 adds lifecycle MEASUREMENT only (no trading effect). Buckets registered before the first run, not tuned:
#   age since entry (sessions): 0-5, 6-20, 21-60, 61-130, 131+ (the signal horizons)
#   open profit, peak profit and correction from peak in monthly vol units (daily sigma x sqrt 21, current sigma):
#   profit <0, 0-1, 1-3, 3+; peak <1, 1-3, 3+; correction <0.5, 0.5-1, 1-2, 2+
#   forward outcomes are the MARKET path in the position's direction from that session (21 and 63 sessions), whether
#   or not the position is still held: mean move, +1 before -1 first hit, and a new favourable extreme within 63.
#   confirmation grid for failed starts (max signed F within 10 sessions of entry): 0.25, 0.5, 1.0, all reported.
# V1-D adds measurement only (PATH-A anatomy, ATTRIBUTION, execution distribution, ledger reconciliation, FX/SI data
# check). With VARIANT B and SIGNAL MAIN it must reproduce V1-B's trades exactly (final equity 15,606,925).
# =============================================================================================================
from AlgorithmImports import *
import math
import time as _time
import traceback
from collections import defaultdict, deque, Counter
from datetime import datetime, timedelta

import numpy as np

VERSION = "WuPhase CTA-LIFE L2 (lifecycle protocol, frozen 28 Nov 2026)"
POLICY = "BASE"                 # BASE (corrected multi-horizon) | A1a | A1b | A2D | A2S | A2DS | A3 (= A1b + A2DS)
LVL = 1.0                       # probation and graduation level in fixed-at-entry monthly vol units (sensitivity 0.5, 2.0)
FLOOR = 0.5                     # established hold floor in forecast units (A2D, A2DS)
OUT = 0                         # output part: 1 entry study, 2 lifecycle attribution, 3 mature winners + cohort, 4 policy summary
BASE_COHORT = []                # fixed baseline top-5% cohort: (market, entry yyyymmdd, exit yyyymmdd, base window P&L), filled from the BASE run
SPEEDS_SLOW = (130, 260)
DATAFIX = True                 # True: forecast and risk series built from the liquid contract our own roll rule selects
BUFFIX = True                  # True: buffer = 10% of the market's |F|=1 position (floor 0.5 contract), no sign override
VARIANT = "B"
SIGNAL = "MAIN"                 # MAIN (frozen B) or S20 / S60 / S130 / S260 (CTA-SPEED single horizons)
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
SCALE_ONE = 1.0 / _E
SCALE_MAIN = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS for b in SPEEDS)) / len(SPEEDS))
SCALE_SLOW = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS_SLOW for b in SPEEDS_SLOW)) / len(SPEEDS_SLOW))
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
        self.cc, self.cc_prev, self.sigc, self.p1 = {}, {}, {}, {}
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
        # ---- diagnostics (measurement only; no trading effect) ----
        self.nsess, self.fage, self.fsg = Counter(), {}, {}
        self.ep_x, self.ep_rec, self.post, self.last_exit = {}, [], defaultdict(list), {}
        self.fees_mkt, self.slip_mkt, self.roll_mkt = defaultdict(float), defaultdict(float), defaultdict(float)
        self.dev, self.order_kind = defaultdict(list), {}
        self.gap_hist, self.upd, self.upd_hist = [], 0, []
        self.dchk = defaultdict(Counter)
        self.tickc, self.qmis = 0.0, []
        self.lcp = defaultdict(list)
        self.sigs, self.f60, self.block, self.force = {}, {}, {}, set()
        self.vobs, self.vtr, self.vid = {}, [], 0
        self.pfe, self.ctr = {}, Counter()
        self.m5p = defaultdict(list)
        self.m5a = defaultdict(lambda: [0, 0.0, 0, 0.0])
        self.m4post = defaultdict(list)
        self.pnl_hist = defaultdict(list)
        self.p1s = defaultdict(list)
        self.lca = defaultdict(lambda: [0, 0.0, 0, 0.0, 0, 0, 0, 0])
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
            self.ctr[tk] += abs(q)
            ref = self.order_ref.pop(oe.order_id, None)
            t = float(self.securities[sym].symbol_properties.minimum_price_variation)
            if ref is not None and t > 0:
                self.fill_ticks.append(abs(px - ref) / t)
            try:
                kind = self.order_kind.pop(oe.order_id, "trade")
                self.fees_mkt[tk] += fee
                if ref is not None and t > 0:
                    self.dev[kind].append(abs(px - ref) / t)
                    sl = (px - ref) * q * m
                    self.slip_mkt[tk] += sl
                    self.tickc += t * abs(q) * m
                    if kind == "roll":
                        self.roll_mkt[tk] += sl + fee
                elif kind == "roll":
                    self.roll_mkt[tk] += fee
            except Exception:
                pass
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])

    def on_data(self, data):
        try:
            for sym in list(self.pos.keys()):
                if data.bars.contains_key(sym):
                    c = float(data.bars[sym].close)
                    if sym in self.mark and self.pos[sym] != 0:
                        try:
                            tkd = self.tk_of.get(sym.canonical, "?")
                            self.dchk[tkd]["held_bars"] += 1
                            self.dchk[tkd]["held_zero_chg"] += int(c == self.mark[sym])
                            self.dchk[tkd]["held_zero_vol"] += int(float(data.bars[sym].volume) <= 0)
                        except Exception:
                            pass
                        d = self.pos[sym] * (c - self.mark[sym]) * self._m(sym)
                        self.ledger += d
                        self.pnl_mkt[self.tk_of.get(sym.canonical, "?")] += d
                    self.mark[sym] = c
            for kv in data.future_chains:
                tk = self.tk_of.get(kv.key)
                if tk is not None:
                    self.chain[tk] = [(c.symbol, c.expiry) for c in kv.value]
                    if DATAFIX:
                        for c in kv.value:
                            s_ = c.symbol
                            if data.bars.contains_key(s_):
                                b_ = data.bars[s_]
                                old = self.cc.get(s_)
                                if old is None or old[1] != b_.end_time:
                                    self.cc_prev[s_] = old
                                    self.cc[s_] = (float(b_.close), b_.end_time)
            if DATAFIX:
                tnp_ = np.datetime64(self.time.date())
                for tk, f in self.F.items():
                    k = self.sigc.get(tk)
                    if k is not None and data.bars.contains_key(k) and k in self.cc:
                        c_now, t_now = self.cc[k]
                        if self.last_bar.get(tk) != t_now:
                            P_ = self.px[tk]
                            if not P_:
                                self.last_bar[tk] = t_now
                                self._dcheck(tk, f, data, c_now)
                                self._market_update(tk, c_now, t_now)
                            elif self.cc_prev.get(k) is not None:
                                self.last_bar[tk] = t_now
                                c = P_[-1] + (c_now - self.cc_prev[k][0])
                                self._dcheck(tk, f, data, c)
                                self._market_update(tk, c, t_now)
                    tg = self._target(tk, tnp_)
                    if tg is not None and data.bars.contains_key(tg[0]):
                        self.sigc[tk] = tg[0]
                    elif k is None and tg is not None:
                        self.sigc[tk] = tg[0]
                return
            for tk, f in self.F.items():
                cs = f.symbol
                if not data.bars.contains_key(cs):
                    continue
                b = data.bars[cs]
                if self.last_bar.get(tk) == b.end_time:
                    continue
                self.last_bar[tk] = b.end_time
                self._dcheck(tk, f, data, float(b.close))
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
            self.sigs[tk] = max(-CLIP, min(CLIP, SCALE_SLOW * float(np.mean([fs[SPEEDS.index(h)] for h in SPEEDS_SLOW]))))
            self.f60[tk] = fs[SPEEDS.index(60)]
            if SIGNAL == "MAIN":
                F = max(-CLIP, min(CLIP, SCALE_MAIN * float(np.mean(fs))))
            else:
                F = max(-CLIP, min(CLIP, SCALE_ONE * fs[SPEEDS.index(int(SIGNAL[1:]))]))
            if abs(F) >= 1.0:
                self.shape_pend[tk].append([21, float(np.sign(F)), c, math.sqrt(R.vb), t.year, R.shape() > 0])
        self.sig[tk] = F
        self._diag_update(tk, c, F)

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
        try:
            gap = 0.0
            for sym, qv in self.pos.items():
                if qv != 0 and sym in self.mark:
                    gap += qv * (float(self.securities[sym].price) - self.mark[sym]) * self._m(sym)
            self.gap_hist.append((lean - self.ledger, gap))
            mis = 0.0
            for kv in self.portfolio:
                h_ = kv.value
                if h_.symbol.security_type == SecurityType.FUTURE and abs(float(h_.quantity) - self.pos.get(h_.symbol, 0.0)) > 1e-9:
                    mis += abs(float(h_.quantity) - self.pos.get(h_.symbol, 0.0))
            self.qmis.append(mis)
            self.upd_hist.append(self.upd)
            self.upd = 0
        except Exception:
            pass
        self.eq.append((today, tpv))
        for tk_ in self.F:
            self.pnl_hist[tk_].append((today, self.pnl_mkt[tk_]))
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
                    o1 = self.market_order(hs, -q, tag=f"roll out {tk}")
                    o2 = self.market_order(tgt_sym[tk], q, tag=f"roll in {tk}")
                    self._tagk(o1, hs, "roll")
                    self._tagk(o2, tgt_sym[tk], "roll")
                    self.held[tk] = tgt_sym[tk]
                    self.cnt["rolls"] += 1
                else:
                    if self._roll_date(tk, hs.id.date) <= tnp:
                        if self._priced(hs):
                            self._tagk(self.market_order(hs, -q, tag=f"forced flat {tk}"), hs, "forced")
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
        self.force = set()
        FP = {k: self._policy(k, self.sig[k]) for k in keys}
        if keys:
            groups = sorted(set(GROUP_OF[k] for k in keys))
            a = {k: 1.0 / (len(groups) * sum(1 for j in keys if GROUP_OF[j] == GROUP_OF[k])) for k in keys}
            C = self._corr(keys, COV_N)
            xh = np.array([a[k] * np.sign(FP[k]) for k in keys])
            pv = math.sqrt(max(float(xh @ C @ xh), 0.0)) if C is not None else 0.0
            idm = min(IDM_CAP, 1.0 / pv) if pv > 0 else 1.0
            kk = TARGET_VOL / math.sqrt(252.0) * tpv * idm
            for k in keys:
                R, F = self.risk[k], FP[k]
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
                n1 = a[k] * kk / math.sqrt(v)
                n_raw = n
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                if pxn > 0:
                    cap = MAX_NOTIONAL * tpv / pxn
                    n = max(-cap, min(cap, n))
                    n1 = min(cap, n1)
                self.pfe[k] = a[k] * kk * (min(1.0, cap / abs(n_raw)) if (pxn > 0 and n_raw != 0) else 1.0)
                tgt[k] = n
                self.p1[k] = n1
                if len(self.eq) % 21 == 0:
                    self.p1s[k].append(n1)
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
            if tk in self.force:
                go = cur != 0
                want = 0.0
            elif BUFFIX:
                go = abs(tgt[tk] - cur) > max(BUFFER * (self.p1.get(tk, 0.0) if tk in keys else 0.0), 0.5)
            else:
                go = abs(tgt[tk] - cur) > max(BUFFER * abs(tgt[tk]), 0.5) or np.sign(want) != np.sign(cur)
            if go:
                self.cnt["L_trades"] += 1
                if abs(cur) <= 1 and abs(want) <= 1:
                    self.cnt["L_zero_zone"] += 1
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
        self._ep_tick(tk, cum)
        if e is not None:
            e[2] = max(e[2], cum - e[1])
            if s != e[0]:
                self.episodes.append((tk, e[0], cum - e[1], e[2], len(self.eq) - e[3]))
                self._ep_close(tk, cum)
                e = None
                self.ep.pop(tk, None)
        if e is None and s != 0:
            self.ep[tk] = [s, cum, 0.0, len(self.eq)]
            self._ep_open(tk, s, q)

    # ---------- diagnostics (measurement only) ----------
    def _tagk(self, o, sym, kind):
        try:
            self.order_ref[o.order_id] = float(self.securities[sym].price)
            self.order_kind[o.order_id] = kind
        except Exception:
            pass

    def _dcheck(self, tk, f, data, c):
        try:
            D = self.dchk[tk]
            D["cont_bars"] += 1
            P = self.px[tk]
            zero = bool(P) and c == P[-1]
            D["cont_zero_chg"] += int(zero)
            mp = f.mapped
            if mp is None or not data.bars.contains_key(mp):
                D["oi_mapped_no_bar"] += 1
            if mp is not None:
                serial = self._contract_month(tk, mp.id.date)[1] not in CYCLE[tk]
                D["oi_mapped_serial"] += int(serial)
                D["zero_and_serial"] += int(zero and serial)
        except Exception:
            pass

    def _diag_update(self, tk, c, F):
        try:
            self.nsess[tk] += 1
            self.upd += 1
            n = self.nsess[tk]
            if F is not None:
                s = int(np.sign(F))
                if self.fsg.get(tk) == s:
                    self.fage[tk] = self.fage.get(tk, 0) + 1
                else:
                    self.fsg[tk], self.fage[tk] = s, 0
            x = self.ep_x.get(tk)
            if x is not None:
                fav = x["s"] * (c - x["p0"])
                x["cf"] += x["q0"] * (c - x["pl"]) * self.mult[tk]
                x["pl"] = c
                if fav > x["best"]:
                    x["best"], x["t_best"] = fav, n
                    if fav > x["best_at_dd"]:
                        x["rec"] = True
                x["worst"] = min(x["worst"], fav)
                dd = x["best"] - fav
                if dd > x["maxdd"]:
                    x["maxdd"], x["best_at_dd"], x["rec"] = dd, x["best"], False
                self._lc_state(tk, x, c, F, n, fav)
                self._l2_trade(tk, x, c, n, fav)
            self._lc_resolve(tk, c)
            self._l2_after(tk, c, F)
            keep = []
            for p in self.post[tk]:
                p[0] += 1
                mv = p[1] * (c - p[2]) / p[3]
                if p[0] == 21:
                    self.ep_rec[p[4]]["post21"] = mv
                if p[0] == 63:
                    self.ep_rec[p[4]]["post63"] = mv
                    continue
                keep.append(p)
            self.post[tk] = keep
        except Exception:
            self.errors.append("diag " + traceback.format_exc()[-300:])

    # ---------- L1 lifecycle measurement (no trading effect) ----------
    @staticmethod
    def _bA(a):
        return 0 if a <= 5 else (1 if a <= 20 else (2 if a <= 60 else (3 if a <= 130 else 4)))

    @staticmethod
    def _bP(p):
        return 0 if p < 0 else (1 if p < 1 else (2 if p < 3 else 3))

    @staticmethod
    def _bD(d):
        return 0 if d < 0.5 else (1 if d < 1 else (2 if d < 2 else 3))

    @staticmethod
    def _bK(k):
        return 0 if k < 1 else (1 if k < 3 else 2)

    def _lc_state(self, tk, x, c, F, n, fav):
        try:
            vb = self.risk[tk].vb
            if not vb or vb <= 0:
                return
            sm = math.sqrt(vb) / self.mult[tk] * math.sqrt(21)
            age = n - x["n0"]
            prof, peak, corr = fav / sm, x["best"] / sm, (x["best"] - fav) / sm
            if corr >= 1.0:
                x["c1"] = True
            if x.get("c1") and fav >= x["best"] and corr == 0.0:
                x["r1"] = True
            if F is not None and age <= 10:
                x["mf10"] = max(x.get("mf10", -9.0), x["s"] * F)
            for a_ in (20, 60, 130):
                if age == a_:
                    x["snap%d" % a_] = (prof, peak, corr, self.pnl_mkt[tk] - x["cum0"], bool(x.get("r1")), bool(x.get("c1")))
            key = (self._bA(age), self._bP(prof), self._bD(corr), self._bK(peak), self.time.year)
            bestpx = x["p0"] + x["s"] * x["best"]
            self.lcp[tk].append([0, x["s"], c, sm, key, bestpx, 0, False])
        except Exception:
            self.errors.append("lc_state " + traceback.format_exc()[-300:])

    def _lc_resolve(self, tk, c):
        try:
            keep = []
            for p in self.lcp[tk]:
                p[0] += 1
                mv = p[1] * (c - p[2]) / p[3]
                A = self.lca[p[4]]
                if p[6] == 0:
                    if mv >= 1.0:
                        p[6] = 1
                    elif mv <= -1.0:
                        p[6] = -1
                if not p[7] and p[1] * (c - p[5]) > 0:
                    p[7] = True
                if p[0] == 21:
                    A[0] += 1
                    A[1] += mv
                if p[0] == 63:
                    A[2] += 1
                    A[3] += mv
                    A[4] += int(p[6] == 1)
                    A[5] += int(p[6] == -1)
                    A[6] += int(p[7])
                    A[7] += 1
                    continue
                keep.append(p)
            self.lcp[tk] = keep
        except Exception:
            self.errors.append("lc_resolve " + traceback.format_exc()[-300:])

    # ---------- L2: policy (trading) ----------
    def _policy(self, k, F):
        try:
            if POLICY == "BASE" or F is None:
                return F
            blk = self.block.get(k)
            x = self.ep_x.get(k)
            sF = int(np.sign(F))
            s = x["s"] if x is not None else 0
            young = x is not None and not x.get("grad")
            estab = x is not None and bool(x.get("grad"))
            if young and POLICY in ("A1a", "A1b", "A3"):
                hit = (x.get("prog", 0.0) <= -LVL) if POLICY == "A1a" else (x.get("pb", 0.0) >= LVL)
                if hit:
                    self.block[k] = dict(s=s, best=x["p0"] + s * x["best"])
                    self.force.add(k)
                    return 0.0
            if estab and POLICY in ("A2D", "A2DS", "A3"):
                Fs = self.sigs.get(k)
                if Fs is None or int(np.sign(Fs)) != s:
                    self.block[k] = dict(s=s, best=x["p0"] + s * x["best"])
                    self.force.add(k)
                    return 0.0
                mag = max(abs(F) if sF == s else 0.0, FLOOR)
                if POLICY in ("A2DS", "A3"):
                    mag = max(mag, abs(Fs))
                return s * mag
            if estab and POLICY == "A2S" and sF == s:
                Fs = self.sigs.get(k)
                return s * max(abs(F), abs(Fs) if (Fs is not None and int(np.sign(Fs)) == s) else 0.0)
            opening = x is None or sF != s
            if opening and blk is not None and sF == blk["s"]:
                self.force.add(k)
                return 0.0
            return F
        except Exception:
            self.errors.append("policy " + traceback.format_exc()[-300:])
            return F

    # ---------- L2: measurement ----------
    def _l2_trade(self, tk, x, c, n, fav):
        try:
            u0 = x["v"] * math.sqrt(21)
            if not u0 > 0:
                return
            age = n - x["n0"]
            prog, pb = fav / u0, (x["best"] - fav) / u0
            x["prog"], x["pb"] = prog, pb
            if not x.get("grad") and age >= 21 and prog >= LVL:
                x["grad"] = age
            cum = self.pnl_mkt[tk] - x["cum0"]
            cst = (self.fees_mkt[tk] - x["fee0"]) + (self.slip_mkt[tk] - x["slip0"])
            vb = self.risk[tk].vb
            sm = math.sqrt(vb) / self.mult[tk] * math.sqrt(21) if vb and vb > 0 else u0
            for a_ in (5, 20, 60, 130):
                if age == a_:
                    x["k%d" % a_] = (cum, cst, prog, x["best"] / u0, fav / sm)
            hs = self.held.get(tk)
            qn = float(self.pos.get(hs, 0.0)) if hs is not None else 0.0
            if x.get("f60x") is None and age >= 1:
                f6 = self.f60.get(tk)
                if f6 is not None and x["s"] * f6 < 0:
                    x["f60x"] = (cum, cst, abs(qn), age)
            m = self.mult[tk]
            M = x.get("m60")
            if M is not None:
                dP = c - M["pl"]
                M["cc"] += M["q"] * dP * m
                M["cr"] += M["qcr"] * dP * m
                M["cf"] += M["qcf"] * dP * m
                M["pl"] = c
                sd = math.sqrt(vb) if vb and vb > 0 else M["sd"]
                M["qcr"] = M["q"] * M["sd"] / sd
                pf = self.pfe.get(tk, M["pf"])
                M["qcf"] = M["qcr"] * (pf / M["pf"] if M["pf"] else 1.0)
            elif age == 60 and vb and vb > 0 and qn != 0:
                x["m60"] = dict(q=qn, sd=math.sqrt(vb), pf=self.pfe.get(tk, 0.0), cc=0.0, cr=0.0, cf=0.0, qcr=qn, qcf=qn, pl=c,
                                a0=cum, c0=cst, cur=fav / sm, ent=prog, post=None)
            mat = "estab" if x.get("grad") else ("young" if age <= 20 else None)
            if mat is not None:
                pbin = 0 if pb < 0.5 else (1 if pb < 1 else (2 if pb < 2 else 3))
                self.m5p[tk].append([0, x["s"], c, u0, (mat, pbin, self.time.year), age % 21 == 1])
        except Exception:
            self.errors.append("l2_trade " + traceback.format_exc()[-300:])

    def _l2_after(self, tk, c, F):
        try:
            keep = []
            for p in self.m5p[tk]:
                p[0] += 1
                mv = p[1] * (c - p[2]) / p[3]
                if p[0] == 21:
                    A = self.m5a[p[4] + ("all",)]
                    A[0] += 1
                    A[1] += mv
                    if p[5]:
                        B = self.m5a[p[4] + ("spaced",)]
                        B[0] += 1
                        B[1] += mv
                if p[0] == 63:
                    A = self.m5a[p[4] + ("all",)]
                    A[2] += 1
                    A[3] += mv
                    continue
                keep.append(p)
            self.m5p[tk] = keep
            keep = []
            for p in self.m4post[tk]:
                p[0] += 1
                if p[0] == 63:
                    M = self.ep_rec[p[3]].get("m60")
                    if M is not None:
                        M["post"] = p[1] * (c - p[2]) * self.mult[tk]
                    continue
                keep.append(p)
            self.m4post[tk] = keep
            b = self.block.get(tk)
            if b is not None and F is not None and (int(np.sign(F)) == -b["s"] or b["s"] * (c - b["best"]) > 0):
                self.block.pop(tk, None)
            self._vobs(tk, c, F)
        except Exception:
            self.errors.append("l2_after " + traceback.format_exc()[-300:])

    def _vobs(self, tk, c, F):
        if F is None:
            return
        vb = self.risk[tk].vb
        if not vb or vb <= 0:
            return
        s = 1 if F > 0 else (-1 if F < 0 else 0)
        o = self.vobs.get(tk)
        con = self.sigc.get(tk)
        if o is not None:
            for th, v in o["t"].items():
                if v is not None:
                    v["n"] += 1
                    v["mfe"] = max(v["mfe"], o["s"] * (c - v["p"]))
                    if con is not None and con != v["con"]:
                        v["rolls"] += 1
                        v["con"] = con
            if s != o["s"]:
                for th, v in o["t"].items():
                    rec = dict(tk=tk, th=th, y=o["y"], oid=o["id"], u=o["u"], gs=o["s"] * (c - o["p0"]) / o["u"], q=v is not None)
                    if v is not None:
                        rec.update(g=o["s"] * (c - v["p"]) / o["u"], sac=o["s"] * (v["p"] - o["p0"]) / o["u"], n=v["n"],
                                   mfe=v["mfe"] / o["u"], rolls=v["rolls"])
                    self.vtr.append(rec)
                o = None
                self.vobs.pop(tk, None)
        if o is None and s != 0:
            self.vid += 1
            o = dict(s=s, p0=c, u=math.sqrt(vb) / self.mult[tk] * math.sqrt(21), y=self.time.year, id=self.vid,
                     t={0.0: None, 0.5: None, 1.0: None})
            self.vobs[tk] = o
        if o is not None:
            for th in o["t"]:
                if o["t"][th] is None and o["s"] * F >= th:
                    o["t"][th] = dict(p=c, n=0, mfe=0.0, rolls=0, con=con)

    def _cost_side(self, tk, ticks):
        try:
            sp = self.securities[self.F[tk].symbol].symbol_properties
            t, m = float(sp.minimum_price_variation), float(sp.contract_multiplier)
            fc = self.fees_mkt[tk] / self.ctr[tk] if self.ctr[tk] > 0 else 2.0
            return ticks * t + fc / m, ticks * t * m + fc
        except Exception:
            return 0.0, 0.0

    def _l2_report(self, st):
        def tst(d):
            vals = [v for _, v in sorted(d.items())]
            m_, t_, n_ = tstat(vals)
            h1 = [v for y, v in d.items() if y in HALF1]
            h2 = [v for y, v in d.items() if y in HALF2]
            return f"mean {m_:+.3f} t {t_:+.2f} yrs {n_} halves {np.mean(h1) if h1 else float('nan'):+.3f}/{np.mean(h2) if h2 else float('nan'):+.3f}"
        R = self.ep_rec
        pnl = np.array([r["pnl"] for r in R]) if R else np.zeros(0)
        top = set(np.argsort(-pnl)[:max(1, len(R) // 20)].tolist()) if R else set()
        if OUT in (1, 0):
            V = [r for r in self.vtr]
            cs2 = {tk: self._cost_side(tk, 2.0)[0] for tk in self.F}
            cs1 = {tk: self._cost_side(tk, 1.0)[0] for tk in self.F}
            def net(r, cs):
                return r["g"] - (2 + 2 * r["rolls"]) * cs[r["tk"]] / r["u"]
            base = [r for r in V if r["th"] == 0.0 and r["q"]]
            coh = set(r["oid"] for r in sorted(base, key=lambda r: -r["g"])[:max(1, len(base) // 20)])
            cg0 = sum(r["g"] for r in base if r["oid"] in coh)
            byy = {}
            for th in (0.0, 0.5, 1.0):
                A = [r for r in V if r["th"] == th]
                Q = [r for r in A if r["q"]]
                NQ = [r for r in A if not r["q"]]
                if not Q:
                    continue
                n2 = np.array([net(r, cs2) for r in Q])
                n1 = np.array([net(r, cs1) for r in Q])
                ses = sum(r["n"] for r in Q)
                osc = [i for i, r in enumerate(Q) if r["n"] < 21]
                fail = [i for i, r in enumerate(Q) if r["n"] >= 21 and r["mfe"] < 1 and n2[i] <= 0]
                cq = [r for r in Q if r["oid"] in coh]
                st(f"M1 theta {th}", f"obs {len(A)} qualified {len(Q)} never {len(NQ)} (their move {np.mean([r['gs'] for r in NQ]) if NQ else 0:+.2f}); "
                   f"sacrificed mean {np.mean([r['sac'] for r in Q]):+.3f}; gross mean {np.mean([r['g'] for r in Q]):+.3f} sum {sum(r['g'] for r in Q):+.0f}; "
                   f"net2t sum {n2.sum():+.0f} mean {n2.mean():+.3f} net1t sum {n1.sum():+.0f}; cost sum {sum(r['g'] for r in Q) - n2.sum():.0f}; "
                   f"sessions {ses} net per session {n2.sum() / max(ses, 1):+.4f}; win {np.mean(n2 > 0):.2f}; osc n {len(osc)} net {n2[osc].sum() if osc else 0:+.0f}; "
                   f"failed n {len(fail)} net {n2[fail].sum() if fail else 0:+.0f}; rest net {n2.sum() - (n2[osc].sum() if osc else 0) - (n2[fail].sum() if fail else 0):+.0f}; "
                   f"cohort qualified {len(cq)}/{len(coh)} gross kept {sum(r['g'] for r in cq) / cg0 if cg0 else float('nan'):.2f}; "
                   f"net excl cohort {sum(n2[i] for i, r in enumerate(Q) if r['oid'] not in coh):+.0f}")
                d = defaultdict(float)
                for i, r in enumerate(Q):
                    d[r["y"]] += n2[i]
                byy[th] = d
            for th in (0.5, 1.0):
                if th in byy and 0.0 in byy:
                    ys = sorted(set(byy[0.0]) | set(byy[th]))
                    dd = {y: byy[th].get(y, 0.0) - byy[0.0].get(y, 0.0) for y in ys if 2010 <= y <= 2022}
                    st(f"M1 yearly net theta {th} minus 0", tst(dd))
            if 0.0 in byy:
                st("M1 yearly net theta 0", " ".join(f"{y}:{v:+.0f}" for y, v in sorted(byy[0.0].items())))
        if OUT in (2, 0) and R:
            BN = ["0-5", "6-20", "21-60", "61-130", "131+"]
            def bands(r):
                ks = [r.get("k5"), r.get("k20"), r.get("k60"), r.get("k130")]
                cum = [k[0] if k else None for k in ks]
                cst = [k[1] if k else None for k in ks]
                out, outc, prev, prevc = [], [], 0.0, 0.0
                done = False
                for i in range(4):
                    if done or cum[i] is None:
                        out.append(r["pnl"] - prev if not done else 0.0)
                        outc.append(r["costs"] - prevc if not done else 0.0)
                        done = True
                    else:
                        out.append(cum[i] - prev)
                        outc.append(cst[i] - prevc)
                        prev, prevc = cum[i], cst[i]
                out.append(0.0 if done else r["pnl"] - prev)
                outc.append(0.0 if done else r["costs"] - prevc)
                return np.array(out), np.array(outc)
            lims = [(1, 5), (6, 20), (21, 60), (61, 130), (131, 10 ** 6)]
            tot = {g: [np.zeros(5), np.zeros(5), np.zeros(5), np.zeros(5)] for g in ("all", "cohort", "rest")}
            yb = defaultdict(lambda: np.zeros(5))
            for i, r in enumerate(R):
                b, bc = bands(r)
                alive = np.array([1.0 if r["dur"] >= lo else 0.0 for lo, _ in lims])
                ses = np.array([max(0, min(r["dur"], hi) - lo + 1) for lo, hi in lims], dtype=float)
                for g in ("all", "cohort" if i in top else "rest"):
                    T = tot[g]
                    T[0] += b
                    T[1] += b + bc
                    T[2] += alive
                    T[3] += ses
                if i not in top:
                    yb[r["year"]] += b
            for g in ("all", "cohort", "rest"):
                T = tot[g]
                st(f"M2 bands {g}", " | ".join(f"{BN[j]}: net {T[0][j] / 1e3:+,.0f}k gross {T[1][j] / 1e3:+,.0f}k alive {int(T[2][j])} "
                                               f"per-trade {T[0][j] / max(T[2][j], 1) / 1e3:+.1f}k per-session {T[0][j] / max(T[3][j], 1):+,.0f}" for j in range(5)))
            for j in (2, 3):
                st(f"M2 rest band {BN[j]} by year", tst({y: v[j] / CAPITAL for y, v in yb.items() if 2010 <= y <= 2022}))
            cs = {tk: self._cost_side(tk, 2.0)[1] for tk in self.F}
            act, c60, cf6 = 0.0, 0.0, 0.0
            parts = defaultdict(lambda: [0.0, 0.0, 0.0])
            yd = defaultdict(lambda: [0.0, 0.0])
            for i, r in enumerate(R):
                a_ = r["pnl"]
                k60 = r.get("k60")
                M = r.get("m60")
                q60 = abs(M["q"]) if M else 0.0
                cap = (k60[0] - q60 * cs[r["tk"]]) if (k60 and r["dur"] > 60) else a_
                fx = r.get("f60x")
                f6v = (fx[0] - fx[2] * cs[r["tk"]]) if fx else a_
                g = "cohort" if i in top else "rest"
                for gg in ("all", g):
                    P_ = parts[gg]
                    P_[0] += a_
                    P_[1] += cap
                    P_[2] += f6v
                yd[r["year"]][0] += a_ - cap
                yd[r["year"]][1] += a_ - f6v
            st("M3 exits", " | ".join(f"{g}: actual {v[0] / 1e3:+,.0f}k cap60 {v[1] / 1e3:+,.0f}k f60flip {v[2] / 1e3:+,.0f}k continuation value vs cap60 "
                                     f"{(v[0] - v[1]) / 1e3:+,.0f}k vs f60flip {(v[0] - v[2]) / 1e3:+,.0f}k" for g, v in parts.items()))
            st("M3 continuation vs cap60 by year", tst({y: v[0] / CAPITAL for y, v in yd.items() if 2010 <= y <= 2022}))
            st("M3 continuation vs f60flip by year", tst({y: v[1] / CAPITAL for y, v in yd.items() if 2010 <= y <= 2022}))
            M5 = self.m5a
            def cell(mat, pb, y, kind, j):
                v = M5.get((mat, pb, y, kind))
                if not v:
                    return None, 0
                n_, s_ = (v[0], v[1]) if j == 21 else (v[2], v[3])
                return (s_ / n_ if n_ else None), n_
            for kind, j in (("all", 21), ("all", 63), ("spaced", 21)):
                cnt = defaultdict(int)
                sm_ = defaultdict(float)
                for (mat, pb, y, kd), v in M5.items():
                    if kd != kind:
                        continue
                    n_, s_ = (v[0], v[1]) if j == 21 else (v[2], v[3])
                    cnt[(mat, pb)] += n_
                    sm_[(mat, pb)] += s_
                did = {}
                for y in range(2010, 2023):
                    vals = {}
                    ok = True
                    for mat in ("young", "estab"):
                        for pb in (0, 2):
                            m_, n_ = cell(mat, pb, y, kind, j)
                            if m_ is None or n_ < 10:
                                ok = False
                            vals[(mat, pb)] = m_
                    if ok:
                        did[y] = (vals[("estab", 2)] - vals[("estab", 0)]) - (vals[("young", 2)] - vals[("young", 0)])
                lbl = ["<.5", ".5-1", "1-2", "2+"]
                st(f"M5 {kind} f{j}", " ".join(f"{mat}/{lbl[pb]}:{sm_[(mat, pb)] / max(cnt[(mat, pb)], 1):+.2f}({cnt[(mat, pb)]})"
                                              for mat in ("young", "estab") for pb in range(4) if cnt[(mat, pb)]) +
                   " | DiD (estab deep-shallow) - (young deep-shallow) by year: " + (tst(did) if len(did) >= 4 else f"years {len(did)}"))
        if OUT in (3, 0) and R:
            groups = {"cur3+ (the 47 definition)": lambda M: M["cur"] >= 3, "U0 3+": lambda M: M["ent"] >= 3,
                      "U0 1-3": lambda M: 1 <= M["ent"] < 3, "U0 <1": lambda M: M["ent"] < 1}
            for gname, f in groups.items():
                S = [r for r in R if r.get("m60") and f(r["m60"])]
                if not S:
                    continue
                act = sum((r["pnl"] - r["m60"]["a0"]) + (r["costs"] - r["m60"]["c0"]) for r in S)
                cst = sum(r["costs"] - r["m60"]["c0"] for r in S)
                cc = sum(r["m60"]["cc"] for r in S)
                cr = sum(r["m60"]["cr"] for r in S)
                cf = sum(r["m60"]["cf"] for r in S)
                post = sum(r["m60"]["post"] or 0.0 for r in S)
                st(f"M4 {gname}", f"n {len(S)}; from age 60 to exit: constant contracts {cc / 1e3:+,.0f}k; vol effect {(cr - cc) / 1e3:+,.0f}k; "
                   f"portfolio effect {(cf - cr) / 1e3:+,.0f}k; forecast effect {(act - cf) / 1e3:+,.0f}k; actual gross {act / 1e3:+,.0f}k; "
                   f"costs {cst / 1e3:,.0f}k; net {(act - cst) / 1e3:+,.0f}k; after exit 63s at age-60 contracts {post / 1e3:+,.0f}k; "
                   f"median sessions 60 to exit {np.median([r['dur'] - 60 for r in S]):.0f}; mean contracts ratio exit/60 n/a")
            rows = []
            srt = sorted(range(len(R)), key=lambda i: -pnl[i])[:max(1, len(R) // 20)]
            for i in sorted(srt, key=lambda i: (R[i]["tk"], R[i]["dstart"] or datetime(2000, 1, 1).date())):
                r = R[i]
                if r.get("dstart") is None:
                    continue
                w = self._window_pnl(r["tk"], r["dstart"], r["dend"])
                rows.append(f"{r['tk']},{r['dstart'].strftime('%y%m%d')},{r['dend'].strftime('%y%m%d')},{w / 1e3:.0f}")
            st("M9 cohort", ";".join(rows))
        if OUT in (4, 0):
            if BASE_COHORT:
                tw, bw = 0.0, 0.0
                for tk, d0, d1, b in BASE_COHORT:
                    tw += self._window_pnl(tk, datetime.strptime(str(d0), "%y%m%d").date(), datetime.strptime(str(d1), "%y%m%d").date())
                    bw += b * 1e3
                totp = sum(self.pnl_mkt.values())
                st("P cohort", f"retention {tw / bw if bw else float('nan'):.2f} (candidate {tw / 1e3:+,.0f}k vs base {bw / 1e3:+,.0f}k); "
                   f"P&L outside cohort windows {(totp - tw) / 1e3:+,.0f}k; total {totp / 1e3:+,.0f}k")
            if R:
                cls = defaultdict(lambda: [0, 0.0])
                for r in R:
                    k_ = ("osc" if (r["flipped"] and r["dur"] < 21) else ("failed" if (r["mfe"] < math.sqrt(21) and r["pnl"] <= 0) else "other"))
                    cls[k_][0] += 1
                    cls[k_][1] += r["pnl"]
                fees_, slip_ = sum(r["fees"] for r in R), sum(r["slip"] for r in R)
                st("P trades", f"episodes {len(R)} " + " ".join(f"{k}: {v[0]} {v[1] / 1e3:+,.0f}k" for k, v in sorted(cls.items())) +
                   f"; costs fees {fees_ / 1e3:,.0f}k slip {slip_ / 1e3:,.0f}k; graduated {sum(1 for r in R if r.get('grad'))}; "
                   f"median duration {np.median([r['dur'] for r in R]):.0f} p90 {np.percentile([r['dur'] for r in R], 90):.0f}")

    def _window_pnl(self, tk, d0, d1):
        H = self.pnl_hist.get(tk, [])
        lo = hi = None
        for d, v in H:
            if lo is None and d >= d0:
                lo = v
            if d <= d1:
                hi = v
        prev = None
        for d, v in H:
            if d < d0:
                prev = v
        if prev is not None:
            lo = prev
        return (hi - lo) if (lo is not None and hi is not None) else 0.0

    def _lc_report(self, st):
        L = self.lca
        def agg(f):
            o = defaultdict(lambda: np.zeros(8))
            for k, v in L.items():
                g = f(k)
                if g is not None:
                    o[g] += np.array(v, dtype=float)
            return o
        def fmt(v):
            n63 = max(v[2], 1)
            return (f"n {int(v[2])} f21 {v[1] / max(v[0], 1):+.3f} f63 {v[3] / n63:+.3f} up1st {v[4] / n63:.2f} dn1st {v[5] / n63:.2f} "
                    f"newext {v[6] / n63:.2f}")
        tot = agg(lambda k: 0)[0]
        st("L0 all states", fmt(tot))
        AN = ["0-5", "6-20", "21-60", "61-130", "131+"]
        PN = ["<0", "0-1", "1-3", "3+"]
        DN = ["<.5", ".5-1", "1-2", "2+"]
        KN = ["<1", "1-3", "3+"]
        o = agg(lambda k: k[0])
        st("L1 by age", " | ".join(f"{AN[i]}: {fmt(o[i])}" for i in sorted(o)))
        o = agg(lambda k: k[1])
        st("L2 by profit", " | ".join(f"{PN[i]}: {fmt(o[i])}" for i in sorted(o)))
        o = agg(lambda k: (k[0], k[1]))
        st("L3 age x profit f63 (n)", " ".join(f"{AN[a]}/{PN[p]}:{o[(a, p)][3] / max(o[(a, p)][2], 1):+.2f}({int(o[(a, p)][2])})"
                                           for a in range(5) for p in range(4) if (a, p) in o))
        grp = lambda k: "new" if k[0] <= 1 else ("estab" if (k[0] >= 3 and k[3] == 2) else None)
        o = agg(lambda k: (grp(k), k[2]) if grp(k) else None)
        for g in ("new", "estab"):
            st("L4 correction " + g, " | ".join(f"corr {DN[d]}: {fmt(o[(g, d)])}" for d in range(4) if (g, d) in o))
        o = agg(lambda k: (k[3], k[2]))
        st("L4b peak x corr f63 newext", " ".join(f"pk{KN[a]}/c{DN[d]}:{o[(a, d)][3] / max(o[(a, d)][2], 1):+.2f}/{o[(a, d)][6] / max(o[(a, d)][2], 1):.2f}({int(o[(a, d)][2])})"
                                               for a in range(3) for d in range(4) if (a, d) in o))
        def yr(f):
            o = agg(lambda k: (f(k), k[4]) if f(k) is not None else None)
            return o
        def comp(name, fa, fb, idx=3, cnt=2):
            oa, ob = yr(fa), yr(fb)
            ys = sorted(set(y for (_, y) in oa) & set(y for (_, y) in ob))
            d = {}
            for y in ys:
                va, vb_ = oa[(True, y)], ob[(True, y)]
                if va[cnt] >= 20 and vb_[cnt] >= 20:
                    d[y] = va[idx] / va[cnt] - vb_[idx] / vb_[cnt]
            if len(d) >= 4:
                m_, t_, n_ = tstat(list(d.values()))
                h1 = [v for y, v in d.items() if y in HALF1]
                h2 = [v for y, v in d.items() if y in HALF2]
                st(name, f"mean {m_:+.3f} t {t_:+.2f} years {n_} halves {np.mean(h1) if h1 else float('nan'):+.3f}/{np.mean(h2) if h2 else float('nan'):+.3f}")
            else:
                st(name, f"too few years {len(d)}")
        comp("L5a estab minus new f63", lambda k: True if (k[0] >= 3 and k[3] == 2) else None, lambda k: True if k[0] <= 1 else None)
        comp("L5b estab corr1-2 minus corr<.5 f63", lambda k: True if (k[0] >= 3 and k[3] == 2 and k[2] == 2) else None,
             lambda k: True if (k[0] >= 3 and k[3] == 2 and k[2] == 0) else None)
        comp("L5c new corr1-2 minus corr<.5 f63", lambda k: True if (k[0] <= 1 and k[2] == 2) else None,
             lambda k: True if (k[0] <= 1 and k[2] == 0) else None)
        comp("L5d profit3+ minus profit<0 f63", lambda k: True if k[1] == 3 else None, lambda k: True if k[1] == 0 else None)
        R = self.ep_rec
        if not R:
            return
        pnl = np.array([r["pnl"] for r in R])
        srt = np.argsort(-pnl)
        top5 = set(srt[:max(1, len(R) // 20)].tolist())
        top1 = set(srt[:max(1, len(R) // 100)].tolist())
        bd = lambda d: "a<=20" if d <= 20 else ("b21-130" if d <= 130 else "c131+")
        out = []
        for b in ("a<=20", "b21-130", "c131+"):
            ix = [i for i, r in enumerate(R) if bd(r["dur"]) == b]
            if not ix:
                continue
            pp = pnl[ix]
            pre = sum(R[i]["pnl"] + R[i]["fees"] + R[i]["slip"] for i in ix)
            out.append(f"{b}: n {len(ix)} win {np.mean(pp > 0):.2f} P&L {pp.sum() / 1e3:+,.0f}k before costs {pre / 1e3:+,.0f}k "
                       f"excl top1% {sum(pnl[i] for i in ix if i not in top1) / 1e3:+,.0f}k excl top5% {sum(pnl[i] for i in ix if i not in top5) / 1e3:+,.0f}k")
        st("L6 duration economics", " | ".join(out))
        byy = defaultdict(float)
        for r in R:
            if 21 <= r["dur"] <= 130:
                byy[r["year"]] += r["pnl"] / CAPITAL
        st("L6b medium 21-130 yearly (frac of capital)", " ".join(f"{y}:{v:+.3f}" for y, v in sorted(byy.items())) + " | t " +
           f"{tstat(list(byy.values()))[1]:+.2f}" if len(byy) > 2 else "n/a")
        acc = np.zeros(4)
        acc_ex = np.zeros(4)
        for i, r in enumerate(R):
            s20, s60, s130 = r.get("snap20"), r.get("snap60"), r.get("snap130")
            c20 = s20[3] if s20 else r["pnl"]
            c60 = s60[3] if s60 else r["pnl"]
            c130 = s130[3] if s130 else r["pnl"]
            v = np.array([c20, c60 - c20, c130 - c60, r["pnl"] - c130])
            acc += v
            if i not in top5:
                acc_ex += v
        st("L7 P&L accrued by age band", f"all: 0-20 {acc[0] / 1e3:+,.0f}k 21-60 {acc[1] / 1e3:+,.0f}k 61-130 {acc[2] / 1e3:+,.0f}k 131+ {acc[3] / 1e3:+,.0f}k"
           f" | excl top5%: 0-20 {acc_ex[0] / 1e3:+,.0f}k 21-60 {acc_ex[1] / 1e3:+,.0f}k 61-130 {acc_ex[2] / 1e3:+,.0f}k 131+ {acc_ex[3] / 1e3:+,.0f}k")
        for a_ in (20, 60):
            rows = defaultdict(list)
            for i, r in enumerate(R):
                s_ = r.get("snap%d" % a_)
                if s_:
                    rows[self._bP(s_[0])].append((i, r, s_))
            out = []
            for b in sorted(rows):
                L_ = rows[b]
                rem = [r["pnl"] - s_[3] for (_, r, s_) in L_]
                out.append(f"profit {PN[b]}: n {len(L_)} reach130 {np.mean([r['dur'] >= 130 for (_, r, _) in L_]):.2f} "
                           f"top5% {np.mean([i in top5 for (i, _, _) in L_]):.2f} remaining P&L {sum(rem) / 1e3:+,.0f}k "
                           f"mean {np.mean(rem) / 1e3:+,.1f}k win-from-here {np.mean([x_ > 0 for x_ in rem]):.2f}")
            st("L8 transition at age %d" % a_, " | ".join(out))
            rows2 = defaultdict(list)
            for i, r in enumerate(R):
                s_ = r.get("snap%d" % a_)
                if s_ and s_[0] >= 1:
                    rows2[(s_[5], s_[4])].append((i, r, s_))
            out = []
            for kk in sorted(rows2):
                L_ = rows2[kk]
                rem = [r["pnl"] - s_[3] for (_, r, s_) in L_]
                out.append(f"had1vol corr {kk[0]} recovered {kk[1]}: n {len(L_)} reach130 {np.mean([r['dur'] >= 130 for (_, r, _) in L_]):.2f} "
                           f"remaining {sum(rem) / 1e3:+,.0f}k")
            st("L8b recovery at age %d (profit>=1)" % a_, " | ".join(out))
        cls = lambda r: ("osc" if (r["flipped"] and r["dur"] < 21) else
                         ("failed" if (r["mfe"] < math.sqrt(21) and r["pnl"] <= 0) else "other"))
        out = []
        for lv in (0.25, 0.5, 1.0):
            reach = [i for i, r in enumerate(R) if r.get("mf10", -9.0) >= lv]
            no = [i for i in range(len(R)) if i not in set(reach)]
            rs = set(reach)
            fs = [i for i, r in enumerate(R) if cls(r) == "failed"]
            os_ = [i for i, r in enumerate(R) if cls(r) == "osc"]
            out.append(f"F>={lv}: reach n {len(reach)} P&L {pnl[reach].sum() / 1e3:+,.0f}k; not n {len(no)} P&L {pnl[no].sum() / 1e3:+,.0f}k; "
                       f"failed reach {np.mean([i in rs for i in fs]) if fs else float('nan'):.2f} osc reach "
                       f"{np.mean([i in rs for i in os_]) if os_ else float('nan'):.2f} top5% reach {np.mean([i in rs for i in top5]):.2f}")
        st("L9 confirmation within 10", " | ".join(out))
        st("L9c sizing grain", f"trades {self.cnt['L_trades']} of which within +/-1 contract both sides {self.cnt['L_zero_zone']}; "
           "contracts at |F|=1 median by market " + " ".join(f"{k}:{np.median(v):.1f}" for k, v in self.p1s.items() if v))
        st("L9b F at entry", f"|F0| median {np.median([abs(r['F0']) for r in R]):.2f} p90 {np.percentile([abs(r['F0']) for r in R], 90):.2f}")

    def _ep_tick(self, tk, cum):
        x = self.ep_x.get(tk)
        if x is not None:
            pv = cum - x["cum0"]
            x["pmin"], x["ppk"] = min(x["pmin"], pv), max(x["ppk"], pv)

    def _ep_open(self, tk, s, q):
        try:
            c = self.px[tk][-1]
            v = math.sqrt(self.risk[tk].vb) / self.mult[tk]
            prev = self.last_exit.get(tk)
            n = self.nsess[tk]
            self.ep_x[tk] = dict(dstart=self.time.date(), s=s, p0=c, pl=c, v=v, q0=abs(q) * s, cf=0.0, best=0.0, worst=0.0, t_best=n, maxdd=0.0,
                                 best_at_dd=0.0, rec=True, n0=n, d0=len(self.eq), age=self.fage.get(tk, 0),
                                 cum0=self.pnl_mkt[tk], fee0=self.fees_mkt[tk], slip0=self.slip_mkt[tk],
                                 roll0=self.roll_mkt[tk], pmin=0.0, ppk=0.0, F0=self.sig.get(tk) or 0.0,
                                 reentry=(prev is not None and prev[1] == s and n - prev[0] <= 21),
                                 flip_in=(prev is not None and prev[1] == -s and n - prev[0] <= 5))
            if prev is not None and prev[1] == -s and n - prev[0] <= 5:
                self.ep_rec[prev[2]]["flipped"] = True
        except Exception:
            self.errors.append("ep_open " + traceback.format_exc()[-300:])

    def _ep_close(self, tk, cum):
        try:
            x = self.ep_x.pop(tk, None)
            if x is None:
                return
            n = self.nsess[tk]
            pnl = cum - x["cum0"]
            c = self.px[tk][-1]
            self.ep_rec.append(dict(tk=tk, s=x["s"], pnl=pnl, peak=max(x["ppk"], pnl), mfe=x["best"] / x["v"],
                                    mae=x["worst"] / x["v"], maxdd=x["maxdd"] / x["v"], rec=x["rec"], dur=n - x["n0"],
                                    since_best=n - x["t_best"], age=x["age"], year=self.eq[max(0, x["d0"] - 1)][0].year,
                                    cf=x["cf"], fees=self.fees_mkt[tk] - x["fee0"], slip=self.slip_mkt[tk] - x["slip0"],
                                    roll=self.roll_mkt[tk] - x["roll0"], reentry=x["reentry"], flip_in=x["flip_in"],
                                    flipped=False, post21=None, post63=None, v=x["v"], q0=x["q0"], mult=self.mult[tk],
                                    F0=x["F0"], snap20=x.get("snap20"), snap60=x.get("snap60"),
                                    snap130=x.get("snap130"), mf10=x.get("mf10", -9.0),
                                    k5=x.get("k5"), k20=x.get("k20"), k60=x.get("k60"), k130=x.get("k130"),
                                    costs=(self.fees_mkt[tk] - x["fee0"]) + (self.slip_mkt[tk] - x["slip0"]),
                                    m60=x.get("m60"), f60x=x.get("f60x"), grad=x.get("grad"),
                                    dstart=x.get("dstart"), dend=self.time.date()))
            if x.get("m60") is not None:
                self.m4post[tk].append([0, x["m60"]["q"], c, len(self.ep_rec) - 1])
            self.post[tk].append([0, x["s"], c, x["v"] * math.sqrt(21), len(self.ep_rec) - 1])
            self.last_exit[tk] = (n, x["s"], len(self.ep_rec) - 1)
        except Exception:
            self.errors.append("ep_close " + traceback.format_exc()[-300:])

    def _diag_report(self, st0):
        def st(k, v):
            v = str(v)
            for i in range(0, max(len(v), 1), 200):
                st0(k + ("" if i == 0 else f" .{i // 200}"), v[i:i + 200])
        R = self.ep_rec
        if not R:
            st("P0", "no episodes")
            return
        pnl = np.array([r["pnl"] for r in R])
        peak = np.array([r["peak"] for r in R])
        dur = np.array([r["dur"] for r in R])
        mfe = np.array([r["mfe"] for r in R])
        mae = np.array([r["mae"] for r in R])
        win, pp = pnl > 0, peak > 0
        gb = peak[pp] - pnl[pp]
        st("P1 episodes", f"n {len(R)} winners {int(win.sum())} losers {int((~win).sum())}; P&L winners {pnl[win].sum() / 1e3:,.0f}k "
           f"losers {pnl[~win].sum() / 1e3:,.0f}k; duration median {np.median(dur):.0f} p90 {np.percentile(dur, 90):.0f}; winners "
           f"{np.median(dur[win]):.0f} losers {np.median(dur[~win]):.0f} sessions")
        st("P2 path", f"MFE (daily vol units) median {np.median(mfe):.1f} p90 {np.percentile(mfe, 90):.1f}; MAE median {np.median(mae):.1f} "
           f"p10 {np.percentile(mae, 10):.1f}; deepest correction median {np.median([r['maxdd'] for r in R]):.1f}; recovered to a new "
           f"extreme after it {np.mean([r['rec'] for r in R]):.2f}; sessions from best price to exit median "
           f"{np.median([r['since_best'] for r in R]):.0f}; trend age at entry median {np.median([r['age'] for r in R]):.0f}")
        st("P3 giveback", f"ever in profit {int(pp.sum())} of {len(R)}, of which ended losing {int((pp & ~win).sum())}; given back from peak "
           f"{gb.sum() / 1e3:,.0f}k (winners {(peak[pp & win] - pnl[pp & win]).sum() / 1e3:,.0f}k, turned losers "
           f"{(peak[pp & ~win] - pnl[pp & ~win]).sum() / 1e3:,.0f}k); ratio median {np.median(gb / peak[pp]):.2f} p75 {np.percentile(gb / peak[pp], 75):.2f}")
        p21 = [r for r in R if r["post21"] is not None]
        p63 = [r for r in R if r["post63"] is not None]
        mean = lambda rs, k: float(np.mean([r[k] for r in rs])) if rs else float("nan")
        st("P4 post-exit", f"direction-adjusted move after exit (monthly vol units): 21s mean {mean(p21, 'post21'):+.2f} share>=1 "
           f"{np.mean([r['post21'] >= 1 for r in p21]):.2f}; 63s mean {mean(p63, 'post63'):+.2f} share>=1 {np.mean([r['post63'] >= 1 for r in p63]):.2f} "
           f"share<=-1 {np.mean([r['post63'] <= -1 for r in p63]):.2f}; 63s winners {mean([r for r in p63 if r['pnl'] > 0], 'post63'):+.2f} "
           f"losers {mean([r for r in p63 if r['pnl'] <= 0], 'post63'):+.2f}")
        st("P5 re-entry", f"same-direction re-entry within 21 sessions {np.mean([r['reentry'] for r in R]):.2f}; opposite entry within 5 "
           f"{np.mean([r['flip_in'] for r in R]):.2f}; episodes per market-year {len(R) / max(1, len(set((r['tk'], r['year']) for r in R))):.1f}")
        fees, slip, roll = (sum(r[k] for r in R) for k in ("fees", "slip", "roll"))
        st("P6 costs", f"fees {fees / 1e3:,.0f}k signed slippage {slip / 1e3:,.0f}k (1-tick model charge {self.tickc / 1e3:,.0f}k, timing drift "
           f"{(slip - self.tickc) / 1e3:,.0f}k), rolls (fees+slippage) {roll / 1e3:,.0f}k; "
           f"episode P&L before costs {(pnl.sum() + fees + slip) / 1e3:,.0f}k, after {pnl.sum() / 1e3:,.0f}k")
        cf = np.array([r["cf"] for r in R])
        st("P7 exposure changes", f"actual minus constant-entry-size P&L {(pnl.sum() - cf.sum()) / 1e3:,.0f}k (winners "
           f"{(pnl[win].sum() - cf[win].sum()) / 1e3:,.0f}k, losers {(pnl[~win].sum() - cf[~win].sum()) / 1e3:,.0f}k); constant-size {cf.sum() / 1e3:,.0f}k")
        per, cls = defaultdict(float), defaultdict(lambda: [0.0, 0.0])
        srt = sorted(R, key=lambda r: -r["pnl"])
        k5 = max(1, len(R) // 20)
        top = set(id(r) for r in srt[:k5])
        for r in R:
            per["2010-15" if r["year"] <= 2015 else ("2016-19" if r["year"] <= 2019 else "2020-22")] += r["pnl"]
            g = GROUP_OF[r["tk"]]
            cls[g][0] += r["pnl"]
            cls[g][1] += r["pnl"] if id(r) in top else 0.0
        st("P8 concentration", "by entry period $k " + " ".join(f"{k}:{v / 1e3:+,.0f}" for k, v in sorted(per.items())) +
           "; by class total/top5% " + " ".join(f"{k}:{v[0] / 1e3:+,.0f}/{v[1] / 1e3:+,.0f}" for k, v in sorted(cls.items())) +
           f"; top 5% episodes {sum(r['pnl'] for r in srt[:k5]) / 1e3:,.0f}k")
        A = defaultdict(lambda: [0, 0.0, 0.0])
        for r in R:
            fore = (r["post63"] or 0.0) * r["v"] * math.sqrt(21) * abs(r["q0"]) * r["mult"]
            if r["flipped"] and r["dur"] < 21:
                k = "1 oscillation"
            elif r["mfe"] < math.sqrt(21) and r["pnl"] <= 0:
                k = "2 failed start"
            elif r["post63"] is not None and r["post63"] >= 1:
                k = "3 premature exit"
            elif r["peak"] > 0 and r["pnl"] < 0.5 * r["peak"] and (r["post63"] is None or r["post63"] <= 0):
                k = "4 late exit"
            elif r["pnl"] > 0:
                k = "5 winner kept"
            else:
                k = "6 other loss"
            A[k][0] += 1
            A[k][1] += r["pnl"]
            A[k][2] += max(fore, 0.0)
        st("AT classes", " | ".join(f"{k}: n {v[0]} P&L {v[1] / 1e3:+,.0f}k continuation after exit {v[2] / 1e3:,.0f}k" for k, v in sorted(A.items())))
        ys = {y: v for y, v in getattr(self, "yearly", {}).items() if y >= 2010}
        ex = [v for y, v in ys.items() if y not in (2020, 2022)]
        st("AT ex2020_2022", f"annualised {100 * (np.prod([1 + v for v in ex]) ** (1 / max(1, len(ex))) - 1):+.2f}% over {len(ex)} years; "
           f"all {len(ys)} years {100 * (np.prod([1 + v for v in ys.values()]) ** (1 / max(1, len(ys))) - 1):+.2f}%")
        q = lambda a: " ".join(f"p{p} {np.percentile(a, p):.1f}" for p in (50, 75, 90, 95, 99)) + f" max {np.max(a):.1f}"
        st("E dev ticks", "; ".join(f"{k} n {len(v)}: {q(np.array(v))}" for k, v in self.dev.items() if v))
        G = np.array(self.gap_hist) if self.gap_hist else np.zeros((1, 2))
        res = G[:, 0] - G[:, 1]
        st("E ledger", f"LEAN minus ledger final {G[-1, 0]:,.0f} = price-source gap {G[-1, 1]:,.0f} + residual {res[-1]:,.0f}; max |total| "
           f"{np.abs(G[:, 0]).max():,.0f} max |gap| {np.abs(G[:, 1]).max():,.0f} max |residual| {np.abs(res).max():,.0f}")
        U = np.array(self.upd_hist) if self.upd_hist else np.array([0])
        Qm = np.array(self.qmis) if self.qmis else np.array([0.0])
        st("E qty", f"decisions where LEAN holdings differ from the ledger's {int((Qm > 0).sum())}; max contracts differing {Qm.max():.0f}; "
           f"LEAN total fees {float(self.portfolio.total_fees):,.0f} vs ledger {self.fees:,.0f}")
        mat = [r for r in R if abs(r["F0"]) >= 0.5]
        if mat:
            mp_ = np.array([r["pnl"] for r in mat])
            st("P9 material", f"episodes entered with |F| >= 0.5: n {len(mat)}, winners {int((mp_ > 0).sum())}, P&L {mp_.sum() / 1e3:,.0f}k, "
               f"duration median {np.median([r['dur'] for r in mat]):.0f}; smaller-signal episodes n {len(R) - len(mat)} P&L "
               f"{(pnl.sum() - mp_.sum()) / 1e3:,.0f}k")
        st("E sessions", f"decisions {len(self.eq)}; market updates per decision median {np.median(U):.0f} p5 {np.percentile(U, 5):.0f} "
           f"max {U.max()}; decisions with fewer than 10 markets {int((U < 10).sum())}; sessions per market {min(self.nsess.values())} to {max(self.nsess.values())}")
        rows = []
        for tk in self.F:
            D = self.dchk[tk]
            cb, hb = max(D["cont_bars"], 1), max(D["held_bars"], 1)
            rows.append(f"{tk} c0 {D['cont_zero_chg'] / cb:.3f} oiNoBar {D['oi_mapped_no_bar'] / cb:.2f} oiSerial {D['oi_mapped_serial'] / cb:.2f} "
                        f"z&s {D['zero_and_serial']} h0 {D['held_zero_chg'] / hb:.3f} hv0 {D['held_zero_vol'] / hb:.3f}")
        st("D data 1", "; ".join(rows[:10]))
        st("D data 2", "; ".join(rows[10:]))

    # ---------- results ----------
    def on_end_of_algorithm(self):
        PFX = {1: ("M1",), 2: ("M2", "M3", "M5"), 3: ("M4", "M9"), 4: ("P ", "A years", "A class")}.get(OUT, ("",))
        st = lambda k_, v_: (self.set_runtime_statistic(k_, v_) if str(k_).startswith(PFX + ("A perf", "A run", "Z")) else None)
        try:
            for tk, e in list(self.ep.items()):
                cum = self.pnl_mkt[tk]
                self.episodes.append((tk, e[0], cum - e[1], max(e[2], cum - e[1]), len(self.eq) - e[3]))
                self._ep_close(tk, cum)
            E = np.array([v for _, v in self.eq])
            D = [d for d, _ in self.eq]
            ret = E[1:] / E[:-1] - 1 if len(E) > 2 else np.array([0.0])
            yrs = max((D[-1] - D[0]).days / 365.25, 1e-9)
            dd = float((E / np.maximum.accumulate(E) - 1).min())
            st("A run", f"{VERSION} variant {VARIANT} DATAFIX {DATAFIX} BUFFIX {BUFFIX}; {D[0]} to {D[-1]}; decisions {len(E)}; errors {len(self.errors)}; {_time.time() - self.t0:,.0f}s")
            st("A perf", f"CAGR {100 * ((E[-1] / E[0]) ** (1 / yrs) - 1):+.2f}% vol {100 * ret.std() * math.sqrt(252):.2f}% "
               f"Sharpe {ret.mean() / ret.std() * math.sqrt(252) if ret.std() > 0 else float('nan'):.2f} maxDD {100 * dd:.1f}% "
               f"fees {self.fees:,.0f} final {E[-1]:,.0f}")
            yr = defaultdict(lambda: 1.0)
            for (d, _), r in zip(self.eq[1:], ret):
                yr[d.year] *= 1 + r
            self.yearly = {y: v - 1 for y, v in yr.items()}
            st("A years", " ".join(f"{y}:{100 * v:+.1f}" for y, v in sorted(self.yearly.items())))
            vol_ = ret.std() * math.sqrt(252)
            if vol_ > 0:
                kv = 0.1221 / vol_
                Ev = np.cumprod(1 + kv * ret)
                st("A run vol-matched", f"POLICY {POLICY} LVL {LVL}; CAGR at base vol 12.21% {100 * (Ev[-1] ** (1 / yrs) - 1):+.2f}%; "
                   f"maxDD {100 * float((Ev / np.maximum.accumulate(Ev) - 1).min()):.1f}%")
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
            try:
                self._diag_report(st)
            except Exception:
                st("Z diag error", traceback.format_exc()[-400:])
            try:
                def st2(k, v):
                    v = str(v)
                    for i in range(0, max(len(v), 1), 200):
                        st(k + ("" if i == 0 else f" .{i // 200}"), v[i:i + 200])
                self._l2_report(st2)
            except Exception:
                st("Z l2 error", traceback.format_exc()[-400:])
            st("Z err", self.errors[0][-300:] if self.errors else "none")
        except Exception:
            st("Z end error", traceback.format_exc()[-400:])


class TickSlip:
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation)
        except Exception:
            return 0.0
