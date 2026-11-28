


# ============================== R2 CTA-ENTRY-FORM-001 STAGE 1 (EXPLORATORY measurement, no trading effect) ==============
# Records each market's DATAFIX price series, daily price sigma and forecasts; every opportunity definition is computed at
# the end from those arrays using only data up to each session. Discovery markets and dates only (END = 2022-12-31).
EF_H = (21, 63, 130, 260)


def ef_update(self, tk, c):
    try:
        if not hasattr(self, "efd"):
            self.efd = defaultdict(lambda: dict(c=[], sp=[], F=[], y=[]))
        vb = self.risk[tk].vb
        D = self.efd[tk]
        D["c"].append(c)
        D["sp"].append(math.sqrt(vb) / self.mult[tk] if vb and vb > 0 else float("nan"))
        F = self.sig.get(tk)
        D["F"].append(F if F is not None else float("nan"))
        D["y"].append(self.time.year)
    except Exception:
        self.errors.append("ef_update " + traceback.format_exc()[-300:])


def _ef_events(c, sp):
    n = len(c)
    out = {k: [] for k in ("E1 breakout60", "E2 emerging TSMOM60", "E3 EMA16x64", "E4 recovery in trend")}
    e16 = e64 = None
    a16, a64 = 2.0 / 17.0, 2.0 / 65.0
    prev_d3 = 0
    last2 = 0
    last1 = 0
    tdir, ext, retr = 0, None, False
    for i in range(n):
        e16 = c[i] if e16 is None else e16 + a16 * (c[i] - e16)
        e64 = c[i] if e64 is None else e64 + a64 * (c[i] - e64)
        if i < 261 or not np.isfinite(sp[i]) or sp[i] <= 0:
            continue
        hi60, lo60 = max(c[i - 60:i]), min(c[i - 60:i])
        if c[i] > hi60 and last1 != 1:
            last1 = 1
            out["E1 breakout60"].append((i, 1))
        elif c[i] < lo60 and last1 != -1:
            last1 = -1
            out["E1 breakout60"].append((i, -1))
        f60 = (c[i] - c[i - 60]) / (sp[i] * math.sqrt(60))
        if abs(f60) >= 1 and int(np.sign(f60)) != last2:
            last2 = int(np.sign(f60))
            out["E2 emerging TSMOM60"].append((i, last2))
        d3 = int(np.sign(e16 - e64))
        if d3 != 0 and prev_d3 != 0 and d3 != prev_d3:
            out["E3 EMA16x64"].append((i, d3))
        if d3 != 0:
            prev_d3 = d3
        f130 = (c[i] - c[i - 130]) / (sp[i] * math.sqrt(130))
        f260 = (c[i] - c[i - 260]) / (sp[i] * math.sqrt(260))
        d = int(np.sign(f130)) if np.sign(f130) == np.sign(f260) else 0
        U = sp[i] * math.sqrt(21)
        if d != tdir:
            tdir, ext, retr = d, c[i], False
            continue
        if d == 0:
            continue
        if d * (c[i] - ext) > 0:
            ext = c[i]
        if d * (ext - c[i]) >= U:
            retr = True
        if retr and d * (c[i] - (max(c[i - 5:i]) if d > 0 else min(c[i - 5:i]))) > 0:
            out["E4 recovery in trend"].append((i, d))
            retr, ext = False, c[i]
    return out


