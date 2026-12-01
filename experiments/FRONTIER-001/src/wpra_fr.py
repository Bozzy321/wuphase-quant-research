# WuPhase RA-001 risk architecture module (registration 2026-11-30 plus amendment 1). Sizing arms R0 to R3 and the
# registered measurements. Imported by the RA research harness (main_ra.py). R0 changes nothing (reporting only);
# R1, R2 and R3 change targets as registered. QC data only; no Object Store; no optimiser; fixed parameters.
import math
import traceback
from collections import defaultdict
import numpy as np
from wpcfg import RA_ARM, MARKETS
try:
    from wpcfg import RA_CAPITAL
except Exception:
    RA_CAPITAL = 10_000_000

from wpcfg import FR_TV as TV, FR_IDMCAP
CAPR, ERC_IT, ERC_TOL, BUF = 0.15, 100, 1e-6, 0.10
GOF = {tk: g for g, L in MARKETS.items() for tk in L}


def _init(self):
    if not hasattr(self, "ra"):
        self.ra = dict(rows=[], prev=None, erc=defaultdict(int), it=[], bind=0, days=0, conc=[])
        self.hq = {}
        self.rcap = set()


def _rk(v, C):
    return math.sqrt(max(float(v @ C @ v), 0.0))


def _erc(M):
    # Equal risk contribution across class blocks, block covariance M = B C B'. Cyclical coordinate descent on
    # min 0.5 s'Ms - sum(log s), s > 0 (Griveau-Billion, Richard and Roncalli 2013): at the optimum s_c (Ms)_c = 1 for
    # every class, i.e. equal risk contributions. A positive solution exists and is unique whenever M is positive
    # definite, so negative contributions at the starting allocation (a hedging class) do NOT make ERC infeasible.
    # Status: ok (converged), infeasible (M not positive definite), fail (no convergence in ERC_IT sweeps).
    s = 1.0 / np.sqrt(np.maximum(np.diag(M), 1e-300))          # starting allocation: inverse volatility per class
    neg = bool(np.any(s * (M @ s) <= 0))
    try:
        ev = np.linalg.eigvalsh(M)
    except Exception:
        return None, "fail", 0, neg
    if not np.all(np.isfinite(ev)) or ev.min() <= 1e-12 * max(abs(ev.max()), 1e-300):
        return None, "infeasible", 0, neg
    for it in range(1, ERC_IT + 1):
        for c in range(M.shape[0]):
            a_ = M[c, c]
            b_ = float(M[c] @ s - a_ * s[c])
            s[c] = (-b_ + math.sqrt(b_ * b_ + 4.0 * a_)) / (2.0 * a_)
        rc = s * (M @ s)
        if rc.min() > 0 and (rc.max() - rc.min()) / rc.mean() < ERC_TOL:
            return s, "ok", it, neg
    return None, "fail", ERC_IT, neg


def _held_close(self):
    # completes yesterday's row with the book actually held after that decision (post-order quantities)
    R = self.ra
    P = R["prev"]
    R["prev"] = None
    if P is None:
        return
    K, C, sd, tpv, row = P
    h = np.array([self.hq.get(k, 0.0) for k in K]) * sd
    vh = _rk(h, C)
    row["H"] = vh * math.sqrt(252.0) / tpv
    if vh > 0:
        sh = h * (C @ h) / (vh * vh)
        row["mk"] = float(sh.max())
        cs = defaultdict(float)
        for j, k in enumerate(K):
            cs[GOF[k]] += sh[j]
        row["cl"] = max(cs.values())
        row["effm"] = 1.0 / float(np.sum(sh * sh))
    R["rows"].append(row)


