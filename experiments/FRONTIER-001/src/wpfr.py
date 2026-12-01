# WuPhase FRONTIER-001 module (registration 2026-12-01). Used by main_fr.py (CE-003 main plus hooks).
# Trading effects, identical in every arm: (1) margin safeguard: if the initial margin of the rounded target book
# exceeds FR_MARGIN_LIM x equity, every target is scaled by the same factor (and resized even inside the monthly hold);
# (2) optional FX signal mask (FR_FXMASK date: FX forecasts set to 0 before it), a data-integrity sensitivity only.
# Everything else is reporting, written to the backtest log as "FR ..." lines (QC keeps at most 50 runtime statistics).
from AlgorithmImports import *
import math
import traceback
from collections import defaultdict
from datetime import date
import numpy as np
from wpcfg import MARKETS, RA_ARM, FR_TV, FR_MARGIN_LIM, FR_FXMASK

GOF = {tk: g for g, L in MARKETS.items() for tk in L}
PAR = {"MES": "ES", "MNQ": "NQ", "M2K": "RTY", "M6E": "6E", "MJY": "6J", "M6B": "6B", "M6A": "6A", "MGC": "GC",
       "SIL": "SI", "MCL": "CL"}
NMAX = 4800
# record columns
cF, cSD, cA, cP, cCAP, cG, cT, cH, cC, cOK = range(10)


def _init(self):
    if not hasattr(self, "fr"):
        self.fr = dict(D=[], E=[], R={}, CUM={}, gb=0, imok=0, imfb=0, mt=[], s1=[], capmd=0, kmd=0, mask=0)


def _arr(X, tk):
    if tk not in X["R"]:
        X["R"][tk] = np.full((NMAX, 10), np.nan)
        X["CUM"][tk] = np.full(NMAX, np.nan)
    return X["R"][tk]


def mask(self, FP):
    try:
        _init(self)
        if FR_FXMASK is not None and self.time.date() < date(*FR_FXMASK):
            for k in FP:
                if GOF.get(k) == "fx" and FP[k] is not None and FP[k] != 0:
                    FP[k] = 0.0
                    self.fr["mask"] += 1
    except Exception:
        self.errors.append("fr_mask " + traceback.format_exc()[-300:])
    return FP


def _im(self, sym):
    X = self.fr
    try:
        sec = self.securities[sym]
        v = float(sec.buying_power_model.get_initial_margin_requirement(InitialMarginParameters(sec, 1.0)).value)
        if v > 0:
            X["imok"] += 1
            return v
    except Exception:
        pass
    X["imfb"] += 1
    return 0.10 * abs(float(self.securities[sym].price)) * self._m(sym)


def _rk(v, C):
    return math.sqrt(max(float(v @ C @ v), 0.0))


