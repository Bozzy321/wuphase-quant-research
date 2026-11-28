import json
src = open('l1.py').read()
pairs = []
def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (a[:80], src.count(a))
    pairs.append([a, b]); src = src.replace(a, b)

rep('VERSION = "WuPhase CTA-BASE-003 L1 (lifecycle measurement on corrected base, 28 Nov 2026)"',
'''VERSION = "WuPhase CTA-LIFE L2 (lifecycle protocol, frozen 28 Nov 2026)"
POLICY = "BASE"                 # BASE (corrected multi-horizon) | A1a | A1b | A2D | A2S | A2DS | A3 (= A1b + A2DS)
LVL = 1.0                       # probation and graduation level in fixed-at-entry monthly vol units (sensitivity 0.5, 2.0)
FLOOR = 0.5                     # established hold floor in forecast units (A2D, A2DS)
OUT = 0                         # output part: 1 entry study, 2 lifecycle attribution, 3 mature winners + cohort, 4 policy summary
BASE_COHORT = []                # fixed baseline top-5% cohort: (market, entry yyyymmdd, exit yyyymmdd, base window P&L), filled from the BASE run
SPEEDS_SLOW = (130, 260)''')
rep('''# L1 adds lifecycle MEASUREMENT only''', '''# ============================== L2 PROTOCOL (frozen before any L2 output was seen) ==============================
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
# L1 adds lifecycle MEASUREMENT only''')
rep('''SCALE_MAIN = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS for b in SPEEDS)) / len(SPEEDS))''',
'''SCALE_MAIN = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS for b in SPEEDS)) / len(SPEEDS))
SCALE_SLOW = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS_SLOW for b in SPEEDS_SLOW)) / len(SPEEDS_SLOW))''')
# state
rep('''        self.lcp = defaultdict(list)
''', '''        self.lcp = defaultdict(list)
        self.sigs, self.f60, self.block, self.force = {}, {}, {}, set()
        self.vobs, self.vtr, self.vid = {}, [], 0
        self.pfe, self.ctr = {}, Counter()
        self.m5p = defaultdict(list)
        self.m5a = defaultdict(lambda: [0, 0.0, 0, 0.0])
        self.m4post = defaultdict(list)
        self.pnl_hist = defaultdict(list)
''')
rep('''            self.pos[sym] += q
            self.fees += fee
''', '''            self.pos[sym] += q
            self.fees += fee
            self.ctr[tk] += abs(q)
''')
# slow forecast and f60
rep('''            fs = [(P[-1] - P[-1 - h]) / (sp * math.sqrt(h)) for h in SPEEDS]
''', '''            fs = [(P[-1] - P[-1 - h]) / (sp * math.sqrt(h)) for h in SPEEDS]
            self.sigs[tk] = max(-CLIP, min(CLIP, SCALE_SLOW * float(np.mean([fs[SPEEDS.index(h)] for h in SPEEDS_SLOW]))))
            self.f60[tk] = fs[SPEEDS.index(60)]
''')
# policy direction in targets
rep('''        if keys:
            groups = sorted(set(GROUP_OF[k] for k in keys))
            a = {k: 1.0 / (len(groups) * sum(1 for j in keys if GROUP_OF[j] == GROUP_OF[k])) for k in keys}
            C = self._corr(keys, COV_N)
            xh = np.array([a[k] * np.sign(self.sig[k]) for k in keys])''', '''        self.force = set()
        FP = {k: self._policy(k, self.sig[k]) for k in keys}
        if keys:
            groups = sorted(set(GROUP_OF[k] for k in keys))
            a = {k: 1.0 / (len(groups) * sum(1 for j in keys if GROUP_OF[j] == GROUP_OF[k])) for k in keys}
            C = self._corr(keys, COV_N)
            xh = np.array([a[k] * np.sign(FP[k]) for k in keys])''')
rep('''                R, F = self.risk[k], self.sig[k]
                if VARIANT == "S":''', '''                R, F = self.risk[k], FP[k]
                if VARIANT == "S":''')
rep('''                n = a[k] * F * kk / math.sqrt(v)
                n1 = a[k] * kk / math.sqrt(v)
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                if pxn > 0:
                    cap = MAX_NOTIONAL * tpv / pxn
                    n = max(-cap, min(cap, n))
                    n1 = min(cap, n1)''', '''                n = a[k] * F * kk / math.sqrt(v)
                n1 = a[k] * kk / math.sqrt(v)
                n_raw = n
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                if pxn > 0:
                    cap = MAX_NOTIONAL * tpv / pxn
                    n = max(-cap, min(cap, n))
                    n1 = min(cap, n1)
                self.pfe[k] = a[k] * kk * (min(1.0, cap / abs(n_raw)) if (pxn > 0 and n_raw != 0) else 1.0)''')