def ra_size(self, keys, tgt, tgt_sym, tpv, FP, a, C):
    try:
        _init(self)
        R = self.ra
        _held_close(self)
        self.rcap = set()
        self.hq = {}
        for tk in self.F:
            hs = self.held.get(tk)
            self.hq[tk] = float(self.portfolio[hs].quantity) if hs is not None else 0.0
        K = [k for k in keys if self.risk[k].vb and self.risk[k].vb > 0]
        if not K or tpv <= 0:
            return
        n_ = len(K)
        if C is not None:
            ix = [keys.index(k) for k in K]
            Cm = C[np.ix_(ix, ix)]
        else:
            Cm = np.eye(n_)
            R["erc"]["corr_unavailable_identity"] += 1
        sd = np.array([math.sqrt(self.risk[k].vb) for k in K])
        av = np.array([a[k] for k in K])
        F = np.array([FP[k] for k in K])
        d = av * F
        cap = np.array([self.capq.get(k, 1e18) for k in K])
        mF = min(float(np.mean(np.abs(F))), 2.0)
        want_d = TV * tpv / math.sqrt(252.0) * mF
        # unclipped architecture target (contracts) for the attribution
        if RA_ARM in ("R1", "R2"):
            sc = np.ones(n_)
            if RA_ARM == "R2":
                cls = sorted(set(GOF[k] for k in K))
                B = np.zeros((len(cls), n_))
                for j, k in enumerate(K):
                    B[cls.index(GOF[k]), j] = d[j]
                nz = [i for i in range(len(cls)) if np.any(B[i] != 0)]
                R["erc"]["zero_class_excluded"] += len(cls) - len(nz)
                scc = np.ones(len(cls))
                if nz:
                    M = B[nz] @ Cm @ B[nz].T
                    s, status, it, neg = _erc(M)
                    R["erc"][status] += 1
                    R["erc"]["neg_start"] += int(neg)
                    if status == "ok":
                        R["it"].append(it)
                    if s is None:
                        s = 1.0 / np.sqrt(np.maximum(np.diag(M), 1e-300))
                        R["erc"]["fallback_invvol_" + status] += 1
                    s = s / s.mean()
                    for i, c in enumerate(nz):
                        scc[c] = s[i]
                sc = np.array([scc[cls.index(GOF[k])] for k in K])
            x = sc * d
            q = _rk(x, Cm)
            Kf = want_d / q if q > 0 else 0.0
            n_unc = Kf * x / sd
            n = np.clip(n_unc, -cap, cap)
            n1 = np.minimum(Kf * sc * av / sd, cap)
            for j, k in enumerate(K):
                tgt[k] = float(n[j])
                self.p1[k] = float(n1[j])
        else:
            xh = av * np.sign(F)
            pv = _rk(xh, Cm) if C is not None else 0.0
            idm = min(FR_IDMCAP, 1.0 / pv) if pv > 0 else 1.0
            n_unc = av * F * (TV / math.sqrt(252.0) * tpv * idm) / sd
        if RA_ARM == "R3":
            cur = np.array([self.hq.get(k, 0.0) for k in K])
            p = np.array([float(round(tgt[k])) if abs(tgt[k] - cur[j]) > max(BUF * self.p1.get(k, 0.0), 0.5) else cur[j]
                          for j, k in enumerate(K)])
            hr = _rk(p * sd, Cm) * math.sqrt(252.0) / tpv
            if hr > CAPR:
                f = CAPR / hr
                for j, k in enumerate(K):
                    tgt[k] = float(p[j] * f)
                self.rcap = set(K)
                R["bind"] += 1
        R["days"] += 1
        T = np.array([tgt[k] for k in K])
        dn = float(np.sqrt(np.sum(d * d)))
        dc = _rk(d, Cm)
        ann = math.sqrt(252.0) / tpv
        row = dict(day=str(self.time.date()), I=TV * mF, Tu=_rk(n_unc * sd, Cm) * ann, T=_rk(T * sd, Cm) * ann,
                   Rr=_rk(np.round(T) * sd, Cm) * ann, dn=dn, dc=dc, mg=float(self.portfolio.total_margin_used) / tpv,
                   n=n_, bind=int(bool(self.rcap)))
        if dn > 0:
            R["conc"].append(dc / dn)
        R["prev"] = (K, Cm, sd, tpv, row)
    except Exception:
        self.errors.append("ra_size " + traceback.format_exc()[-300:])


def _pct(x, p):
    return float(np.percentile(x, p)) if len(x) else float("nan")