def day(self, keys, tgt, tgt_sym, tpv, FP, a, C, idm):
    try:
        _init(self)
        X = self.fr
        i = len(X["D"])
        if i >= NMAX:
            return
        X["D"].append(self.time.date())
        X["E"].append(float(tpv))
        # 1. margin safeguard on the rounded target book (identical rule in every arm)
        tot, im = 0.0, {}
        for tk, n in tgt.items():
            r = abs(round(n))
            sym = tgt_sym.get(tk)
            if r > 0 and sym is not None and self._priced(sym):
                im[tk] = _im(self, sym)
                tot += r * im[tk]
        g = 1.0
        if tpv > 0 and tot > FR_MARGIN_LIM * tpv:
            g = FR_MARGIN_LIM * tpv / tot
            for tk in im:
                tgt[tk] *= g
                self.rcap.add(tk)
            X["gb"] += 1
        X["mt"].append(tot / tpv if tpv > 0 else 0.0)
        # 2. portfolio scalar P: unclipped target contracts = a x F x P x equity / sd
        P = FR_TV / math.sqrt(252.0) * (idm or 0.0)
        if RA_ARM == "R1" and keys and C is not None:
            d = np.array([a[k] * FP[k] for k in keys])
            q = _rk(d, C)
            mF = min(float(np.mean(np.abs([FP[k] for k in keys]))), 2.0)
            P = FR_TV / math.sqrt(252.0) * mF / q if q > 0 else 0.0
        s1 = 0.0
        ks = set(keys)
        for tk in self.F:
            A = _arr(X, tk)
            X["CUM"][tk][i] = float(self.pnl_mkt[tk])
            held = float(self.hq.get(tk, 0.0)) if hasattr(self, "hq") else 0.0
            A[i, cH] = held
            R = self.risk[tk]
            Px = self.px[tk]
            if not Px or not R.vb or R.vb <= 0 or tk not in self.mult:
                continue
            sd = math.sqrt(R.vb)
            A[i, cSD], A[i, cC], A[i, cT] = sd, float(Px[-1]), float(round(tgt.get(tk, 0.0)))
            A[i, cG] = g if tk in im else 1.0
            if held:
                s1 += abs(held) * sd
            if tk in ks and FP.get(tk):
                F, ak = float(FP[tk]), float(a.get(tk, 0.0))
                capf = 1.0
                nu = ak * F * P * tpv / sd
                cq = self.capq.get(tk, 1e18)
                X["kmd"] += 1
                if abs(nu) > cq > 0:
                    capf = cq / abs(nu)
                    X["capmd"] += 1
                A[i, cF], A[i, cA], A[i, cP], A[i, cCAP], A[i, cOK] = F, ak, P, capf, 1.0
        X["s1"].append(s1 / tpv if tpv > 0 else 0.0)
    except Exception:
        self.errors.append("fr_day " + traceback.format_exc()[-300:])


# ---------------------------------------------------------------- reporting
def _cg(E, n):
    return 100 * ((E[-1] / E[0]) ** (252.0 / max(n, 1)) - 1)


def _mon(D, E):
    out, cur, m0, last = [], None, None, None
    for d, e in zip(D, E):
        k = (d.year, d.month)
        if k != cur:
            if cur is not None:
                out.append((cur, last / m0 - 1))
                m0 = last
            else:
                m0 = e
            cur = k
        last = e
    out.append((cur, last / m0 - 1))
    return out


def _skew(x):
    x = np.asarray(x, float)
    s = x.std()
    return float(((x - x.mean()) ** 3).mean() / s ** 3) if s > 0 else float("nan")


def _roll(mr, k):
    if len(mr) < k:
        return float("nan")
    c = np.concatenate([[0.0], np.cumsum(np.log1p(mr))])
    return 100 * (math.exp(float((c[k:] - c[:-k]).min())) - 1)


def _dds(E, D):
    out, pk, ip, it = [], E[0], 0, 0
    j = 0
    while j < len(E):
        if E[j] >= pk:
            pk, ip = E[j], j
            j += 1
            continue
        it, k = j, j
        while k < len(E) and E[k] < pk:
            if E[k] < E[it]:
                it = k
            k += 1
        out.append((E[it] / pk - 1, D[ip], D[it], it - ip, (k - it) if k < len(E) else None))
        j = k
    return sorted(out)[:5]


def _spells(H, i0, n):
    out, s, sg = [], None, 0
    for j in range(i0, n):
        h = H[j]
        x = 0 if (h != h or h == 0) else (1 if h > 0 else -1)
        if s is not None and x != sg:
            out.append((s, j, sg))
            s = None
        if s is None and x != 0:
            s, sg = j, x
    if s is not None:
        out.append((s, n - 1, sg))
    return out


