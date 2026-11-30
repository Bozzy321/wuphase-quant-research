# WuPhase CE-003 structural CTA reporting module (registration 2026-11-30). Reporting only: nothing here changes a
# target, an order or any state the harness trades on. Used by main_c3.py (CE-002 main plus two hooks).
# day(): once per decision, after the targets: (1) the R0 and R1 targets recomputed on the same state and compared;
# (2) cumulative costs and per market P&L split by asset class and by the side of the position held.
# report(): periods net and gross, cost stress, tails, drawdown durations, crisis windows, concentration breaches.
import math
import traceback
from collections import defaultdict
from datetime import date
import numpy as np
from wpcfg import MARKETS

TV, IDM_CAP = 0.10, 2.5
GOF = {tk: g for g, L in MARKETS.items() for tk in L}
CLS = sorted(MARKETS)
PER = [("2010-12", date(1900, 1, 1), date(2012, 12, 31)), ("2013-16", date(2013, 1, 1), date(2016, 12, 31)),
       ("2017-19", date(2017, 1, 1), date(2019, 12, 31)), ("2020-22", date(2020, 1, 1), date(2022, 12, 31)),
       ("2023-26", date(2023, 1, 1), date(2100, 1, 1)), ("full", date(1900, 1, 1), date(2100, 1, 1))]
CRI = [("2011Aug", date(2011, 8, 1), date(2011, 8, 31)), ("2014H2", date(2014, 7, 1), date(2014, 12, 31)),
       ("2015Aug", date(2015, 8, 1), date(2015, 8, 31)), ("2018Q4", date(2018, 10, 1), date(2018, 12, 31)),
       ("2020FebApr", date(2020, 2, 1), date(2020, 4, 30)), ("2022", date(2022, 1, 1), date(2022, 12, 31)),
       ("2025Apr", date(2025, 4, 1), date(2025, 4, 30))]


def _init(self):
    if not hasattr(self, "c3"):
        self.c3 = dict(rows=[], last=defaultdict(float), lq=defaultdict(float), cf=[], cause=defaultdict(int))


def _rk(v, C):
    return math.sqrt(max(float(v @ C @ v), 0.0))


def day(self, keys, tgt, tgt_sym, tpv, FP, a, C):
    try:
        _init(self)
        X = self.c3
        # (2) P&L since the previous decision, by class and by side of the position held (from the fill ledger)
        q = defaultdict(float)
        for sym, v in self.pos.items():
            if v != 0:
                q[self.tk_of.get(sym.canonical, "?")] += v
        cl = [0.0] * len(CLS)
        lo = sh = 0.0
        for tk in self.F:
            dp = self.pnl_mkt[tk] - X["last"][tk]
            X["last"][tk] = self.pnl_mkt[tk]
            if dp == 0:
                continue
            cl[CLS.index(GOF[tk])] += dp
            s = np.sign(q[tk]) if q[tk] != 0 else np.sign(X["lq"][tk])
            if s > 0:
                lo += dp
            elif s < 0:
                sh += dp
        for tk in self.F:
            X["lq"][tk] = q[tk]
        X["rows"].append((self.time.date(), float(tpv), float(self.fees), float(getattr(self, "tickc", 0.0)), cl, lo, sh))
        # (1) counterfactual R0 and R1 targets on the same state
        K = [k for k in keys if self.risk[k].vb and self.risk[k].vb > 0]
        if not K or tpv <= 0:
            return
        sd = np.array([math.sqrt(self.risk[k].vb) for k in K])
        av = np.array([a[k] for k in K])
        F = np.array([FP[k] for k in K], dtype=float)
        cap = np.array([self.capq.get(k, 1e18) for k in K])
        if C is not None:
            ix = [keys.index(k) for k in K]
            Cm = C[np.ix_(ix, ix)]
        else:
            Cm = np.eye(len(K))
        xh = np.array([a[k] * np.sign(FP[k]) for k in keys])
        pv = _rk(xh, C) if C is not None else 0.0
        idm0 = min(IDM_CAP, 1.0 / pv) if pv > 0 else 1.0
        n0u = av * F * TV / math.sqrt(252.0) * tpv * idm0 / sd
        d = av * F
        qd = _rk(d, Cm)
        mF = min(float(np.mean(np.abs(F))), 2.0)
        Kf = TV * tpv / math.sqrt(252.0) * mF / qd if qd > 0 else 0.0
        n1u = Kf * d / sd
        n0, n1 = np.clip(n0u, -cap, cap), np.clip(n1u, -cap, cap)
        r0, r1 = np.round(n0), np.round(n1)
        df = np.abs(r1 - r0)
        fl = []
        if pv > 0 and 1.0 / pv > IDM_CAP:
            fl.append("idmcap")
        if np.any(F == 0):
            fl.append("zeroF")
        if C is None:
            fl.append("nocorr")
        if len(K) != len(keys):
            fl.append("norisk")
        if np.any(np.abs(n0u) > cap) or np.any(np.abs(n1u) > cap):
            fl.append("notional")
        if df.sum() > 0:
            X["cause"]["+".join(fl) or "unflagged"] += 1
        sc = (Kf / (TV / math.sqrt(252.0) * tpv * idm0)) if idm0 > 0 else 1.0
        X["cf"].append((self.time.date(), float(df.sum()), float(df.max()), float(np.abs(r0).sum()), float(sc),
                        int("idmcap" in fl), 1.0 / pv if pv > 0 else float("nan"), len(K)))
    except Exception:
        self.errors.append("c3_day " + traceback.format_exc()[-300:])


