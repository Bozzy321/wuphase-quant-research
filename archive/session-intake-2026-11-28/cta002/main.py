# =============================================================================================================
# WUPHASE CTA-BASE-002 V0: NATIVE LEAN VALIDATION PILOT (one file, QC backtest). No ObjectStore. Touches no other project.
#
# Purpose: establish whether QuantConnect's futures data and LEAN's contract handling can be trusted before any
# strategy comparison is read. The trading rule is deliberately the simplest control (CTA-01: sign of the 260-session
# move on the continuous series, volatility-sized whole contracts, traded in the mapped contract) so that rolls,
# fills, fees, margin and P&L accounting are exercised. Its returns are NOT a result of the CTA programme.
#
# Universe (20, the direction of 28 Nov 2026): ES NQ RTY NKD | ZT ZF ZN ZB | 6E 6J 6B 6A | GC SI HG | CL NG | ZW ZC ZS
# 6J is OBSERVED, NOT TRADED: CTA-BASE-001 found its prices 100x too large (Jun 2010 to Nov 2011); V1 re-tests that.
#
# Validation suite (all printed at the end):
#   V1  price units: FX futures against the spot rate of the previous session (6J against 1 / USDJPY); every market:
#       day-on-day jumps of more than 1.5 decades in the held contract on a non-roll day
#   V2  contract specifications: multiplier, tick and quote currency against CME's published values
#   V3  rolls: count, sessions from roll to the old contract's expiry, rolls on or after first notice (physically
#       delivered: rates, metals, grains), any holding of an expired contract
#   V4  continuous series: back-adjusted (Panama) daily change against the held contract's own change away from rolls
#   V5  coverage: first session, sessions, missing held-contract bars while the continuous series printed
#   V6  zero and negative prices (held contract and back-adjusted series)
#   V7  repeated closes in the held contract
#   V8  fees per contract side from LEAN's order events
#   V9  margin: LEAN's margin used against equity; margin call warnings
#   V10 independent ledger: contract P&L rebuilt from bars and fills (qty x price change x multiplier - fees) against
#       LEAN's portfolio value, every session
#   V11 fill timing: fill price against the last close known when the order was sent
# =============================================================================================================
from AlgorithmImports import *
import math
import time as _time
import traceback
from collections import defaultdict, Counter
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

VERSION = "WuPhase CTA-BASE-002 V0.1 validation pilot (28 Nov 2026)"
MARKETS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
           "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
NOT_TRADED = {"6J"}
PHYSICAL = {"rates", "metals", "ags"}
CME = {"ES": 50, "NQ": 20, "RTY": 50, "NKD": 5, "ZT": 2000, "ZF": 1000, "ZN": 1000, "ZB": 1000, "6E": 125000,
       "6J": 12500000, "6B": 62500, "6A": 100000, "GC": 100, "SI": 5000, "HG": 25000, "CL": 1000, "NG": 10000,
       "ZW": 50, "ZC": 50, "ZS": 50}
FX_SPOT = {"6E": ("EURUSD", False), "6J": ("USDJPY", True), "6B": ("GBPUSD", False), "6A": ("AUDUSD", False)}
LOOKBACK, VOL_COM, VOL_MIN = 260, 60, 120
RISK_PER_MARKET = 0.02          # annual standalone risk per market, fraction of equity (CTA-01 control only)
MAX_NOTIONAL = 2.0              # per market notional cap, multiple of equity
BUFFER = 0.10
CAPITAL = 10_000_000
GROUP_OF = {tk: g for g, L in MARKETS.items() for tk in L}


class TickSlippage:
    """One tick against the order (CTA-BASE-001's cost rule)."""
    def get_slippage_approximation(self, asset, order):
        try:
            return float(asset.symbol_properties.minimum_price_variation)
        except Exception:
            return 0.0


def last_bd_before_month(y, m):
    """Last weekday of the month before (y, m): CME first notice for these products (holidays not modelled)."""
    d = datetime(y, m, 1) - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.date()


