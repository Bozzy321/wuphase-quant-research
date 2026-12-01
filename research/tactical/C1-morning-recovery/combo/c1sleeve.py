# C1 sleeve for the shared USD 1M book with CE-M1-R0 (amendment-3.md). C1 rules unchanged from src/main.py (dbbf9ae):
# PB/LR long signals on daily regular-hours bars of the open-interest continuous series, entry one minute after the next
# regular open, exit at the end of the 4th regular hourly bar, stop 1 sd, 0.5% of USD 1M per sd, open C1 risk <= 2.5% of
# equity, no overnight holding, trading from 2010-01-01. Shared-book additions: entries skipped if margin used after the
# entry would exceed 50% of equity; C1 trades CE's own continuous futures' mapped contracts (minute data is added only for
# the contracts C1 is about to trade); C1 orders carry the tag prefix "C1", fills are routed to the C1 ledger, C1 exits
# use C1's own quantity and cancel only C1's own stop, so CE positions and orders are never touched.
from AlgorithmImports import *
import numpy as np, math, traceback
from collections import defaultdict, deque

C1MK = ["ES", "NQ", "NKD", "ZN", "ZB", "6E", "6J", "GC", "CL", "ZC"]
C1MIC = {"ES": "MES", "NQ": "MNQ", "6E": "M6E", "6J": "MJY", "GC": "MGC", "CL": "MCL"}
C1MSTART = {"MES": datetime(2019, 5, 1), "MNQ": datetime(2019, 5, 1), "M6E": datetime(2009, 3, 1), "MJY": datetime(2010, 12, 1),
            "MGC": datetime(2010, 10, 1), "MCL": datetime(2021, 7, 1)}
RISK, RCAP, WIN, MARCAP, C1START = 5000.0, 0.025, 400, 0.50, datetime(2010, 1, 1)
DAYP = timedelta(hours=6)


def _onset(c):
    return c & ~np.r_[False, c[:-1]]


def _refr(ev, k=10):
    out = np.zeros(len(ev), bool); last = -10 ** 9
    for i in np.flatnonzero(ev):
        if i - last >= k:
            out[i] = True; last = i
    return out


def signals(O, H, L, C):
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
        d = 1
        c = (T12 == d) & (T60b == d) & (d * (C - lag(C, 5)) / sd <= -2)
        out["PB"] = _refr(_onset(np.nan_to_num(c, nan=0).astype(bool)))[-1]
        s_ = _onset(np.nan_to_num((-d * r3 >= 3) & (tr3 >= 2 * a20b), nan=0).astype(bool))
        e_ = np.zeros(n, bool)
        for s in np.flatnonzero(s_):
            for t in range(s + 1, min(s + 6, n)):
                if d * (C[t] - C[t - 1]) > 0:
                    e_[t] = True; break
        out["LR"] = _refr(e_)[-1]
    return out, sd[-1]


class DailyView:
    """What CE's on_data sees: only daily-period bars (minute bars added for C1 are hidden) and the chains."""
    class _B(dict):
        def contains_key(self, k):
            return k in self

    def __init__(self, data):
        self.bars = DailyView._B()
        for kv in data.bars:
            b = kv.value
            if b.period >= DAYP:
                self.bars[kv.key] = b
        self.future_chains = data.future_chains


def daily_view(a, data):
    """CE's view of the slice. For contracts C1 subscribed at minute resolution, if the session's daily bar is missing
    from the slice at the last regular minute (overwritten by the minute bar of the same symbol), inject the daily bar
    aggregated from the session's minute bars (counted)."""
    v = DailyView(data)
    C = a.c1
    for sym in C["subs"]:
        if sym in v.bars:
            C["cnt"]["daily_present"] += 1
            continue
        b = data.bars.get(sym)
        if b is None or b.period >= DAYP:
            continue
        try:
            sec = a.securities[sym]
            lt = b.end_time
            cl = sec.exchange.hours.get_next_market_close(lt - timedelta(minutes=1), False)
            if lt >= cl:
                g = C["agg"].get(sym)
                if g is not None and g[0] == lt.date():
                    v.bars[sym] = TradeBar(lt - timedelta(days=1), sym, g[1], g[2], g[3], g[4], g[5], timedelta(days=1))
                    C["cnt"]["daily_injected"] += 1
        except Exception:
            C["err"].append(traceback.format_exc()[-200:])
    return v