def ra_report(self):
    def st(k, v):
        v = str(v)
        for i in range(0, max(len(v), 1), 190):
            self.set_runtime_statistic(k + ("" if i == 0 else f" .{i // 190}"), v[i:i + 190])
    try:
        _init(self)
        _held_close(self)
        R = self.ra
        rows = [r for r in R["rows"] if "H" in r]
        t0 = next((i for i, r in enumerate(rows) if r["H"] > 0), None)
        rows = rows[t0:] if t0 is not None else []
        d0 = rows[0]["day"] if rows else None
        E = [(str(d), v) for d, v in self.eq]
        E = [v for d, v in E if d0 is not None and d >= d0]
        E = np.array(E, dtype=float)
        r = E[1:] / E[:-1] - 1 if len(E) > 2 else np.array([0.0])
        yrs = max(len(r) / 252.0, 1e-9)
        vol = float(r.std() * math.sqrt(252))
        sh = float(r.mean() / r.std() * math.sqrt(252)) if r.std() > 0 else float("nan")
        dd = float((E / np.maximum.accumulate(E) - 1).min()) if len(E) else float("nan")
        rv = np.array([r[i - 63:i].std() * math.sqrt(252) for i in range(63, len(r) + 1)])
        out = float(np.mean((rv < 0.07) | (rv > 0.13))) if len(rv) else float("nan")
        lo, hi = (float(np.mean(rv < 0.07)), float(np.mean(rv > 0.13))) if len(rv) else (0, 0)
        w21 = float(min(np.prod(1 + r[i - 21:i]) - 1 for i in range(21, len(r) + 1))) if len(r) > 21 else float("nan")
        rs = np.sort(r)
        cvar = float(rs[:max(1, int(len(rs) * 0.01))].mean())
        st("RA arm", f"{RA_ARM}; capital {RA_CAPITAL:,.0f}; from {d0} to {self.eq[-1][0]}; sessions {len(r)}; sizing days {R['days']}; "
           f"errors {len(self.errors)}; invalid orders {self.cnt.get('RA_invalid', 0)}")
        st("RA perf", f"CAGR {100 * ((E[-1] / E[0]) ** (1 / yrs) - 1):+.2f}% vol {100 * vol:.2f}% Sharpe {sh:.3f} maxDD {100 * dd:.1f}% "
           f"final {E[-1]:,.0f}")
        st("RA tails", f"worst day {100 * rs[0]:.2f}%; worst 21 sessions {100 * w21:.2f}%; CVaR1 {100 * cvar:.2f}%")
        st("RA band", f"63-session realised vol outside 7-13%: {100 * out:.1f}% (below {100 * lo:.1f}% above {100 * hi:.1f}%); "
           f"rolling vol median {100 * _pct(rv, 50):.2f}% p5 {100 * _pct(rv, 5):.2f}% p95 {100 * _pct(rv, 95):.2f}%")
        H = np.array([x["H"] for x in rows])
        I_ = np.array([x["I"] for x in rows])
        ok = (H > 0) & (I_ > 0)
        rat = H[ok] / I_[ok]
        st("RA exante", f"held mean {100 * H.mean():.2f}% p95 {100 * _pct(H, 95):.2f}% max {100 * H.max():.2f}%; intended mean "
           f"{100 * I_.mean():.2f}%; corr(intended, held) {np.corrcoef(I_, H)[0, 1]:+.3f}; held/intended mean {rat.mean():.3f} "
           f"p5 {_pct(rat, 5):.3f} p95 {_pct(rat, 95):.3f}")
        Tu = np.array([x["Tu"] for x in rows])
        T = np.array([x["T"] for x in rows])
        Rr = np.array([x["Rr"] for x in rows])
        st("RA target", f"unclipped target mean {100 * Tu.mean():.2f}%; target after caps mean {100 * T.mean():.2f}% p95 "
           f"{100 * _pct(T, 95):.2f}%; rounded target mean {100 * Rr.mean():.2f}%")
        # attribution of daily changes in log held ex-ante risk (exact telescoping identity, same C and sd per day)
        L = []
        for x in rows:
            if min(x["H"], x["Rr"], x["T"], x["Tu"], x["dn"], x["dc"]) > 0:
                L.append([math.log(x["dn"]), math.log(x["dc"] / x["dn"]), math.log(x["Tu"] / x["dc"]),
                          math.log(x["T"] / x["Tu"]), math.log(x["Rr"] / x["T"]), math.log(x["H"] / x["Rr"]),
                          math.log(x["H"])])
            else:
                L.append(None)
        D = [np.array(b) - np.array(a_) for a_, b in zip(L[:-1], L[1:]) if a_ is not None and b is not None]
        if len(D) > 10:
            D = np.array(D)
            vH = float(np.var(D[:, 6]))
            nm = ["forecast", "correlation", "scale", "vol/caps", "rounding", "drift/buffer"]
            st("RA attrib", "share of var(dlog held risk): " + " ".join(
                f"{nm[i]} {float(np.cov(D[:, i], D[:, 6])[0, 1]) / vH:+.3f}" for i in range(6)) +
               f"; sd dlogH {math.sqrt(vH):.4f}; days {len(D)}")
            st("RA attrib sd", "sd of daily log change: " + " ".join(f"{nm[i]} {float(D[:, i].std()):.4f}" for i in range(6)))
        mk = np.array([x.get("mk", np.nan) for x in rows])
        cl = np.array([x.get("cl", np.nan) for x in rows])
        em = np.array([x.get("effm", np.nan) for x in rows])
        mg = np.array([x["mg"] for x in rows])
        st("RA conc", f"largest market risk share mean {np.nanmean(mk):.3f} p95 {np.nanpercentile(mk, 95):.3f} max {np.nanmax(mk):.3f}; "
           f"largest class share mean {np.nanmean(cl):.3f} p95 {np.nanpercentile(cl, 95):.3f}; effective markets mean {np.nanmean(em):.2f}")
        cf = np.array(R["conc"]) if R["conc"] else np.array([np.nan])
        st("RA corrfactor", f"sqrt(d'Cd)/|d| mean {np.nanmean(cf):.3f} p5 {np.nanpercentile(cf, 5):.3f} p95 {np.nanpercentile(cf, 95):.3f}")
        st("RA margin", f"margin/equity mean {100 * mg.mean():.1f}% p95 {100 * _pct(mg, 95):.1f}% max {100 * mg.max():.1f}%")
        ctr = float(sum(self.ctr.values()))
        tick = float(getattr(self, "tickc", 0.0))
        mv = float(sum(self.slip_mkt.values())) if hasattr(self, "slip_mkt") else float("nan")
        meq = float(E.mean()) if len(E) else float("nan")
        st("RA costs", f"contracts {ctr:,.0f} ({ctr / yrs:,.0f}/yr); fees {self.fees:,.0f}; modelled slippage (1 tick) {tick:,.0f}; "
           f"costs per yr {100 * (self.fees + tick) / yrs / meq:.2f}% of mean equity; mean equity {meq:,.0f}; "
           f"decision-to-fill price move (not a cost) {mv:,.0f}")
        it = R["it"]
        st("RA erc", " ".join(f"{k} {v}" for k, v in sorted(R["erc"].items())) +
           (f"; iterations mean {np.mean(it):.1f} max {max(it)}" if it else "") + f"; R3 binding days {R['bind']} of {R['days']}")
        st("RA cnt", str({k: v for k, v in self.cnt.items() if k in ("rolls", "forced_flat_unpriced", "roll_wait_unpriced",
                                                                         "L_trades", "L_zero_zone", "RA_invalid", "signal_no_priced_contract")}))
        yr = defaultdict(lambda: 1.0)
        dl = [str(d) for d, _ in self.eq]
        dl = [d for d in dl if d0 is not None and d >= d0]
        for dd_, rr in zip(dl[1:], r):
            yr[dd_[:4]] *= 1 + rr
        st("RA years", " ".join(f"{y}:{100 * (v - 1):+.1f}" for y, v in sorted(yr.items())))
    except Exception:
        self.set_runtime_statistic("RA report error", traceback.format_exc()[-190:])