class CtaBase002V0(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2009, 6, 1)
        self.set_end_date(2025, 10, 10)
        self.set_cash(CAPITAL)
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.t0 = _time.time()
        self.F, self.tk_of = {}, {}
        self.errors = []
        for tk in GROUP_OF:
            try:
                f = self.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                                    data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0)
                f.set_filter(0, 200)
                self.F[tk] = f
                self.tk_of[f.symbol] = tk
            except Exception as ex:
                self.errors.append(f"add_future {tk}: {type(ex).__name__}: {str(ex)[:150]}")
        self.spot = {}
        for tk, (pair, inv) in FX_SPOT.items():
            try:
                self.spot[tk] = (self.add_forex(pair, Resolution.DAILY, Market.OANDA).symbol, inv)
            except Exception as ex:
                self.errors.append(f"add_forex {pair}: {type(ex).__name__}: {str(ex)[:150]}")
        self.set_security_initializer(self._init_security)
        # per market state
        self.cl = {tk: [] for tk in self.F}                 # continuous (Panama) closes
        self.var = {tk: None for tk in self.F}
        self.nobs = Counter()
        self.last_c = {}                                   # last continuous close
        self.last_h = {}                                   # (contract symbol, close) of the held/mapped contract
        self.V = defaultdict(Counter)                      # counters per market
        self.vmin = defaultdict(lambda: [np.inf, np.inf])   # min held close, min continuous close
        self.first = {}
        self.unit_ex, self.jump_ex = [], []
        self.roll_rows, self.notice_rows, self.expired_rows = [], [], []
        self.roll_today = set()
        # ledger
        self.pos, self.mark, self.ledger, self.fees = defaultdict(float), {}, 0.0, defaultdict(float)
        self.fee_n = defaultdict(float)
        self.led_diff, self.fill_ticks = [], []
        self.order_mark = {}
        self.margin_ratio, self.margin_calls = [], 0
        self.days = 0
        self.log(f"{VERSION}: {len(self.F)} futures added. 6J observed only. Results print at the end.")

    def _init_security(self, sec):
        try:
            if sec.symbol.security_type == SecurityType.FUTURE:
                sec.set_slippage_model(TickSlippage())
        except Exception:
            pass

    # ---------- helpers ----------
    def say(self, text):
        for line in str(text).split("\n"):
            self.log(line if line.strip() else ".")

    def _mult(self, sym):
        try:
            return float(self.securities[sym].symbol_properties.contract_multiplier)
        except Exception:
            return np.nan

    def _priced(self, sym):
        try:
            s_ = self.securities[sym]
            return bool(s_.has_data) and float(s_.price) != 0.0
        except Exception:
            return False

    def _tick(self, sym):
        try:
            return float(self.securities[sym].symbol_properties.minimum_price_variation)
        except Exception:
            return np.nan

    # ---------- events ----------
    def on_margin_call_warning(self):
        self.margin_calls += 1

    def on_order_event(self, oe):
        if oe.status != OrderStatus.FILLED and oe.status != OrderStatus.PARTIALLY_FILLED:
            return
        try:
            sym, q, px = oe.symbol, float(oe.fill_quantity), float(oe.fill_price)
            fee = float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
            m = self._mult(sym)
            mk = self.mark.get(sym)
            if mk is None:
                mk = float(self.securities[sym].price) if self.securities.contains_key(sym) else px
            self.ledger += q * (mk - px) * m - fee
            self.mark[sym] = mk
            self.pos[sym] += q
            tk = self.tk_of.get(sym.canonical, "?")
            self.fees[tk] += fee
            self.fee_n[tk] += abs(q)
            om = self.order_mark.pop(oe.order_id, None)
            t = self._tick(sym)
            if om is not None and t and t > 0:
                self.fill_ticks.append(abs(px - om) / t)
        except Exception:
            self.errors.append(traceback.format_exc())

    def on_data(self, data):
        try:
            self._mark(data)
            self._rolls(data)
            if self.is_warming_up:
                self._observe(data)
                return
            self._observe(data)
            self._check_book()
            self._trade()
            self.days += 1
        except Exception:
            self.errors.append(traceback.format_exc())
            if len(self.errors) <= 5:
                self.log("ERROR (run continues): " + self.errors[-1][-800:])

    def _mark(self, data):
        """Ledger: every held contract marked to its new close; then compared with LEAN's portfolio value."""
        for sym in list(self.pos.keys()):
            b = data.bars.get(sym) if data.bars.contains_key(sym) else None
            if b is None:
                continue
            c = float(b.close)
            if sym in self.mark and self.pos[sym] != 0:
                self.ledger += self.pos[sym] * (c - self.mark[sym]) * self._mult(sym)
            self.mark[sym] = c
        if not self.is_warming_up:
            lean = float(self.portfolio.total_portfolio_value) - CAPITAL
            self.led_diff.append(abs(lean - self.ledger))
            tpv = float(self.portfolio.total_portfolio_value)
            if tpv > 0:
                self.margin_ratio.append(float(self.portfolio.total_margin_used) / tpv)

    def _rolls(self, data):
        self.roll_today = set()
        for csym, ev in data.symbol_changed_events.items():
            tk = self.tk_of.get(csym, "?")
            old, new = ev.old_symbol, ev.new_symbol
            self.roll_today.add(tk)
            try:
                osym = self.symbol(old) if isinstance(old, str) else old
            except Exception:
                osym = old
            exp = None
            try:
                exp = osym.id.date.date()
            except Exception:
                pass
            today = self.time.date()
            self.roll_rows.append((tk, today, (exp - today).days if exp else None))
            if GROUP_OF.get(tk) in PHYSICAL and exp is not None:
                fnd = last_bd_before_month(exp.year, exp.month)
                self.notice_rows.append((tk, today, (today - fnd).days))
            try:
                q = float(self.portfolio[old].quantity)
            except Exception:
                q = 0.0
            if q != 0 and tk not in NOT_TRADED:
                self.liquidate(old, tag="roll out")
                if self._priced(new):
                    self.market_order(new, q, tag="roll in")
                else:
                    self.V[tk]["roll_into_unpriced"] += 1

    def _observe(self, data):
        today = self.time.date()
        for tk, f in self.F.items():
            cs = f.symbol
            if not data.bars.contains_key(cs):
                continue
            c = float(data.bars[cs].close)
            self.first.setdefault(tk, today)
            self.V[tk]["cont_sessions"] += 1
            self.vmin[tk][1] = min(self.vmin[tk][1], c)
            if c <= 0:
                self.V[tk]["cont_le0"] += 1
            prev = self.last_c.get(tk)
            if prev is not None:
                d = c - prev
                a = 1.0 / (1.0 + VOL_COM)
                self.var[tk] = d * d if self.var[tk] is None else (1 - a) * self.var[tk] + a * d * d
                self.nobs[tk] += 1
            self.last_c[tk] = c
            self.cl[tk].append(c)
            if len(self.cl[tk]) > LOOKBACK + 5:
                self.cl[tk].pop(0)
            # held (mapped) contract
            mp = f.mapped
            if mp is None or not data.bars.contains_key(mp):
                self.V[tk]["mapped_missing"] += 1
                continue
            hc = float(data.bars[mp].close)
            self.V[tk]["mapped_sessions"] += 1
            self.vmin[tk][0] = min(self.vmin[tk][0], hc)
            if hc <= 0:
                self.V[tk]["held_le0"] += 1
            ph = self.last_h.get(tk)
            if ph is not None and ph[0] == mp and tk not in self.roll_today:
                dh = hc - ph[1]
                if hc == ph[1]:
                    self.V[tk]["repeat_close"] += 1
                if prev is not None:
                    self.V[tk]["v4_n"] += 1
                    if abs((c - prev) - dh) <= 0.5 * self._tick(mp) + 1e-12:
                        self.V[tk]["v4_agree"] += 1
                if ph[1] > 0 and hc > 0 and abs(math.log10(hc / ph[1])) > 1.5:
                    self.V[tk]["jump_1p5_decades"] += 1
                    if len(self.jump_ex) < 30:
                        self.jump_ex.append((tk, str(today), ph[1], hc))
            self.last_h[tk] = (mp, hc)
            # V1 FX units against the spot of the previous session
            if tk in self.spot:
                ssym, inv = self.spot[tk]
                sp = float(self.securities[ssym].close) if self.securities.contains_key(ssym) else 0.0
                if sp > 0 and hc > 0:
                    ref = 1.0 / sp if inv else sp
                    lr = math.log10(hc / ref)
                    self.V[tk]["v1_n"] += 1
                    if abs(round(lr)) >= 1 and abs(lr - round(lr)) < 0.15:
                        self.V[tk]["v1_unit_err"] += 1
                        if len(self.unit_ex) < 40:
                            self.unit_ex.append((tk, str(today), str(mp.value), hc, ref, round(lr)))

    def _check_book(self):
        today = self.time.date()
        for kv in self.portfolio:
            h = kv.value
            if h.quantity != 0 and h.symbol.security_type == SecurityType.FUTURE:
                try:
                    if h.symbol.id.date.date() < today:
                        self.expired_rows.append((str(h.symbol.value), str(today)))
                except Exception:
                    pass

    def _trade(self):
        eq = float(self.portfolio.total_portfolio_value)
        if eq <= 0:
            return
        for tk, f in self.F.items():
            if tk in NOT_TRADED or tk in self.roll_today:
                continue
            mp = f.mapped
            if mp is None or not self.securities.contains_key(mp) or len(self.cl[tk]) <= LOOKBACK:
                continue
            if not self._priced(mp):
                self.V[tk]["unpriced_mapped_skip"] += 1
                continue
            if self.nobs[tk] < VOL_MIN or not self.var[tk] or self.var[tk] <= 0:
                continue
            m = self._mult(mp)
            if not (m > 0):
                continue
            c = self.cl[tk]
            s = float(np.sign(c[-1] - c[-1 - LOOKBACK]))
            sig_d = math.sqrt(self.var[tk]) * math.sqrt(252.0) * m
            tgt = eq * RISK_PER_MARKET * s / sig_d
            px = abs(float(self.securities[mp].price)) * m
            if px > 0:
                cap = MAX_NOTIONAL * eq / px
                tgt = max(-cap, min(cap, tgt))
            cur = float(self.portfolio[mp].quantity)
            cand = float(round(tgt))
            if cand == cur:
                continue
            if abs(tgt - cur) > max(BUFFER * abs(tgt), 0.5) or np.sign(cand) != np.sign(cur):
                t = self.market_order(mp, cand - cur, tag=f"CTA-01 {tk}")
                try:
                    self.order_mark[t.order_id] = float(self.securities[mp].price)
                except Exception:
                    pass

    # ---------- results ----------
    def on_end_of_algorithm(self):
        L = self.say
        L("=" * 100)
        L(f"{VERSION}: {self.days} trading sessions after warm-up. Errors {len(self.errors)}.")
        for e in self.errors[:3]:
            L("   " + str(e)[-600:])
        rows = []
        for tk, f in self.F.items():
            V = self.V[tk]
            sp = None
            try:
                sp = self.securities[f.symbol].symbol_properties
            except Exception:
                pass
            mult = float(sp.contract_multiplier) if sp else np.nan
            rr = [r[2] for r in self.roll_rows if r[0] == tk and r[2] is not None]
            nr = [r[2] for r in self.notice_rows if r[0] == tk]
            rows.append(dict(mkt=tk, first=str(self.first.get(tk, "-")), cont=V["cont_sessions"], held=V["mapped_sessions"],
                             held_missing=V["mapped_missing"], mult=mult, mult_ok=bool(mult == CME[tk]),
                             tick=float(sp.minimum_price_variation) if sp else np.nan,
                             ccy=str(sp.quote_currency) if sp else "?",
                             rolls=len(rr), roll_to_exp_min=min(rr) if rr else None,
                             rolls_at_or_after_notice=sum(1 for x in nr if x >= 0) if nr else None,
                             notice_worst=max(nr) if nr else None,
                             v4_agree=round(V["v4_agree"] / V["v4_n"], 4) if V["v4_n"] else None,
                             jumps=V["jump_1p5_decades"], fx_unit_err=f"{V['v1_unit_err']}/{V['v1_n']}" if tk in FX_SPOT else "-",
                             held_min=round(self.vmin[tk][0], 4), cont_min=round(self.vmin[tk][1], 4),
                             held_le0=V["held_le0"], cont_le0=V["cont_le0"],
                             repeat=round(V["repeat_close"] / max(V["mapped_sessions"], 1), 4),
                             fee_side=round(self.fees[tk] / self.fee_n[tk], 2) if self.fee_n[tk] else None))
        D = pd.DataFrame(rows)
        st = self.set_runtime_statistic
        for _, r in D.iterrows():
            V = self.V[r["mkt"]]
            st(f"M {r['mkt']}", f"first {r['first']} cont {r['cont']} held {r['held']} miss {r['held_missing']} mult {r['mult']:g} ok {int(r['mult_ok'])} "
               f"tick {r['tick']:g} {r['ccy']} rolls {r['rolls']} r2exp {r['roll_to_exp_min']} notice>=0 {r['rolls_at_or_after_notice']} "
               f"worst {r['notice_worst']} v4 {r['v4_agree']} jumps {r['jumps']} fx {r['fx_unit_err']} hmin {r['held_min']:g} "
               f"cmin {r['cont_min']:g} h<=0 {r['held_le0']} c<=0 {r['cont_le0']} rep {r['repeat']} fee {r['fee_side']} "
               f"skipU {V['unpriced_mapped_skip']} rollU {V['roll_into_unpriced']}")
        cols1 = ["mkt", "first", "cont", "held", "held_missing", "mult", "mult_ok", "tick", "ccy", "rolls", "roll_to_exp_min",
                 "rolls_at_or_after_notice", "notice_worst"]
        cols2 = ["mkt", "v4_agree", "jumps", "fx_unit_err", "held_min", "cont_min", "held_le0", "cont_le0", "repeat", "fee_side"]
        L("V2 V3 V5  coverage, contract specifications and rolls (roll_to_exp_min: fewest calendar days from a roll to the old "
          "contract's expiry; notice: days from first notice to the roll, >= 0 means the roll came on or after first notice):")
        L(D[cols1].to_string(index=False))
        L("V1 V4 V6 V7 V8  units, continuous vs held, prices <= 0, repeated closes, fees per contract side:")
        L(D[cols2].to_string(index=False))
        if self.unit_ex:
            L("V1 FX unit errors (market, session, contract, futures close, spot reference, power of ten), first 40:")
            for r in self.unit_ex:
                L(f"   {r[0]} {r[1]} {r[2]} {r[3]:.6g} vs {r[4]:.6g} (10^{r[5]:+d})")
        if self.jump_ex:
            L("V1 day-on-day jumps of more than 1.5 decades in the held contract (non-roll days), first 30:")
            for r in self.jump_ex:
                L(f"   {r[0]} {r[1]} {r[2]:.6g} -> {r[3]:.6g}")
        st("X unit", "; ".join(f"{r[0]} {r[1]} {r[3]:.5g}/{r[4]:.5g} 10^{r[5]:+d}" for r in self.unit_ex[:12]) or "none")
        st("X jump", "; ".join(f"{r[0]} {r[1]} {r[2]:.5g}>{r[3]:.5g}" for r in self.jump_ex[:12]) or "none")
        st("X expired", f"{len(self.expired_rows)} {self.expired_rows[:4]}")
        L(f"V3 holdings of an expired contract: {len(self.expired_rows)}" + (f"; first {self.expired_rows[:5]}" if self.expired_rows else ""))
        d = np.array(self.led_diff) if self.led_diff else np.array([0.0])
        L(f"V10 ledger against LEAN portfolio value (USD): median |diff| {np.median(d):,.2f}, 99th percentile {np.percentile(d, 99):,.2f}, "
          f"max {d.max():,.2f}, final {d[-1]:,.2f}; final ledger P&L {self.ledger:,.0f}, LEAN P&L "
          f"{float(self.portfolio.total_portfolio_value) - CAPITAL:,.0f}.")
        ft = np.array(self.fill_ticks) if self.fill_ticks else np.array([np.nan])
        L(f"V11 fill price minus the last close when the order was sent, in ticks: {len(self.fill_ticks)} fills, median {np.nanmedian(ft):.2f}, "
          f"share within 1 tick {np.nanmean(ft <= 1.0 + 1e-9):.3f}, max {np.nanmax(ft):.1f}.")
        st("X ledger", f"median {np.median(d):,.2f} p99 {np.percentile(d, 99):,.2f} max {d.max():,.2f} final {d[-1]:,.2f} ledger {self.ledger:,.0f} "
           f"lean {float(self.portfolio.total_portfolio_value) - CAPITAL:,.0f}")
        st("X fills", f"n {len(self.fill_ticks)} median_ticks {np.nanmedian(ft):.2f} within1 {np.nanmean(ft <= 1.0 + 1e-9):.3f} max {np.nanmax(ft):.1f}")
        mr = np.array(self.margin_ratio) if self.margin_ratio else np.array([np.nan])
        st("X margin", f"median {np.nanmedian(mr):.3f} max {np.nanmax(mr):.3f} calls {self.margin_calls}")
        st("X run", f"{VERSION}; days {self.days}; errors {len(self.errors)}; fees {sum(self.fees.values()):,.0f}; "
           f"equity {float(self.portfolio.total_portfolio_value):,.0f}; {_time.time() - self.t0:,.0f}s")
        st("X err", (str(self.errors[0])[-300:] if self.errors else "none"))
        L(f"V9 margin used / equity: median {np.nanmedian(mr):.3f}, max {np.nanmax(mr):.3f}; margin call warnings {self.margin_calls}.")
        L(f"Fees total {sum(self.fees.values()):,.0f} USD. CTA-01 (control, not a result): final equity "
          f"{float(self.portfolio.total_portfolio_value):,.0f}. Runtime {_time.time() - self.t0:,.0f}s. No ObjectStore used.")