def init(a):
    a.c1 = dict(agg={}, win={tk: None for tk in C1MK}, refetch={tk: True for tk in C1MK}, dbar={}, pend={}, trd={}, done=[],
                cnt=defaultdict(int), err=[], subs=set(), monthly=defaultdict(float), daily_pnl=defaultdict(float),
                eq=[], dbg=[], maxmar=0.0, net_same=0, net_opp=0, mar_skip=0, last_tpv=None)
    for tk in C1MK:
        if tk not in a.F:
            a.c1["err"].append(f"missing {tk}"); continue
        s = a.F[tk].symbol
        a.schedule.on(a.date_rules.every_day(s), a.time_rules.after_market_open(s, 1), lambda tk=tk: _enter(a, tk))
        a.schedule.on(a.date_rules.every_day(s), a.time_rules.before_market_close(s, 1), lambda tk=tk: _flat(a, tk, "close"))
    a.schedule.on(a.date_rules.every_day(), a.time_rules.at(18, 0), lambda: _decide(a))


def on_data(a, data):
    C = a.c1
    try:
        for s, e in data.symbol_changed_events.items():
            for tk in C1MK:
                if tk in a.F and a.F[tk].symbol == s:
                    C["refetch"][tk] = True
        for sym in C["subs"]:
            b = data.bars.get(sym)
            if b is None or b.period >= DAYP:
                continue
            dt = b.end_time.date(); g = C["agg"].get(sym)
            if g is None or g[0] != dt:
                C["agg"][sym] = [dt, float(b.open), float(b.high), float(b.low), float(b.close), float(b.volume)]
            else:
                g[2] = max(g[2], float(b.high)); g[3] = min(g[3], float(b.low)); g[4] = float(b.close); g[5] += float(b.volume)
        for tk in C1MK:
            f = a.F.get(tk)
            if f is None:
                continue
            b = data.bars.get(f.symbol)
            if b is not None and b.period >= DAYP:
                C["dbar"][tk] = (b.end_time.date(), float(b.open), float(b.high), float(b.low), float(b.close))
        for tk, x in list(C["trd"].items()):
            b = data.bars.get(x["sym"])
            if b is None or b.period >= DAYP or x["ep"] is None:
                continue
            lt = a.securities[x["sym"]].local_time
            if lt <= x["xt"]:
                if not x["stopped"]:
                    x["mfe"] = max(x["mfe"], (b.high - x["ep"]))
                    x["mae"] = min(x["mae"], (b.low - x["ep"]))
                x["pxx"] = float(b.close)
            x["last"] = float(b.close)
            if lt >= x["xt"] and not x["exited"]:
                _flat(a, tk, "time")
        tm = a.portfolio.total_margin_used / max(a.portfolio.total_portfolio_value, 1.0)
        if tm > C["maxmar"]:
            C["maxmar"] = tm
    except Exception:
        C["err"].append(traceback.format_exc()[-300:])


def _hist(a, tk):
    h = a.history(a.F[tk].symbol, WIN, Resolution.DAILY)
    if h is None or len(h) == 0:
        return None
    h = h.reset_index()
    g = h.groupby("time")[["open", "high", "low", "close"]].last().astype(float).dropna()
    return dict(d=deque([t.date() for t in g.index], maxlen=WIN), O=deque(g.open.values, maxlen=WIN), H=deque(g.high.values, maxlen=WIN),
                L=deque(g.low.values, maxlen=WIN), C=deque(g.close.values, maxlen=WIN))