def ef_report(self, st):
    try:
        if not hasattr(self, "efd"):
            st("EF none", "no data")
            return
        cs2 = {tk: self._cost_side(tk, 2.0)[0] for tk in self.F}
        def tst(d):
            vals = [v for _, v in sorted(d.items()) if 2010 <= _ <= 2022]
            m_, t_, n_ = tstat(vals)
            return f"{m_:+.3f} (t {t_:+.2f})"
        agg = defaultdict(lambda: defaultdict(list))
        yex = defaultdict(lambda: defaultdict(list))
        cls = defaultdict(lambda: defaultdict(list))
        mkyr = 0
        for tk, D in self.efd.items():
            c = np.array(D["c"], float)
            sp = np.array(D["sp"], float)
            F = np.array(D["F"], float)
            yr = np.array(D["y"])
            n = len(c)
            if n < 400:
                continue
            mkyr += len(set(yr[261:].tolist()))
            U = sp * math.sqrt(21)
            null = {}
            for h in EF_H:
                for y in set(yr.tolist()):
                    j = np.nonzero((yr == y) & (np.arange(n) >= 261) & (np.arange(n) + h < n) & np.isfinite(U) & (U > 0))[0]
                    if len(j):
                        null[(y, h)] = float(np.mean((c[j + h] - c[j]) / U[j]))
            ev = _ef_events(list(c), list(sp))
            e0 = []
            sF = np.sign(np.nan_to_num(F))
            for i in range(262, n):
                if sF[i] != 0 and sF[i - 1] != 0 and sF[i] != sF[i - 1] and np.isfinite(U[i]) and U[i] > 0:
                    e0.append((i, int(sF[i])))
            ev["E0 forecast sign change"] = e0
            e0set = {}
            for i, d in e0:
                e0set.setdefault(d, []).append(i)
            for name, L in ev.items():
                for i, d in L:
                    if not (np.isfinite(U[i]) and U[i] > 0):
                        continue
                    rec = agg[name]
                    rec["n"].append(1)
                    w = c[i + 1:min(i + 22, n)]
                    if len(w):
                        rec["mae21"].append(float(np.min(d * (w - c[i]) / U[i])))
                    w2 = c[i + 1:min(i + 261, n)]
                    if len(w2) == 260:
                        rec["mfe260"].append(float(np.max(d * (w2 - c[i]) / U[i])))
                    cost = 2 * cs2[tk] / U[i]
                    rec["cost"].append(cost)
                    near = any(abs(j - i) <= 10 for j in e0set.get(d, [])) if name != "E0 forecast sign change" else True
                    rec["overlapE0"].append(1.0 if near else 0.0)
                    for h in EF_H:
                        if i + h < n:
                            fw = float(d * (c[i + h] - c[i]) / U[i])
                            rec[f"f{h}"].append(fw)
                            nl = null.get((int(yr[i]), h))
                            if nl is not None:
                                ex = fw - d * nl
                                rec[f"x{h}"].append(ex)
                                yex[(name, h)][int(yr[i])].append(ex)
                                if h == 63:
                                    cls[name][GROUP_OF.get(tk, "?")].append(ex)
                            if h == 63:
                                rec["net63"].append(fw - cost)
        for name in sorted(agg):
            R = agg[name]
            m = lambda k: float(np.mean(R[k])) if R[k] else float("nan")
            st(f"EF {name}", f"n {len(R['n'])} per market-year {len(R['n']) / max(mkyr, 1):.1f}; initial adverse 21s mean {m('mae21'):+.2f} "
               f"p25 {np.percentile(R['mae21'], 25) if R['mae21'] else float('nan'):+.2f}; fwd 21/63/130/260 {m('f21'):+.3f}/{m('f63'):+.3f}/"
               f"{m('f130'):+.3f}/{m('f260'):+.3f}; excess vs null 63 {tst({y: float(np.mean(v)) for y, v in yex[(name, 63)].items()})} "
               f"130 {tst({y: float(np.mean(v)) for y, v in yex[(name, 130)].items()})} 260 {tst({y: float(np.mean(v)) for y, v in yex[(name, 260)].items()})}; "
               f"MFE260 median {np.median(R['mfe260']) if R['mfe260'] else float('nan'):.2f}; cost {m('cost'):.3f}; net63 {m('net63'):+.3f}; "
               f"overlap with forecast entry {m('overlapE0'):.2f}")
            st(f"EF {name} by class x63", " ".join(f"{g} {np.mean(v):+.2f}({len(v)})" for g, v in sorted(cls[name].items())))
    except Exception:
        st("Z ef error", traceback.format_exc()[-400:])
