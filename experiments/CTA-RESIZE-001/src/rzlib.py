


# ============================== R1 MEASUREMENT (CTA-RESIZE-001, CTA-WEEKLY-RISK-001) ==============================
# Measurement only unless GUARD / REBAL_DOW / COST_MULT / ROLL_MULT are set (registered settings). See the protocols in
# experiments/CTA-RESIZE-001 and experiments/CTA-WEEKLY-RISK-001.
RZ_H = (1, 3, 5, 10, 21)


def _rz_init(self):
    if getattr(self, "rz_ok", False):
        return
    self.rz_ok = True
    self.rzs, self.rzlast, self.rzpend, self.rzP, self.rzS = {}, {}, {}, defaultdict(list), []
    self.rzg, self.rzlastc, self.rzgp, self.rzexp = {}, {}, defaultdict(float), [0.0, 0.0, 0]
    self.rzk = Counter()
    self.wr = defaultdict(list)


def rz_tgt(self, k, F, v, idm, tpv, a, capr, n):
    try:
        _rz_init(self)
        sd = math.sqrt(v)
        self.rzs[k] = dict(F=max(abs(F), 1e-9), sd=sd, idm=idm, tpv=tpv, a=a, capr=max(capr, 1e-9), n=n)
        self.rzg.pop(k, None)
        x = self.ep_x.get(k)
        if x is not None and x.get("grad"):
            P = self.px[k]
            sp = sd / self.mult[k]
            z5 = x["s"] * (P[-1] - P[-6]) / (sp * math.sqrt(5)) if len(P) > 6 and sp > 0 else 0.0
            rec = dict(tk=k, s=x["s"], p0=P[-1], sp=sp, y=self.time.year, z5=z5, ev=None, f={}, age=0)
            self.rzpend[k] = rec
            self.rzP[k].append(rec)
        else:
            self.rzpend.pop(k, None)
    except Exception:
        self.errors.append("rz_tgt " + traceback.format_exc()[-300:])


def rz_order(self, tk, cur, want):
    try:
        _rz_init(self)
        st = self.rzs.get(tk)
        if tk in self.force:
            kind = "forced exit"
        elif cur == 0:
            kind = "open"
        elif want == 0:
            kind = "close"
        elif np.sign(cur) != np.sign(want):
            kind = "reversal"
        elif self._is_estab(tk):
            kind = "resize established"
        else:
            kind = "resize young"
        self.rzk[kind] += 1
        prev = self.rzlast.get(tk)
        rec = self.rzpend.get(tk)
        if kind == "resize established" and st is not None and prev is not None and rec is not None:
            L = math.log
            comp = dict(forecast=L(st["F"] / prev["F"]), vol=L(prev["sd"] / st["sd"]), idm=L(st["idm"] / prev["idm"]),
                        capital=L(st["tpv"] / prev["tpv"]), alloc=L(st["a"] / prev["a"]), cap=L(st["capr"] / prev["capr"]))
            comp["rounding"] = L(max(abs(want), 1e-9) / max(abs(cur), 1e-9)) - sum(comp.values())
            org = max(comp, key=lambda c_: abs(comp[c_]))
            d = 1 if abs(want) > abs(cur) else -1
            rec["ev"] = dict(d=d, dq=abs(want - cur), org=org, comp=comp, m=self.mult[tk])
        if st is not None:
            self.rzlast[tk] = st
    except Exception:
        self.errors.append("rz_order " + traceback.format_exc()[-300:])


def rz_gap(self, tk, cur, want):
    try:
        _rz_init(self)
        st = self.rzs.get(tk)
        sd = st["sd"] if st else 0.0
        self.rzg[tk] = (cur - want, int(np.sign(cur)))
        self.rzexp[0] += abs(cur) * sd
        self.rzexp[1] += abs(want) * sd
        self.rzexp[2] += 1
    except Exception:
        self.errors.append("rz_gap " + traceback.format_exc()[-300:])


def rz_after(self, tk, c):
    try:
        _rz_init(self)
        g = self.rzg.get(tk)
        last = self.rzlastc.get(tk)
        if g is not None and last is not None:
            d = g[0] * self.mult[tk] * (c - last)
            self.rzgp["more" if g[0] * g[1] > 0 else "less"] += d
            self.rzgp["n_" + ("more" if g[0] * g[1] > 0 else "less")] += 1
        self.rzlastc[tk] = c
        keep = []
        for r in self.rzP[tk]:
            r["age"] += 1
            if r["age"] in RZ_H:
                r["f"][r["age"]] = r["s"] * (c - r["p0"]) / r["sp"] if r["sp"] > 0 else 0.0
            if r["age"] >= RZ_H[-1]:
                self.rzS.append(r)
                continue
            keep.append(r)
        self.rzP[tk] = keep
    except Exception:
        self.errors.append("rz_after " + traceback.format_exc()[-300:])