def _decide(a):
    C = a.c1
    try:
        _sweep(a)
        if a.time.weekday() >= 5:
            return
        C["eq"].append((a.time.date(), float(a.portfolio.total_portfolio_value), sum(C["daily_pnl"].values())))
        if len(C["dbg"]) < 6:
            C["dbg"].append(" ".join(f"{k}:{v[0]}" for k, v in list(C["dbar"].items())[:3]) + f" @ {a.time:%y%m%d %H%M}")
        for tk in C1MK:
            db = C["dbar"].get(tk)
            if db is None or db[0] != a.time.date():
                continue
            w = C["win"][tk]
            if C["refetch"][tk] or w is None:
                w = _hist(a, tk); C["win"][tk] = w; C["refetch"][tk] = False; C["cnt"]["refetch"] += 1
                if w is None:
                    continue
            if w["d"][-1] != db[0]:
                w["d"].append(db[0]); w["O"].append(db[1]); w["H"].append(db[2]); w["L"].append(db[3]); w["C"].append(db[4])
            if len(w["C"]) < 300 or a.time < C1START:
                continue
            sig, sd = signals(np.array(w["O"]), np.array(w["H"]), np.array(w["L"]), np.array(w["C"]))
            if not (sd == sd and sd > 0):
                continue
            if sig["PB"] or sig["LR"]:
                C["pend"][tk] = (1, sd, "PB" if sig["PB"] else "LR")
                C["cnt"]["sig_" + C["pend"][tk][2]] += 1
                for k in [tk] + ([C1MIC[tk]] if tk in C1MIC else []):
                    f = a.F.get(k)
                    if f is not None and f.mapped is not None and f.mapped not in C["subs"]:
                        try:
                            a.add_future_contract(f.mapped, Resolution.MINUTE, extended_market_hours=False)
                            C["subs"].add(f.mapped); C["cnt"]["subs"] += 1
                        except Exception:
                            C["err"].append(traceback.format_exc()[-200:])
    except Exception:
        C["err"].append(traceback.format_exc()[-300:])


def _enter(a, tk):
    C = a.c1
    try:
        p = C["pend"].pop(tk, None)
        if p is None or tk in C["trd"]:
            return
        s, sd, kind = p
        f = a.F[tk]; sym = f.mapped
        if sym is None or not a.securities.contains_key(sym):
            C["cnt"]["no_contract"] += 1; return
        mult = float(a.securities[sym].symbol_properties.contract_multiplier)
        n = int(math.floor(RISK / (sd * mult)))
        use = sym
        if n < 2 and tk in C1MIC and C1MIC[tk] in a.F:
            ms = a.F[C1MIC[tk]].mapped
            if ms is not None and a.securities.contains_key(ms) and a.time >= C1MSTART[C1MIC[tk]] and float(a.securities[ms].price) > 0:
                mm = float(a.securities[ms].symbol_properties.contract_multiplier)
                nm = int(math.floor(RISK / (sd * mm)))
                if nm >= 1:
                    use, n, mult = ms, nm, mm
        if n < 1:
            C["cnt"]["skip_size"] += 1; return
        sec = a.securities[use]
        if float(sec.price) <= 0:
            C["cnt"]["no_price"] += 1; return
        ld = sec.get_last_data()
        if ld is None or (sec.local_time - ld.end_time).total_seconds() > 600:
            C["cnt"]["stale"] += 1; return
        openrisk = sum(x["q"] * x["mult"] * x["sd"] for x in C["trd"].values() if not x["exited"])
        tpv = float(a.portfolio.total_portfolio_value)
        if openrisk + n * mult * sd > RCAP * tpv:
            C["cnt"]["skip_risk"] += 1; return
        try:
            im = float(sec.buying_power_model.get_initial_margin_requirement(InitialMarginParameters(sec, n)).value)
        except Exception:
            im = 0.0; C["cnt"]["margin_unknown"] += 1
        if a.portfolio.total_margin_used + im > MARCAP * tpv:
            C["mar_skip"] += 1; return
        cep = a.pos.get(use, 0.0) if hasattr(a, "pos") else 0.0
        if cep != 0:
            if np.sign(cep) == s:
                C["net_same"] += 1
            else:
                C["net_opp"] += 1
        lt = sec.local_time; op = lt - timedelta(minutes=1)
        first_end = op.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        C["trd"][tk] = dict(tk=tk, sym=use, s=s, q=n, mult=mult, sd=sd, kind=kind, xt=first_end + timedelta(hours=3), d0=a.time,
                            ep=None, mfe=0.0, mae=0.0, pxx=None, last=None, stopped=False, exited=False, stop=None, fees=0.0,
                            cash=0.0, held=0.0, ce_pos=cep, micro=use != sym)
        a.market_order(use, s * n, tag=f"C1 entry {kind} {tk}")
        C["cnt"]["entries"] += 1
    except Exception:
        C["err"].append(traceback.format_exc()[-300:])