def _st(r):
    if len(r) < 2:
        return "n/a"
    cg = 100 * (float(np.prod(1 + r)) ** (252.0 / len(r)) - 1)
    v = float(r.std() * math.sqrt(252))
    s = float(r.mean() / r.std() * math.sqrt(252)) if r.std() > 0 else float("nan")
    return f"{cg:+.2f}/{100 * v:.2f}/{s:.2f}"


def _worst(r, k):
    if len(r) < k:
        return float("nan"), -1
    c = np.concatenate([[0.0], np.cumsum(np.log1p(r))])
    w = c[k:] - c[:-k]
    i = int(np.argmin(w))
    return 100 * (math.exp(float(w[i])) - 1), i + k


def report(self):
    def st(k, v):
        v = str(v)
        for i in range(0, max(len(v), 1), 190):
            self.set_runtime_statistic(k + ("" if i == 0 else f" .{i // 190}"), v[i:i + 190])
    try:
        _init(self)
        X = self.c3
        R = getattr(self, "ra", {}).get("rows", [])
        d0 = next((r["day"] for r in R if r.get("H", 0) > 0), None)
        rows = [x for x in X["rows"] if d0 is not None and str(x[0]) >= d0]
        if len(rows) < 3:
            st("C3 error", "too few rows")
            return
        D = [x[0] for x in rows]
        E = np.array([x[1] for x in rows])
        cost = np.array([x[2] + x[3] for x in rows])
        tick = np.array([x[3] for x in rows])
        rn = E[1:] / E[:-1] - 1
        rg = rn + np.diff(cost) / E[:-1]
        D1 = D[1:]
        yrs = len(rn) / 252.0
        out = []
        for nm, a_, b_ in PER:
            m = np.array([a_ <= d <= b_ for d in D1])
            out.append(f"{nm} net {_st(rn[m])} gross {_st(rg[m])}")
        st("C3 periods", "CAGR%/vol%/Sharpe (no risk-free) " + "; ".join(out))
        s2 = rn - np.diff(tick) / E[:-1]
        s3 = rn - 2 * np.diff(tick) / E[:-1]
        meq = float(E.mean())
        st("C3 costs", f"fees+1tick per yr {100 * (cost[-1] - cost[0]) / yrs / meq:.2f}% of mean equity; of which 1 tick "
           f"{100 * (tick[-1] - tick[0]) / yrs / meq:.2f}%; fees {100 * ((cost[-1] - tick[-1]) - (cost[0] - tick[0])) / yrs / meq:.2f}%; "
           f"stress recomputed (first order): 1x {_st(rn)} 2x slippage {_st(s2)} 3x slippage {_st(s3)}")
        dd = E / np.maximum.accumulate(E) - 1
        it = int(np.argmin(dd))
        ip = int(np.argmax(E[:it + 1]))
        rec = next((j for j in range(it, len(E)) if E[j] >= E[ip]), None)
        uw, best, s0 = 0, (0, 0, 0), None
        for j in range(len(E)):
            if dd[j] < 0:
                if s0 is None:
                    s0 = j
                if j - s0 + 1 > best[0]:
                    best = (j - s0 + 1, s0, j)
            else:
                s0 = None
        w = {k: _worst(rn, k) for k in (1, 5, 21, 63)}
        st("C3 tails", f"maxDD {100 * dd[it]:.2f}% peak {D[ip]} trough {D[it]} ({it - ip} sessions) recovered "
           f"{D[rec] if rec is not None else 'not by end'} ({(rec - it) if rec is not None else len(E) - 1 - it} sessions after trough); "
           + "; ".join(f"worst {k} {w[k][0]:.2f}% to {D1[w[k][1] - 1] if w[k][1] > 0 else '-'}" for k in (1, 5, 21, 63)))
        st("C3 underwater", f"longest underwater {best[0]} sessions from {D[best[1] - 1] if best[1] > 0 else D[0]} to {D[best[2]]}"
           f"{' (open at end)' if dd[-1] < 0 and best[2] == len(E) - 1 else ''}; share of sessions underwater {100 * np.mean(dd < 0):.1f}%; "
           f"current dd {100 * dd[-1]:.2f}%")
        C_ = np.array([x[4] for x in rows])
        L_ = np.array([x[5] for x in rows])
        S_ = np.array([x[6] for x in rows])
        st("C3 classes", "full P&L $k " + " ".join(f"{c} {C_[1:, i].sum() / 1e3:+,.0f}" for i, c in enumerate(CLS)) +
           f"; long {L_[1:].sum() / 1e3:+,.0f} short {S_[1:].sum() / 1e3:+,.0f}")
        cr = []
        for nm, a_, b_ in CRI:
            m = np.array([a_ <= d <= b_ for d in D1])
            if not m.any():
                cr.append(f"{nm} n/a")
                continue
            ret = 100 * (float(np.prod(1 + rn[m])) - 1)
            cr.append(f"{nm} {ret:+.1f}% [" + " ".join(f"{c[:2]}{C_[1:][m, i].sum() / 1e3:+.0f}" for i, c in enumerate(CLS)) +
                      f" L{L_[1:][m].sum() / 1e3:+.0f} S{S_[1:][m].sum() / 1e3:+.0f}]")
        st("C3 crises", "return and P&L $k by class (ag en eq fx me ra), long, short: " + "; ".join(cr))
        dv = [x for x in getattr(self, "ce", {}).get("div", []) if x is not None]
        if dv:
            A = np.array(dv)
            ds, ed, ms = A[:, 5], A[:, 3], A[:, 4]
            b5, b6, e3 = ds > 0.5, ds > 0.6, ed < 3
            run, mx = 0, 0
            for b in b5:
                run = run + 1 if b else 0
                mx = max(mx, run)
            st("C3 conc", f"days {len(A)}; largest market share mean {ms.mean():.3f} max {ms.max():.3f}; largest driver share mean "
               f"{ds.mean():.3f} max {ds.max():.3f}; above 50% {100 * b5.mean():.1f}% of days (mean excess "
               f"{(ds[b5] - 0.5).mean() if b5.any() else 0:.3f}, longest run {mx}); above 60% {100 * b6.mean():.1f}% (mean excess "
               f"{(ds[b6] - 0.6).mean() if b6.any() else 0:.3f}); effective drivers below 3 {100 * e3.mean():.1f}% (mean shortfall "
               f"{(3 - ed[e3]).mean() if e3.any() else 0:.3f}, min {ed.min():.2f}); markets above 50% {100 * np.mean(ms > 0.5):.1f}%")
        cf = [x for x in X["cf"] if d0 is not None and str(x[0]) >= d0]
        if cf:
            A = np.array([x[1:] for x in cf], dtype=float)
            dd_ = A[:, 0] > 0
            ic = A[:, 4] > 0
            st("C3 r0r1", f"days {len(A)}; days R1 and R0 rounded targets differ {100 * dd_.mean():.1f}%; contracts differing per such day "
               f"mean {A[dd_, 0].mean() if dd_.any() else 0:.2f} max-market {A[:, 1].max():.0f}; abs R0 contracts mean {A[:, 2].mean():.1f}; "
               f"IDM cap binding {100 * ic.mean():.1f}% of days (uncapped IDM mean on those {np.nanmean(A[ic, 5]) if ic.any() else 0:.2f} "
               f"max {np.nanmax(A[ic, 5]) if ic.any() else 0:.2f}); R1/R0 scale mean {A[:, 3].mean():.3f} max {A[:, 3].max():.3f}; "
               f"diff days with cap binding {100 * np.mean(ic[dd_]) if dd_.any() else 0:.1f}%; causes " +
               " ".join(f"{k}:{v}" for k, v in sorted(X["cause"].items())))
        mo, cur, m0 = [], None, None
        for d, e in zip(D, E):
            k_ = (d.year, d.month)
            if k_ != cur:
                if cur is not None:
                    mo.append(f"{100 * (e_prev / m0 - 1):.2f}")
                    m0 = e_prev
                else:
                    m0 = e
                cur = k_
            e_prev = e
        mo.append(f"{100 * (e_prev / m0 - 1):.2f}")
        st("C3 months", f"from {D[0]:%Y-%m} month-end to month-end net %: " + " ".join(mo))
        st("C3 meta", f"first held {d0}; sessions {len(rn)}; years {yrs:.2f}; mean equity {meq:,.0f}; final {E[-1]:,.0f}; "
           f"ledger vs LEAN max abs gap {max(self.led_diff) if self.led_diff else 0:,.2f}; cash interest: none modelled")
    except Exception:
        self.set_runtime_statistic("C3 report error", traceback.format_exc()[-190:])
