# WuPhase CE-002 capital-level portfolio module (registration 2026-11-30 plus amendment 1). Used by the CE harness
# (main_ce.py = RA harness plus CE hooks). Point-in-time candidate contracts (standard or micro), deterministic monthly
# eligibility loop, driver cap, and diversification/implementation reporting. No forecast, return or P&L enters the
# eligibility rule: desired size is computed at |F| = 1 with an IDM computed on all-positive unit exposures (sign-free),
# at the arm's fixed registered capital (RA_CAPITAL), not current equity, so no P&L enters eligibility either.
import math
import traceback
from collections import defaultdict, deque
from datetime import date
import numpy as np
from wpcfg import CE_MODE, MARKETS, RA_CAPITAL

MICRO = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC",
         "SI": "SIL", "CL": "MCL"}
PAR = {m: p for p, m in MICRO.items()}
MSTART = {"MES": date(2019, 5, 1), "MNQ": date(2019, 5, 1), "M2K": date(2019, 5, 1), "M6E": date(2009, 3, 1),
          "M6A": date(2009, 3, 1), "M6B": date(2009, 3, 1), "MJY": date(2010, 12, 1), "MGC": date(2010, 10, 1),
          "SIL": date(2013, 6, 1), "MCL": date(2021, 7, 1)}
DRIVER = {"ES": "equity", "NQ": "equity", "RTY": "equity", "NKD": "equity", "ZT": "rates", "ZF": "rates", "ZN": "rates",
          "ZB": "rates", "6E": "fx", "6J": "fx", "6B": "fx", "6A": "fx", "GC": "precious", "SI": "precious",
          "HG": "industrial", "CL": "energy", "NG": "energy", "ZW": "grains", "ZC": "grains", "ZS": "grains"}
GOF = {tk: g for g, L in MARKETS.items() for tk in L}
PARENTS = [tk for tk in DRIVER]
MIN_N, MIN_SESS, MIN_VOL, TV, IDM_CAP, MAXD = 2.0, 63, 1000.0, 0.10, 2.5, 2


def par(k):
    return PAR.get(k, k)


def _init(self):
    if not hasattr(self, "ce"):
        self.ce = dict(vol=defaultdict(lambda: deque(maxlen=63)), nb=defaultdict(int), first={}, sd=defaultdict(lambda: deque(maxlen=252)),
                       ratio={}, active=None, mo=None, hist=[], micro_days=defaultdict(int), days=0, rerr=[], rerr_t=[],
                       div=[], log=defaultdict(int), reviews=0)


def vol(self, tk, data):   # every new daily bar of a market: traded-contract volume and session count (point in time)
    try:
        _init(self)
        k = self.sigc.get(tk)
        if k is not None and data.bars.contains_key(k):
            self.ce["vol"][tk].append(float(data.bars[k].volume))
        self.ce["nb"][tk] += 1
        self.ce["first"].setdefault(tk, self.time.date())
    except Exception:
        pass


def _cand(self, x, today):
    C = self.ce
    if C["nb"][x] < MIN_SESS or len(C["vol"][x]) < MIN_SESS or float(np.median(C["vol"][x])) < MIN_VOL:
        return False
    if x in MSTART and np.busday_count(MSTART[x], today) < MIN_SESS:
        return False
    return True


def _medsd(self, x):
    p = par(x)
    s = self.ce["sd"][p]
    if len(s) < MIN_SESS:
        return None
    m = float(np.median(s))
    if x != p:
        r = self.ce["ratio"].get(x)
        return m * r if r else None
    return m


def _weights(S):
    cls = defaultdict(list)
    for k in S:
        cls[GOF[k]].append(k)
    return {k: 1.0 / (len(cls) * len(cls[GOF[k]])) for k in S}


def _sizes(self, S, tpv):
    a = _weights(S)
    C = self._corr(S, 252) if len(S) > 1 else None
    x = np.array([a[k] for k in S])
    pv = math.sqrt(max(float(x @ C @ x), 0.0)) if C is not None else 0.0
    idm = min(IDM_CAP, 1.0 / pv) if pv > 0 else 1.0
    return {k: a[k] * idm * TV * tpv / math.sqrt(252.0) / self.ce["md"][k] for k in S}


def _review(self, today, tpv):
    C = self.ce
    C["reviews"] += 1
    rep = {}
    for p in PARENTS:
        m = MICRO.get(p)
        if m is not None and m in self.F and _cand(self, m, today) and _medsd(self, m):
            rep[p] = m
        elif p in self.F and _cand(self, p, today) and _medsd(self, p):
            rep[p] = p
    C["md"] = {x: _medsd(self, x) for x in rep.values()}
    S = sorted(rep.values())
    if CE_MODE == "REF":
        return S, len(S)
    while True:
        while S:
            n = _sizes(self, S, tpv)
            low = [k for k in S if n[k] < MIN_N]
            if not low:
                break
            rm = sorted(low, key=lambda k: (n[k], -C["md"][k], k))[0]
            S.remove(rm)
        byd = defaultdict(list)
        for k in S:
            byd[DRIVER[par(k)]].append(k)
        drop = []
        for d_, L in byd.items():
            if len(L) > MAXD:
                L = sorted(L, key=lambda k: (C["md"][k], C["first"].get(k, today), k))
                drop += L[MAXD:]
        if not drop:
            break
        S = [k for k in S if k not in drop]
    return S, len(rep)