rep('''            if BUFFIX:
                go = abs(tgt[tk] - cur) > max(BUFFER * (self.p1.get(tk, 0.0) if tk in keys else 0.0), 0.5)''', '''            if tk in self.force:
                go = cur != 0
                want = 0.0
            elif BUFFIX:
                go = abs(tgt[tk] - cur) > max(BUFFER * (self.p1.get(tk, 0.0) if tk in keys else 0.0), 0.5)''')
# daily pnl history at decide
rep('''        self.eq.append((today, tpv))
''', '''        self.eq.append((today, tpv))
        for tk_ in self.F:
            self.pnl_hist[tk_].append((today, self.pnl_mkt[tk_]))
''')
# trade tracking in diag update
rep('''                self._lc_state(tk, x, c, F, n, fav)
            self._lc_resolve(tk, c)
''', '''                self._lc_state(tk, x, c, F, n, fav)
                self._l2_trade(tk, x, c, n, fav)
            self._lc_resolve(tk, c)
            self._l2_after(tk, c, F)
''')
rep('''                                    snap130=x.get("snap130"), mf10=x.get("mf10", -9.0)))''',
'''                                    snap130=x.get("snap130"), mf10=x.get("mf10", -9.0),
                                    k5=x.get("k5"), k20=x.get("k20"), k60=x.get("k60"), k130=x.get("k130"),
                                    costs=(self.fees_mkt[tk] - x["fee0"]) + (self.slip_mkt[tk] - x["slip0"]),
                                    m60=x.get("m60"), f60x=x.get("f60x"), grad=x.get("grad"),
                                    dstart=x.get("dstart"), dend=self.time.date()))
            if x.get("m60") is not None:
                self.m4post[tk].append([0, x["m60"]["q"], c, len(self.ep_rec) - 1])''')
rep('''            self.ep_x[tk] = dict(s=s, p0=c, pl=c, v=v, q0=abs(q) * s,''', '''            self.ep_x[tk] = dict(dstart=self.time.date(), s=s, p0=c, pl=c, v=v, q0=abs(q) * s,''')
# new methods
rep('''    def _lc_report(self, st):''', '''    # ---------- L2: policy (trading) ----------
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

    def _lc_report(self, st):''')
# hook report + vol-matched CAGR + output filter
rep('''                self._lc_report(st2)
            except Exception:
                st("Z lc error", traceback.format_exc()[-400:])''', '''                self._l2_report(st2)
            except Exception:
                st("Z l2 error", traceback.format_exc()[-400:])''')
rep('''        st = lambda k_, v_: ''', '''        st = lambda k_, v_: ''', 0) if False else None
rep('''    def on_end_of_algorithm(self):
        st = self.set_runtime_statistic''', '''    def on_end_of_algorithm(self):
        PFX = {1: ("M1",), 2: ("M2", "M3", "M5"), 3: ("M4", "M9"), 4: ("P ", "A years", "A class")}.get(OUT, ("",))
        st = lambda k_, v_: (self.set_runtime_statistic(k_, v_) if str(k_).startswith(PFX + ("A perf", "A run", "Z")) else None)''')
rep('''            st("A years", " ".join(f"{y}:{100 * v:+.1f}" for y, v in sorted(self.yearly.items())))''',
'''            st("A years", " ".join(f"{y}:{100 * v:+.1f}" for y, v in sorted(self.yearly.items())))
            vol_ = ret.std() * math.sqrt(252)
            if vol_ > 0:
                kv = 0.1221 / vol_
                Ev = np.cumprod(1 + kv * ret)
                st("A run vol-matched", f"POLICY {POLICY} LVL {LVL}; CAGR at base vol 12.21% {100 * (Ev[-1] ** (1 / yrs) - 1):+.2f}%; "
                   f"maxDD {100 * float((Ev / np.maximum.accumulate(Ev) - 1).min()):.1f}%")''')
src = src.replace('POLICY = "BASE"', 'POLICY = "BASE"', 1)
open('l2.py', 'w').write(src)
open('edits_l2.json', 'w').write(json.dumps(pairs))
h = 0
for i, ch in enumerate(src): h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
print(len(src), h, '`' in json.dumps(pairs), '${' in json.dumps(pairs), len(json.dumps(pairs)))