def report(self):
    L = lambda k, v: self.log(f"FR {k}| {v}")
    try:
        _init(self)
        X = self.fr
        D, E = X["D"], np.array(X["E"])
        n = len(D)
        s1 = np.array(X["s1"])
        i0 = next((j for j in range(n) if s1[j] > 0), None)
        if i0 is None or n - i0 < 300:
            L("error", "too few held days")
            return
        Ei, Di = E[i0:], D[i0:]
        r = Ei[1:] / Ei[:-1] - 1
        N = len(r)
        vol = float(r.std() * math.sqrt(252))
        cg = _cg(Ei, N)
        dd = Ei / np.maximum.accumulate(Ei) - 1
        mdd = float(dd.min())
        M = _mon(Di, Ei)
        mr = np.array([x[1] for x in M])
        rows = [x for x in getattr(self, "ra", {}).get("rows", []) if x.get("H", 0) > 0]
        H = np.array([x["H"] for x in rows]) if rows else np.array([np.nan])
        mg = np.array([x["mg"] for x in rows]) if rows else np.array([np.nan])
        L("perf", f"TV {FR_TV:.4f} arm {RA_ARM}; from {Di[0]} to {Di[-1]} sessions {N}; CAGR {cg:+.2f}% vol {100 * vol:.2f}% "
                  f"Sharpe {r.mean() / r.std() * math.sqrt(252):.3f} maxDD {100 * mdd:.2f}% Calmar {cg / max(1e-9, -100 * mdd):.3f}; "
                  f"realised/target vol {vol / FR_TV:.3f}; final {Ei[-1]:,.0f}; min equity {Ei.min():,.0f}")
        L("monthly", f"months {len(mr)} skew {_skew(mr):+.3f} worst month {100 * mr.min():.2f}% best {100 * mr.max():.2f}%; worst rolling "
                     f"12m {_roll(mr, 12):+.2f}% 36m {_roll(mr, 36):+.2f}% 60m {_roll(mr, 60):+.2f}%; share of months positive {100 * np.mean(mr > 0):.1f}%")
        L("dds", "; ".join(f"{100 * x[0]:.1f}% peak {x[1]} trough {x[2]} ({x[3]} sess) recovery "
                           f"{x[4] if x[4] is not None else 'open'}" for x in _dds(Ei, Di)))
        S = s1[i0:] * math.sqrt(252)
        L("risk", f"exante held mean {100 * np.nanmean(H):.2f}% p95 {100 * np.nanpercentile(H, 95):.2f}% max {100 * np.nanmax(H):.2f}%; "
                  f"corr-one exante mean {100 * S.mean():.2f}% p95 {100 * np.percentile(S, 95):.2f}% max {100 * S.max():.2f}%; joint 3sd day at max "
                  f"book {300 * S.max() / math.sqrt(252):.1f}%; joint 2sd 21-session move at p95 book {200 * np.percentile(S, 95) * math.sqrt(21 / 252.0):.1f}%")
        mt = np.array(X["mt"][i0:])
        L("margin", f"held margin/equity mean {100 * np.nanmean(mg):.1f}% p95 {100 * np.nanpercentile(mg, 95):.1f}% max {100 * np.nanmax(mg):.1f}%; "
                    f"target-book initial margin/equity mean {100 * mt.mean():.1f}% max {100 * mt.max():.1f}%; guard binding days {X['gb']} "
                    f"(limit {100 * FR_MARGIN_LIM:.0f}%); margin model calls ok {X['imok']} fallback {X['imfb']}; LEAN margin calls "
                    f"{self.cnt.get('FR_margin_call', 0)}; invalid orders {self.cnt.get('RA_invalid', 0)}; notional cap binding "
                    f"{100 * X['capmd'] / max(X['kmd'], 1):.1f}% of signalled market-days; FX mask {X['mask']}; errors {len(self.errors)}")
        _moves(self, L, X, i0, n)
        _eps(self, L, X, i0, n)
    except Exception:
        self.log("FR report error| " + traceback.format_exc()[-600:])


def _pnl_driver(X, p, n):
    tot = np.zeros(n)
    for tk in X["CUM"]:
        if tk == p or PAR.get(tk) == p:
            c = X["CUM"][tk][:n].copy()
            c[np.isnan(c)] = 0.0
            tot += np.diff(np.concatenate([[0.0], c]))
    return tot