def pre(self, tgt_sym, tpv):   # start of the target step, every decision
    try:
        _init(self)
        C = self.ce
        today = self.time.date()
        for p in PARENTS:
            if p in self.risk and self.risk[p].vb:
                C["sd"][p].append(math.sqrt(self.risk[p].vb))
            m = MICRO.get(p)
            if m in self.F and tgt_sym.get(m) is not None and tgt_sym.get(p) is not None and self._priced(tgt_sym[m]) \
                    and self._priced(tgt_sym[p]):
                np_ = abs(float(self.securities[tgt_sym[p]].price)) * self._m(tgt_sym[p])
                nm_ = abs(float(self.securities[tgt_sym[m]].price)) * self._m(tgt_sym[m])
                if np_ > 0 and nm_ > 0:
                    C["ratio"][m] = nm_ / np_
        for m, p in PAR.items():   # a micro trades its parent's forecast and parent-scaled risk (same underlying)
            if m in self.F:
                self.sig[m] = self.sig.get(p)
                if hasattr(self, "Fm"):
                    self.Fm[m] = self.Fm.get(p)
                if self.risk[p].vb and C["ratio"].get(m):
                    self.risk[m].vb = self.risk[p].vb * C["ratio"][m] ** 2
        mo = (today.year, today.month)
        if C["mo"] != mo:
            C["mo"] = mo
            S, nrep = _review(self, today, float(RA_CAPITAL))
            C["active"] = set(S)
            if today.month == 1 or len(C["hist"]) < 1:
                C["hist"].append(f"{today:%Y-%m} " + ",".join(sorted(S)))
            C["log"]["represented_sum"] += nrep
            C["log"]["active_sum"] += len(S)
        C["days"] += 1
        for k in C["active"] or ():
            if k in PAR:
                C["micro_days"][k] += 1
        _div(self)
    except Exception:
        self.errors.append("ce_pre " + traceback.format_exc()[-300:])


def filt(self, keys):
    A = getattr(self, "ce", {}).get("active")
    return [k for k in keys if A is not None and k in A]


def _div(self):   # diversification of the book held at the decision (before orders)
    K, q = [], []
    for tk in self.F:
        hs = self.held.get(tk)
        if hs is not None and self.risk[tk].vb:
            v = float(self.portfolio[hs].quantity)
            if v != 0:
                K.append(tk)
                q.append(v * math.sqrt(self.risk[tk].vb))
    if not K:
        self.ce["div"].append(None)
        return
    h = np.array(q)
    Cm = self._corr(K, 252) if len(K) > 1 else np.eye(1)
    if Cm is None:
        Cm = np.eye(len(K))
    vh = math.sqrt(max(float(h @ Cm @ h), 0.0))
    if vh <= 0:
        self.ce["div"].append(None)
        return
    sh = h * (Cm @ h) / (vh * vh)
    ds = defaultdict(float)
    for j, k in enumerate(K):
        ds[DRIVER[par(k)]] += sh[j]
    dv = np.array(list(ds.values()))
    self.ce["div"].append((len(K), len(ds), 1.0 / float(np.sum(sh * sh)), 1.0 / float(np.sum(dv * dv)), float(sh.max()), float(dv.max())))


def post(self, keys, tgt):   # rounding error of the day's targets (registered implementation measure)
    try:
        for k in keys:
            n1, t = self.p1.get(k, 0.0), tgt.get(k, 0.0)
            if n1 > 0:
                self.ce["rerr"].append(abs(round(t) - t) / n1)
            if abs(t) > 0:
                self.ce["rerr_t"].append(abs(round(t) - t) / abs(t))
    except Exception:
        pass


def ce_report(self):
    def st(k, v):
        v = str(v)
        for i in range(0, max(len(v), 1), 190):
            self.set_runtime_statistic(k + ("" if i == 0 else f" .{i // 190}"), v[i:i + 190])
    try:
        _init(self)
        C = self.ce
        R = getattr(self, "ra", {}).get("rows", [])
        d0 = next((r["day"] for r in R if r.get("H", 0) > 0), None)
        nr = max(C["reviews"], 1)
        D = [x for x in C["div"] if x is not None]
        st("CE mode", f"{CE_MODE}; reviews {C['reviews']}; represented mean {C['log']['represented_sum'] / nr:.2f}; active mean "
           f"{C['log']['active_sum'] / nr:.2f}; decisions {C['days']}; first held {d0}")
        if D:
            A = np.array(D)
            st("CE div", f"held markets mean {A[:, 0].mean():.2f}; drivers held mean {A[:, 1].mean():.2f} min {A[:, 1].min():.0f}; "
               f"effective markets {A[:, 2].mean():.2f}; effective drivers mean {A[:, 3].mean():.2f} p5 {np.percentile(A[:, 3], 5):.2f}")
            st("CE share", f"largest market risk share mean {A[:, 4].mean():.3f} p95 {np.percentile(A[:, 4], 95):.3f}; largest driver "
               f"share mean {A[:, 5].mean():.3f} p95 {np.percentile(A[:, 5], 95):.3f}; days driver share above 50% {100 * np.mean(A[:, 5] > 0.5):.1f}%")
        re = np.array(C["rerr"]) if C["rerr"] else np.array([np.nan])
        rt = np.array(C["rerr_t"]) if C["rerr_t"] else np.array([np.nan])
        st("CE rounding", f"|round(n)-n| / n(|F|=1): median {np.nanmedian(re):.3f} mean {np.nanmean(re):.3f}; relative to target: median "
           f"{np.nanmedian(rt):.3f}; market-days {len(C['rerr'])}")
        st("CE micro", " ".join(f"{k}:{v}" for k, v in sorted(C["micro_days"].items())) or "none")
        h = " | ".join(C["hist"])
        st("CE sets", h[:1900])
    except Exception:
        self.set_runtime_statistic("CE report error", traceback.format_exc()[-190:])