def rz_guard(self, tgt):
    try:
        _rz_init(self)
        kc = getattr(self, "rzC", None)
        if kc is None:
            return
        keys, C = kc
        tpv = float(self.portfolio.total_portfolio_value)
        wh, wt, gross = [], [], 0.0
        for k in keys:
            st = self.rzs.get(k)
            sd = st["sd"] if st else 0.0
            hs = self.held.get(k)
            q = float(self.portfolio[hs].quantity) if hs is not None else 0.0
            wh.append(q * sd)
            wt.append(float(round(tgt.get(k, 0.0))) * sd)
            if hs is not None and q != 0:
                gross += abs(q) * abs(float(self.securities[hs].price)) * self.mult[k]
        wh, wt = np.array(wh), np.array(wt)
        if len(wh) == 0 or C is None or C.shape[0] != len(wh):
            return
        vh = math.sqrt(max(float(wh @ C @ wh), 0.0))
        vt = math.sqrt(max(float(wt @ C @ wt), 0.0))
        if tpv > 0:
            self.wr["exante"].append(vh / tpv * math.sqrt(252.0))
            self.wr["exante_tgt"].append(vt / tpv * math.sqrt(252.0))
            self.wr["margin"].append(float(self.portfolio.total_margin_used) / tpv)
            self.wr["gross"].append(gross / tpv)
            if vh > 0:
                sh = wh * (C @ wh) / (vh * vh)
                self.wr["top_share"].append(float(np.max(sh)))
        if GUARD and REBAL == "WEEKLY" and not self.rebal_day and vt > 0 and vh > 1.10 * vt:
            self.rebal_day = True
            self.cnt["G_trig"] += 1
    except Exception:
        self.errors.append("rz_guard " + traceback.format_exc()[-300:])