def _moves(self, L, X, i0, n):
    try:
        res = defaultdict(float)
        cnt = defaultdict(int)
        allep = []
        for p in sorted(X["R"]):
            if p in PAR:
                continue
            A = X["R"][p][:n]
            c, sd = A[:, cC], A[:, cSD]
            m = self.mult.get(p)
            if not m or np.all(np.isnan(c)):
                continue
            rr = np.zeros(n)
            for t in range(1, n):
                if c[t] == c[t] and c[t - 1] == c[t - 1] and sd[t - 1] == sd[t - 1] and sd[t - 1] > 0:
                    rr[t] = (c[t] - c[t - 1]) * m / sd[t - 1]
            cs = np.concatenate([[0.0], np.cumsum(rr)])
            eps, op = [], {}
            for t in range(i0, n - 60):
                z = (cs[t + 61] - cs[t + 1]) / math.sqrt(60)
                if abs(z) < 2:
                    continue
                d = 1 if z > 0 else -1
                e = op.get(d)
                if e is not None and t - e[1] <= 20:
                    e[1] = t
                else:
                    e = [t, t, d]
                    op[d] = e
                    eps.append(e)
            pnl = _pnl_driver(X, p, n)
            H = np.nan_to_num(X["R"][p][:n, cH])
            for tk in X["R"]:
                if PAR.get(tk) == p:
                    H = H + np.nan_to_num(X["R"][tk][:n, cH])
            own = np.full(n, -1)
            for k, (ts, tl, d) in enumerate(eps):
                for t in range(ts + 1, min(n, tl + 61)):
                    if own[t] < 0:
                        own[t] = k
            for k, (ts, tl, d) in enumerate(eps):
                Mv = d * (cs[ts + 61] - cs[ts + 1])
                sp = float(pnl[own == k].sum())
                dv = float(pnl[ts + 1:ts + 61].sum())
                h0, h20 = H[ts], H[min(ts + 20, n - 1)]
                side = "L" if d > 0 else "S"
                cnt[side] += 1
                res[side + "span"] += sp
                res[side + "dev"] += dv
                cnt[side + "al0"] += int(np.sign(h0) == d)
                cnt[side + "al20"] += int(np.sign(h20) == d)
                cnt[side + "opp0"] += int(np.sign(h0) == -d)
                allep.append((Mv, sp, p, str(X["D"][ts]), side))
            mo = (own < 0)
            mo[:i0 + 1] = False
            res["ord"] += float(pnl[mo].sum())
        allep.sort(key=lambda x: -x[0])
        k5 = max(1, int(math.ceil(0.05 * len(allep))))
        top = allep[:k5]
        L("moves", f"MOVES-001 episodes long {cnt['L']} short {cnt['S']}; P&L $k in spans long {res['Lspan'] / 1e3:+,.0f} short "
                   f"{res['Sspan'] / 1e3:+,.0f}; development window long {res['Ldev'] / 1e3:+,.0f} short {res['Sdev'] / 1e3:+,.0f}; "
                   f"ordinary days {res['ord'] / 1e3:+,.0f}; aligned at start long {cnt['Lal0']} short {cnt['Sal0']} (opposite "
                   f"{cnt['Lopp0']}/{cnt['Sopp0']}); aligned at +20 long {cnt['Lal20']} short {cnt['Sal20']}")
        L("moves top5", f"largest 5% of moves ({k5}, by size in sd): span P&L $k {sum(x[1] for x in top) / 1e3:+,.0f}; "
                        + " ".join(f"{x[2]}{x[4]}{x[3]}:{x[1] / 1e3:+.0f}" for x in top[:40]))
    except Exception:
        L("moves error", traceback.format_exc()[-400:])


