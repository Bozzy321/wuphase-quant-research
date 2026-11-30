# WuPhase CTA EVAL preflight (data integrity and contract availability only; NO orders, NO P&L, NO strategy logic)
# Mirrors the frozen contract-selection rules (_contract_month, _roll_date, _target) to check that a valid contract
# exists on every session, and records QC symbol properties, chain coverage, bar counts and price sanity.
from AlgorithmImports import *
import math
from collections import defaultdict, Counter
import numpy as np
from pfcfg import START, END, MARKETS, PHYSICAL, CYCLE, NEXT_MONTH_CONTRACT, LABEL

ROLL_BDAYS = 5
GROUP_OF = {tk: g for g, L in MARKETS.items() for tk in L}
MCODE = {c: i + 1 for i, c in enumerate("FGHJKMNQUVXZ")}


class Preflight(QCAlgorithm):

    def initialize(self):
        self.set_start_date(*START)
        self.set_end_date(*END)
        self.set_cash(10_000_000)
        self.F, self.tk_of, self.err = {}, {}, []
        for tk in GROUP_OF:
            try:
                f = self.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                                    data_mapping_mode=DataMappingMode.OPEN_INTEREST, contract_depth_offset=0)
                f.set_filter(0, 400)
                self.F[tk] = f
                self.tk_of[f.symbol] = tk
            except Exception as ex:
                self.err.append(f"add_future {tk}: {str(ex)[:100]}")
        self.chain = {tk: [] for tk in self.F}
        self.props = {}
        self.first, self.last = {}, {}
        self.bars_y = defaultdict(Counter)
        self.no_target = Counter()
        self.sessions = Counter()
        self.months_seen = defaultdict(set)
        self.mmatch = defaultdict(Counter)
        self.sel = {}
        self.sel_px = {}
        self.zero = Counter()
        self.jump = Counter()
        self.nchg = Counter()
        self.notional = defaultdict(dict)
        self.rolls = Counter()
        self.sel_nobar = Counter()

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

    def on_data(self, data):
        today = np.datetime64(self.time.date())
        for kv in data.future_chains:
            tk = self.tk_of.get(kv.key)
            if tk is None:
                continue
            self.chain[tk] = [(c.symbol, c.expiry) for c in kv.value]
            for c in kv.value:
                v = str(c.symbol.value)
                try:
                    code = v[len(tk)] if v.startswith(tk) else v[-3]
                    cm = MCODE.get(code)
                    if cm is not None:
                        self.months_seen[tk].add(cm)
                        self.mmatch[tk]["ok" if self._contract_month(tk, c.expiry)[1] == cm else "bad"] += 1
                except Exception:
                    pass
        for tk, f in self.F.items():
            if tk not in self.props:
                try:
                    sp = self.securities[f.symbol].symbol_properties
                    self.props[tk] = (float(sp.contract_multiplier), float(sp.minimum_price_variation), str(sp.quote_currency))
                except Exception:
                    pass
            if not data.bars.contains_key(f.symbol):
                continue
            self.sessions[tk] += 1
            d = self.time.date()
            self.first.setdefault(tk, d)
            self.last[tk] = d
            self.bars_y[tk][d.year] += 1
            t = self._target(tk, today)
            if t is None:
                self.no_target[tk] += 1
                continue
            sym = t[0]
            if self.sel.get(tk) is not None and self.sel[tk] != sym:
                self.rolls[tk] += 1
                self.sel_px.pop(tk, None)
            self.sel[tk] = sym
            if data.bars.contains_key(sym):
                c = float(data.bars[sym].close)
                p = self.sel_px.get(tk)
                if p is not None and p > 0:
                    self.nchg[tk] += 1
                    if c == p:
                        self.zero[tk] += 1
                    if abs(c / p - 1) > 0.25:
                        self.jump[tk] += 1
                self.sel_px[tk] = c
                m = self.props.get(tk, (float("nan"),))[0]
                if d.month == 6 and d.year not in self.notional[tk]:
                    self.notional[tk][d.year] = c * m
            else:
                self.sel_nobar[tk] += 1

    def on_end_of_algorithm(self):
        st = lambda k, v: self.set_runtime_statistic(k, str(v)[:200])
        st("PF run", f"{LABEL} {START} to {END}; markets {len(self.F)}; errors {len(self.err)} {'; '.join(self.err)[:120]}")
        for tk in GROUP_OF:
            m, tick, ccy = self.props.get(tk, (float("nan"), float("nan"), "?"))
            by = self.bars_y.get(tk, {})
            ys = sorted(by)
            full = [by[y] for y in ys[1:-1]] or [0]
            nt = self.notional.get(tk, {})
            ny = sorted(nt)
            smp = " ".join(f"{y % 100:02d}:{nt[y] / 1e3:,.0f}k" for y in (ny[:1] + ny[len(ny) // 2:len(ny) // 2 + 1] + ny[-1:]) if ny)
            st(f"PF {tk} a", f"{GROUP_OF[tk]} mult {m:g} tick {tick:g} tv {m * tick:g} {ccy}; cyc {''.join('FGHJKMNQUVXZ'[i - 1] for i in CYCLE[tk])} "
               f"seen {''.join('FGHJKMNQUVXZ'[i - 1] for i in sorted(self.months_seen[tk]))}; map ok {self.mmatch[tk]['ok']} bad {self.mmatch[tk]['bad']}; "
               f"phys {int(GROUP_OF[tk] in PHYSICAL)} nxt {int(tk in NEXT_MONTH_CONTRACT)}; notional {smp}")
            st(f"PF {tk} b", f"{self.first.get(tk)}..{self.last.get(tk)} n {self.sessions[tk]}; bars/yr {min(full)}-{max(full)}; "
               f"no-target {self.no_target[tk]}; sel-nobar {self.sel_nobar[tk]}; rolls {self.rolls[tk]}; "
               f"zero {self.zero[tk] / max(self.nchg[tk], 1):.3f}; jump25 {self.jump[tk]}")