def _flat(a, tk, why):
    C = a.c1
    x = C["trd"].get(tk)
    if x is None or x["exited"]:
        return
    try:
        if x["stop"] is not None and not x["stopped"]:
            x["stop"].cancel()
        x["exited"] = True; x["why"] = why
        if x["held"] != 0:
            a.market_order(x["sym"], -x["held"], tag=f"C1 exit {why} {tk}")
    except Exception:
        C["err"].append(traceback.format_exc()[-300:])


def on_order_event(a, oe):
    """Returns True if the event belongs to C1 (then CE's handler is not called)."""
    try:
        o = a.transactions.get_order_by_id(oe.order_id)
        tag = str(o.tag) if o is not None and o.tag is not None else ""
    except Exception:
        tag = ""
    if not tag.startswith("C1"):
        return False
    C = a.c1
    try:
        if oe.status not in (OrderStatus.FILLED, OrderStatus.PARTIALLY_FILLED) or oe.fill_quantity == 0:
            return True
        tk = tag.split()[-1]
        x = C["trd"].get(tk)
        if x is None:
            C["cnt"]["orphan_fill"] += 1; return True
        q, px = float(oe.fill_quantity), float(oe.fill_price)
        fee = float(oe.order_fee.value.amount) if oe.order_fee is not None else 0.0
        x["fees"] += fee; x["cash"] += -q * px * x["mult"]; x["held"] += q
        if x["ep"] is None:
            x["ep"] = px
            x["stop"] = a.stop_market_order(x["sym"], -x["s"] * x["q"], px - x["s"] * x["sd"], tag=f"C1 stop {tk}")
        elif x["stop"] is not None and oe.order_id == x["stop"].order_id:
            x["stopped"] = True
            if not x["exited"]:
                x["exited"] = True; x["why"] = "stop"
    except Exception:
        C["err"].append(traceback.format_exc()[-300:])
    return True


def _finalize(a, x):
    C = a.c1
    pnl = x["cash"] - x["fees"]
    C["done"].append(dict(d0=x["d0"], tk=x["tk"], pnl=pnl, fees=x["fees"], risk=x["q"] * x["mult"] * x["sd"], why=x.get("why", "?"),
                          up4=(x["pxx"] - x["ep"]) if x["pxx"] is not None and x["ep"] is not None else np.nan, ce_pos=x["ce_pos"]))
    C["monthly"][x["d0"].strftime("%y%m")] += pnl
    C["daily_pnl"][x["d0"].date()] += pnl


def _sweep(a):
    C = a.c1
    for tk, x in list(C["trd"].items()):
        if x["exited"] and abs(x["held"]) < 1e-9 and a.time.date() > x["d0"].date():
            if x["ep"] is not None:
                _finalize(a, x)
            del C["trd"][tk]


def _metrics(E):
    E = np.asarray(E, float)
    r = E[1:] / E[:-1] - 1
    yrs = len(r) / 252.0
    cagr = (E[-1] / E[0]) ** (1 / yrs) - 1 if yrs > 0 else np.nan
    sh = r.mean() / r.std() * math.sqrt(252) if r.std() > 0 else np.nan
    pk = np.maximum.accumulate(E); dd = E / pk - 1; mdd = dd.min()
    w21 = (E[21:] / E[:-21] - 1).min() if len(E) > 21 else np.nan
    dur, cur = 0, 0
    for v in dd:
        cur = cur + 1 if v < 0 else 0
        dur = max(dur, cur)
    return cagr, sh, mdd, (cagr / -mdd if mdd < 0 else np.nan), w21, dur