def rz_report(self, st):
    try:
        _rz_init(self)
        def tst(d):
            vals = [v for _, v in sorted(d.items()) if 2010 <= _ <= 2022]
            m_, t_, n_ = tstat(vals)
            return f"mean {m_:+.3f} t {t_:+.2f} yrs {n_}"
        st("RZ orders", " ".join(f"{k}: {v}" for k, v in sorted(self.rzk.items())) +
           f"; weekly skips {self.cnt['W_skip']}; guard triggers {self.cnt['G_trig']}")
        S = [r for r in self.rzS if len(r["f"]) == len(RZ_H)]
        ev = [r for r in S if r["ev"] is not None]
        ctl = [r for r in S if r["ev"] is None]
        cs = {tk: self._cost_side(tk, 2.0)[1] for tk in self.F}
        if not ev:
            st("RZ events", f"none (samples {len(S)})")
        else:
            for dname, dv in (("increase", 1), ("decrease", -1)):
                E = [r for r in ev if r["ev"]["d"] == dv]
                if not E:
                    continue
                parts = []
                for h in RZ_H:
                    me = float(np.mean([r["f"][h] for r in E]))
                    mc = float(np.mean([r["f"][h] for r in ctl])) if ctl else float("nan")
                    parts.append(f"h{h} {me:+.3f} (ctl {mc:+.3f})")
                st(f"RZ {dname}", f"n {len(E)}: directional move in daily sigma " + " ".join(parts))
                for h in (5, 21):
                    idx = {}
                    for c in ctl:
                        idx.setdefault((c["tk"], c["y"]), []).append((c["z5"], c["f"][h]))
                    pre = {}
                    for kk_, L_ in idx.items():
                        L_.sort()
                        z_ = np.array([u for u, _ in L_])
                        cs_ = np.concatenate([[0.0], np.cumsum([w for _, w in L_])])
                        pre[kk_] = (z_, cs_)
                    byy = defaultdict(list)
                    for r in E:
                        p_ = pre.get((r["tk"], r["y"]))
                        if p_ is None:
                            continue
                        lo_ = int(np.searchsorted(p_[0], r["z5"] - 0.25, "left"))
                        hi_ = int(np.searchsorted(p_[0], r["z5"] + 0.25, "right"))
                        if hi_ > lo_:
                            byy[r["y"]].append(r["f"][h] - (p_[1][hi_] - p_[1][lo_]) / (hi_ - lo_))
                    st(f"RZ {dname} vs matched h{h}", tst({y: float(np.mean(v)) for y, v in byy.items()}) +
                       f"; matched events {sum(len(v) for v in byy.values())} of {len(E)}")
            orgs = sorted(set(r["ev"]["org"] for r in ev))
            out = []
            for o in orgs:
                E = [r for r in ev if r["ev"]["org"] == o]
                val = {h: sum(r["ev"]["d"] * r["ev"]["dq"] * r["ev"]["m"] * r["f"][h] * r["sp"] for r in E) for h in (1, 5, 21)}
                cost = sum(r["ev"]["dq"] * cs[r["tk"]] for r in E)
                tim = {h: float(np.mean([r["ev"]["d"] * r["f"][h] for r in E])) for h in (5, 21)}
                out.append(f"{o}: n {len(E)} inc {sum(1 for r in E if r['ev']['d'] > 0)} timing h5 {tim[5]:+.3f} h21 {tim[21]:+.3f}; "
                           f"value vs keeping h1 {val[1] / 1e3:+,.0f}k h5 {val[5] / 1e3:+,.0f}k h21 {val[21] / 1e3:+,.0f}k cost {cost / 1e3:,.0f}k")
            st("RZ by origin", " | ".join(out))
            sh = {c: float(np.mean([abs(r["ev"]["comp"][c]) for r in ev])) for c in ev[0]["ev"]["comp"]}
            tot = sum(sh.values()) or 1.0
            st("RZ component shares", " ".join(f"{c} {v / tot:.2f}" for c, v in sorted(sh.items(), key=lambda kv: -kv[1])))
            for h in (5, 21):
                byy = defaultdict(float)
                for r in ev:
                    byy[r["y"]] += r["ev"]["d"] * r["ev"]["dq"] * r["ev"]["m"] * r["f"][h] * r["sp"] - r["ev"]["dq"] * cs[r["tk"]]
                st(f"RZ total change value h{h} by year (net of change cost, $)", tst(byy) + f"; total {sum(byy.values()) / 1e3:+,.0f}k")
        if self.rzexp[2]:
            st("RZ weekly gap", f"gap P&L weekly holds MORE than daily target {self.rzgp['more'] / 1e3:+,.0f}k ({int(self.rzgp['n_more'])}); "
               f"LESS {self.rzgp['less'] / 1e3:+,.0f}k ({int(self.rzgp['n_less'])}); held/daily-target risk on skip decisions "
               f"{self.rzexp[0] / max(self.rzexp[1], 1e-9):.3f}")
        W = self.wr
        if W["exante"]:
            E = np.array([v for _, v in self.eq])
            r = E[1:] / E[:-1] - 1
            q = lambda a, p: float(np.percentile(a, p))
            r5 = np.array([np.prod(1 + r[i:i + 5]) - 1 for i in range(0, len(r) - 5)])
            r21 = np.array([np.prod(1 + r[i:i + 21]) - 1 for i in range(0, len(r) - 21)])
            cv = lambda a, p: float(np.mean(np.sort(a)[:max(1, int(len(a) * p))]))
            st("WR risk", f"realised vol {100 * r.std() * math.sqrt(252):.2f}%; ex-ante held mean {100 * np.mean(W['exante']):.2f}% p95 "
               f"{100 * q(W['exante'], 95):.2f}% (daily-target ex-ante mean {100 * np.mean(W['exante_tgt']):.2f}%); worst day "
               f"{100 * r.min():.2f}% 5d {100 * r5.min():.2f}% 21d {100 * r21.min():.2f}%; CVaR1 {100 * cv(r, 0.01):.2f}% CVaR5 "
               f"{100 * cv(r, 0.05):.2f}%; margin/equity mean {100 * np.mean(W['margin']):.1f}% max {100 * np.max(W['margin']):.1f}%; "
               f"gross/equity mean {np.mean(W['gross']):.2f} max {np.max(W['gross']):.2f}; top market risk share mean "
               f"{np.mean(W['top_share']) if W['top_share'] else float('nan'):.2f}; contracts traded {sum(self.ctr.values()):,.0f}; "
               f"guard triggers {self.cnt['G_trig']}")
    except Exception:
        st("Z rz error", traceback.format_exc()[-400:])