def _drv(A, j0, j1):
    # main driver of the target change between decisions j0 and j1 (largest log factor change in the change's direction)
    try:
        if not (A[j0, cOK] == 1 and A[j1, cOK] == 1):
            return "signal"
        f = dict(forecast=math.log(abs(A[j1, cF]) / abs(A[j0, cF])), vol=-math.log(A[j1, cSD] / A[j0, cSD]),
                 weight=math.log(A[j1, cA] / A[j0, cA]), scale=math.log(A[j1, cP] / A[j0, cP]),
                 cap=math.log(A[j1, cCAP] / A[j0, cCAP]), guard=math.log(A[j1, cG] / A[j0, cG]))
        if max(abs(v) for v in f.values()) < 0.02:
            return "hold/round"
        return f
    except Exception:
        return "unknown"


def _eps(self, L, X, i0, n):
    try:
        D, E = X["D"], np.array(X["E"])
        allsp = []
        for tk, A in X["R"].items():
            H = A[:n, cH]
            cum = X["CUM"][tk][:n].copy()
            cum[np.isnan(cum)] = 0.0
            for s, e, sg in _spells(H, i0, n):
                base = cum[s - 1] if s > 0 else 0.0
                seg = cum[s:e + 1] - base
                allsp.append((float(seg[-1]), float(seg.max()), tk, s, e, sg))
        if not allsp:
            return
        allsp.sort(key=lambda x: -x[0])
        k5 = max(1, int(math.ceil(0.05 * len(allsp))))
        top = allsp[:k5]
        pos = sum(x[0] for x in allsp if x[0] > 0)
        net = sum(x[0] for x in allsp)
        tp, tk_ = sum(x[0] for x in top), sum(x[1] for x in top)
        gb = [1 - x[0] / x[1] for x in top if x[1] > 0]
        L("episodes", f"episodes {len(allsp)}; top 5% ({k5}) P&L $k {tp / 1e3:+,.0f} = {tp / max(pos, 1):.3f} of positive episode P&L and "
                      f"{tp / net if net else float('nan'):.2f} of net episode P&L ($k {net / 1e3:+,.0f}); kept share (final/peak) {tp / max(tk_, 1):.3f}; "
                      f"median giveback {np.median(gb) if gb else float('nan'):.3f}; top 5% long {sum(1 for x in top if x[5] > 0)} short "
                      f"{sum(1 for x in top if x[5] < 0)}; mean length {np.mean([x[4] - x[3] for x in top]):.0f} sessions")
        # reductions and increases inside every spell, forward move in the trade direction vs holding-day controls
        acc = defaultdict(lambda: [0, 0.0, 0.0, 0.0])
        topset = set((x[2], x[3]) for x in top)
        for (pnl, pk, tk, s, e, sg) in allsp:
            A = X["R"][tk]
            m = self.mult.get(tk)
            if not m:
                continue
            grp = "T" if (tk, s) in topset else "A"
            last = max(s - 1, 0)
            for j in range(s + 1, e + 1):
                h0, h1 = A[j - 1, cH], A[j, cH]
                if not (h0 == h0 and h1 == h1) or np.sign(h1) != sg:
                    continue
                jd = j - 1   # decision whose order produced the change
                c0, sd0 = A[jd, cC], A[jd, cSD]
                if not (c0 == c0 and sd0 == sd0 and sd0 > 0):
                    continue
                fw = []
                for hh in (20, 60):
                    jj = min(jd + hh, n - 1)
                    fw.append(sg * (A[jj, cC] - c0) * m / sd0 if A[jj, cC] == A[jj, cC] else 0.0)
                ce = A[e, cC] if A[e, cC] == A[e, cC] else c0
                if abs(h1) < abs(h0):
                    f = _drv(A, last, jd)
                    dr = f if isinstance(f, str) else min(f, key=f.get)
                    key = f"{grp} red {dr}"
                    last = jd
                    a_ = acc[key]
                    a_[3] += (abs(h0) - abs(h1)) * sg * (ce - c0) * m
                elif abs(h1) > abs(h0):
                    f = _drv(A, last, jd)
                    dr = f if isinstance(f, str) else max(f, key=f.get)
                    key = f"{grp} inc {dr}"
                    last = jd
                    a_ = acc[key]
                    a_[3] += (abs(h1) - abs(h0)) * sg * (ce - c0) * m
                else:
                    key = f"{grp} hold"
                    a_ = acc[key]
                a_[0] += 1
                a_[1] += fw[0]
                a_[2] += fw[1]
        L("changes", "group T = top 5% spells, A = other spells; n, mean forward move in trade direction 20/60 sessions (vol units), "
                     "$k to spell end of the contracts changed: " + "; ".join(
                         f"{k} {v[0]} {v[1] / max(v[0], 1):+.2f}/{v[2] / max(v[0], 1):+.2f} {v[3] / 1e3:+,.0f}" for k, v in sorted(acc.items())))
        # lifecycle of the five largest long and five largest short spells
        sel = [x for x in allsp if x[5] > 0][:5] + [x for x in allsp if x[5] < 0][:5]
        for (pnl, pk, tk, s, e, sg) in sel:
            A = X["R"][tk]
            cum = X["CUM"][tk][:n].copy()
            cum[np.isnan(cum)] = 0.0
            dp = np.diff(cum[s - 1:e + 1]) if s > 0 else np.diff(np.concatenate([[0.0], cum[s:e + 1]]))
            best, cur, bs, be, cs_ = -1e18, 0.0, s, s, s
            for j, v in enumerate(dp):
                if cur <= 0:
                    cur, cs_ = v, s + j
                else:
                    cur += v
                if cur > best:
                    best, bs, be = cur, cs_, s + j
            xs = lambda j: 100 * abs(A[j, cH]) * A[j, cSD] / E[j] * math.sqrt(252) if A[j, cSD] == A[j, cSD] and A[j, cH] == A[j, cH] else float("nan")
            x0, xa, xb, xe = xs(s), xs(bs), xs(be), xs(max(s, e - 1))
            xm = float(np.nanmean([xs(j) for j in range(bs, be + 1)]))
            cl = "rise" if xb >= 1.25 * xa else ("fall" if xb <= 0.8 * xa else "hold")
            red, inc, drs = 0, 0, defaultdict(float)
            last = max(s - 1, 0)
            for j in range(s + 1, e + 1):
                h0, h1 = A[j - 1, cH], A[j, cH]
                if h0 == h0 and h1 == h1 and np.sign(h1) == sg and abs(h1) != abs(h0):
                    f = _drv(A, last, j - 1)
                    if abs(h1) < abs(h0):
                        red += 1
                        drs["-" + (f if isinstance(f, str) else min(f, key=f.get))] += abs(h0) - abs(h1)
                    else:
                        inc += 1
                        drs["+" + (f if isinstance(f, str) else max(f, key=f.get))] += abs(h1) - abs(h0)
                    last = j - 1
            hc = A[s:e + 1, cH]
            L("life", f"{tk} {'L' if sg > 0 else 'S'} {D[s]} to {D[e]} ({e - s} sess) P&L $k {pnl / 1e3:+.0f} peak {pk / 1e3:+.0f}; best stretch "
                      f"{D[bs]} to {D[be]} $k {best / 1e3:+.0f}; risk % at entry {x0:.2f} stretch start {xa:.2f} mean {xm:.2f} end {xb:.2f} "
                      f"exit {xe:.2f} ({cl}); contracts entry {abs(hc[0]):.0f} max {np.nanmax(np.abs(hc)):.0f} at stretch end {abs(A[be, cH]):.0f}; "
                      f"changes inc {inc} red {red}: " + " ".join(f"{k}:{v:.0f}" for k, v in sorted(drs.items())))
    except Exception:
        L("episodes error", traceback.format_exc()[-400:])