def report(a):
    st = a.set_runtime_statistic
    C = a.c1
    try:
        for tk, x in list(C["trd"].items()):
            if x["ep"] is not None:
                _finalize(a, x)
        D = C["done"]
        st("C1S trades", f"n {len(D)} net {sum(r['pnl'] for r in D):,.0f} fees {sum(r['fees'] for r in D):,.0f} risk/trade {np.mean([r['risk'] for r in D]) if D else 0:,.0f} win {np.mean([r['pnl'] > 0 for r in D]) if D else 0:.0%} counts {dict(C['cnt'])}"[:200])
        st("C1S dbg", " | ".join(C["dbg"])[:200])
        st("C1S shared", f"margin skips {C['mar_skip']} netting: CE held same dir {C['net_same']} opposite {C['net_opp']} maxmargin(total) {C['maxmar']:.1%} errors {len(C['err'])} {(C['err'][0][:80] if C['err'] else '')}"[:200])
        for p, lo, hi in (("10-16", 2009, 2016), ("17-22", 2017, 2022), ("23-26", 2023, 2026)):
            X = [r for r in D if lo <= r["d0"].year <= hi]
            st(f"C1S {p}", f"n {len(X)} net {sum(r['pnl'] for r in X):,.0f}")
        eq = [e for e in C["eq"] if e[0] >= datetime(2010, 1, 1).date()]
        if len(eq) > 300:
            E = np.array([e[1] for e in eq]); P = np.array([e[2] for e in eq]); P = P - P[0]
            Ece = E - P   # combined equity minus C1's cumulative realised P&L = CE sleeve inside the shared book
            for nm, S in (("COMBO", E), ("CEsleeve", Ece)):
                m = _metrics(S)
                st(f"C1S {nm} all", f"CAGR {m[0]:+.2%} Sharpe {m[1]:.2f} maxDD {m[2]:.1%} Calmar {m[3]:.2f} worst21 {m[4]:+.1%} DDdur {m[5]} sessions")
                ds = np.array([e[0] for e in eq])
                for p, lo, hi in (("10-16", 2010, 2016), ("17-22", 2017, 2022), ("23-26", 2023, 2026)):
                    k = np.array([lo <= d.year <= hi for d in ds])
                    if k.sum() > 30:
                        mm = _metrics(S[k])
                        st(f"C1S {nm} {p}", f"CAGR {mm[0]:+.2%} Sharpe {mm[1]:.2f} maxDD {mm[2]:.1%} worst21 {mm[4]:+.1%}")
            # months the CE sleeve lost
            mon = defaultdict(lambda: [None, None, 0.0, 0.0])
            for (d, e, pc), ece in zip(eq, Ece):
                k = d.strftime("%y%m")
                if mon[k][0] is None:
                    mon[k][0] = ece; mon[k][2] = pc
                mon[k][1] = ece; mon[k][3] = pc
            keys = sorted(mon)
            ce_m, c1_m = [], []
            for i, k in enumerate(keys):
                prev_e = mon[keys[i - 1]][1] if i else mon[k][0]
                prev_p = mon[keys[i - 1]][3] if i else mon[k][2]
                ce_m.append(mon[k][1] - prev_e); c1_m.append(mon[k][3] - prev_p)
            ce_m, c1_m = np.array(ce_m), np.array(c1_m)
            lose = ce_m < 0
            st("C1S CE losing months", f"n {int(lose.sum())} of {len(ce_m)}; CE sum {ce_m[lose].sum():,.0f}; C1 sum in them {c1_m[lose].sum():,.0f}; C1 positive in {int((c1_m[lose] > 0).sum())}; corr monthly CE,C1 {np.corrcoef(ce_m, c1_m)[0, 1]:+.2f}")
            ms = " ".join(f"{k}:{c:+.0f}/{p:+.0f}" for k, c, p in zip(keys, ce_m / 1e3, c1_m / 1e3))
            for i in range(0, min(len(ms), 2900), 190):
                st(f"C1S M{i // 190:02d}", ms[i:i + 190])
    except Exception:
        st("C1S report error", traceback.format_exc()[-200:])
