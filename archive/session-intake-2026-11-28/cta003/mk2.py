import json
src = open('c1.py').read()
pairs = []
def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (a[:70], src.count(a))
    pairs.append([a, b]); src = src.replace(a, b)

rep('VERSION = "WuPhase CTA-BASE-003 C1 (data and buffer corrections, 28 Nov 2026)"',
    'VERSION = "WuPhase CTA-BASE-003 L1 (lifecycle measurement on corrected base, 28 Nov 2026)"')
rep('''# V1-D adds measurement only''', '''# L1 adds lifecycle MEASUREMENT only (no trading effect). Buckets registered before the first run, not tuned:
#   age since entry (sessions): 0-5, 6-20, 21-60, 61-130, 131+ (the signal horizons)
#   open profit, peak profit and correction from peak in monthly vol units (daily sigma x sqrt 21, current sigma):
#   profit <0, 0-1, 1-3, 3+; peak <1, 1-3, 3+; correction <0.5, 0.5-1, 1-2, 2+
#   forward outcomes are the MARKET path in the position's direction from that session (21 and 63 sessions), whether
#   or not the position is still held: mean move, +1 before -1 first hit, and a new favourable extreme within 63.
#   confirmation grid for failed starts (max signed F within 10 sessions of entry): 0.25, 0.5, 1.0, all reported.
# V1-D adds measurement only''')
rep('''        self.tickc, self.qmis = 0.0, []
''', '''        self.tickc, self.qmis = 0.0, []
        self.lcp = defaultdict(list)
        self.lca = defaultdict(lambda: [0, 0.0, 0, 0.0, 0, 0, 0, 0])
''')
rep('''                dd = x["best"] - fav
                if dd > x["maxdd"]:
                    x["maxdd"], x["best_at_dd"], x["rec"] = dd, x["best"], False
''', '''                dd = x["best"] - fav
                if dd > x["maxdd"]:
                    x["maxdd"], x["best_at_dd"], x["rec"] = dd, x["best"], False
                self._lc_state(tk, x, c, F, n, fav)
            self._lc_resolve(tk, c)
''')
rep('''    def _ep_tick(self, tk, cum):''', '''    # ---------- L1 lifecycle measurement (no trading effect) ----------
    @staticmethod
    def _bA(a):
        return 0 if a <= 5 else (1 if a <= 20 else (2 if a <= 60 else (3 if a <= 130 else 4)))

    @staticmethod
    def _bP(p):
        return 0 if p < 0 else (1 if p < 1 else (2 if p < 3 else 3))

    @staticmethod
    def _bD(d):
        return 0 if d < 0.5 else (1 if d < 1 else (2 if d < 2 else 3))

    @staticmethod
    def _bK(k):
        return 0 if k < 1 else (1 if k < 3 else 2)

    def _lc_state(self, tk, x, c, F, n, fav):
        try:
            vb = self.risk[tk].vb
            if not vb or vb <= 0:
                return
            sm = math.sqrt(vb) / self.mult[tk] * math.sqrt(21)
            age = n - x["n0"]
            prof, peak, corr = fav / sm, x["best"] / sm, (x["best"] - fav) / sm
            if corr >= 1.0:
                x["c1"] = True
            if x.get("c1") and fav >= x["best"] and corr == 0.0:
                x["r1"] = True
            if F is not None and age <= 10:
                x["mf10"] = max(x.get("mf10", -9.0), x["s"] * F)
            for a_ in (20, 60, 130):
                if age == a_:
                    x["snap%d" % a_] = (prof, peak, corr, self.pnl_mkt[tk] - x["cum0"], bool(x.get("r1")), bool(x.get("c1")))
            key = (self._bA(age), self._bP(prof), self._bD(corr), self._bK(peak), self.time.year)
            bestpx = x["p0"] + x["s"] * x["best"]
            self.lcp[tk].append([0, x["s"], c, sm, key, bestpx, 0, False])
        except Exception:
            self.errors.append("lc_state " + traceback.format_exc()[-300:])

    def _lc_resolve(self, tk, c):
        try:
            keep = []
            for p in self.lcp[tk]:
                p[0] += 1
                mv = p[1] * (c - p[2]) / p[3]
                A = self.lca[p[4]]
                if p[6] == 0:
                    if mv >= 1.0:
                        p[6] = 1
                    elif mv <= -1.0:
                        p[6] = -1
                if not p[7] and p[1] * (c - p[5]) > 0:
                    p[7] = True
                if p[0] == 21:
                    A[0] += 1
                    A[1] += mv
                if p[0] == 63:
                    A[2] += 1
                    A[3] += mv
                    A[4] += int(p[6] == 1)
                    A[5] += int(p[6] == -1)
                    A[6] += int(p[7])
                    A[7] += 1
                    continue
                keep.append(p)
            self.lcp[tk] = keep
        except Exception:
            self.errors.append("lc_resolve " + traceback.format_exc()[-300:])

    def _lc_report(self, st):
        L = self.lca
        def agg(f):
            o = defaultdict(lambda: np.zeros(8))
            for k, v in L.items():
                g = f(k)
                if g is not None:
                    o[g] += np.array(v, dtype=float)
            return o
        def fmt(v):
            n63 = max(v[2], 1)
            return (f"n {int(v[2])} f21 {v[1] / max(v[0], 1):+.3f} f63 {v[3] / n63:+.3f} up1st {v[4] / n63:.2f} dn1st {v[5] / n63:.2f} "
                    f"newext {v[6] / n63:.2f}")
        tot = agg(lambda k: 0)[0]
        st("L0 all states", fmt(tot))
        AN = ["0-5", "6-20", "21-60", "61-130", "131+"]
        PN = ["<0", "0-1", "1-3", "3+"]
        DN = ["<.5", ".5-1", "1-2", "2+"]
        KN = ["<1", "1-3", "3+"]
        o = agg(lambda k: k[0])
        st("L1 by age", " | ".join(f"{AN[i]}: {fmt(o[i])}" for i in sorted(o)))
        o = agg(lambda k: k[1])
        st("L2 by profit", " | ".join(f"{PN[i]}: {fmt(o[i])}" for i in sorted(o)))
        o = agg(lambda k: (k[0], k[1]))
        st("L3 age x profit f63 (n)", " ".join(f"{AN[a]}/{PN[p]}:{o[(a, p)][3] / max(o[(a, p)][2], 1):+.2f}({int(o[(a, p)][2])})"
                                           for a in range(5) for p in range(4) if (a, p) in o))
        grp = lambda k: "new" if k[0] <= 1 else ("estab" if (k[0] >= 3 and k[3] == 2) else None)
        o = agg(lambda k: (grp(k), k[2]) if grp(k) else None)
        for g in ("new", "estab"):
            st("L4 correction " + g, " | ".join(f"corr {DN[d]}: {fmt(o[(g, d)])}" for d in range(4) if (g, d) in o))
        o = agg(lambda k: (k[3], k[2]))
        st("L4b peak x corr f63 newext", " ".join(f"pk{KN[a]}/c{DN[d]}:{o[(a, d)][3] / max(o[(a, d)][2], 1):+.2f}/{o[(a, d)][6] / max(o[(a, d)][2], 1):.2f}({int(o[(a, d)][2])})"
                                               for a in range(3) for d in range(4) if (a, d) in o))
        def yr(f):
            o = agg(lambda k: (f(k), k[4]) if f(k) is not None else None)
            return o
        def comp(name, fa, fb, idx=3, cnt=2):
            oa, ob = yr(fa), yr(fb)
            ys = sorted(set(y for (_, y) in oa) & set(y for (_, y) in ob))
            d = {}
            for y in ys:
                va, vb_ = oa[(True, y)], ob[(True, y)]
                if va[cnt] >= 20 and vb_[cnt] >= 20:
                    d[y] = va[idx] / va[cnt] - vb_[idx] / vb_[cnt]
            if len(d) >= 4:
                m_, t_, n_ = tstat(list(d.values()))
                h1 = [v for y, v in d.items() if y in HALF1]
                h2 = [v for y, v in d.items() if y in HALF2]
                st(name, f"mean {m_:+.3f} t {t_:+.2f} years {n_} halves {np.mean(h1) if h1 else float('nan'):+.3f}/{np.mean(h2) if h2 else float('nan'):+.3f}")
            else:
                st(name, f"too few years {len(d)}")
        comp("L5a estab minus new f63", lambda k: True if (k[0] >= 3 and k[3] == 2) else None, lambda k: True if k[0] <= 1 else None)
        comp("L5b estab corr1-2 minus corr<.5 f63", lambda k: True if (k[0] >= 3 and k[3] == 2 and k[2] == 2) else None,
             lambda k: True if (k[0] >= 3 and k[3] == 2 and k[2] == 0) else None)
        comp("L5c new corr1-2 minus corr<.5 f63", lambda k: True if (k[0] <= 1 and k[2] == 2) else None,
             lambda k: True if (k[0] <= 1 and k[2] == 0) else None)
        comp("L5d profit3+ minus profit<0 f63", lambda k: True if k[1] == 3 else None, lambda k: True if k[1] == 0 else None)
        R = self.ep_rec
        if not R:
            return
        pnl = np.array([r["pnl"] for r in R])
        srt = np.argsort(-pnl)
        top5 = set(srt[:max(1, len(R) // 20)].tolist())
        top1 = set(srt[:max(1, len(R) // 100)].tolist())
        bd = lambda d: "a<=20" if d <= 20 else ("b21-130" if d <= 130 else "c131+")
        out = []
        for b in ("a<=20", "b21-130", "c131+"):
            ix = [i for i, r in enumerate(R) if bd(r["dur"]) == b]
            if not ix:
                continue
            pp = pnl[ix]
            pre = sum(R[i]["pnl"] + R[i]["fees"] + R[i]["slip"] for i in ix)
            out.append(f"{b}: n {len(ix)} win {np.mean(pp > 0):.2f} P&L {pp.sum() / 1e3:+,.0f}k before costs {pre / 1e3:+,.0f}k "
                       f"excl top1% {sum(pnl[i] for i in ix if i not in top1) / 1e3:+,.0f}k excl top5% {sum(pnl[i] for i in ix if i not in top5) / 1e3:+,.0f}k")
        st("L6 duration economics", " | ".join(out))
        byy = defaultdict(float)
        for r in R:
            if 21 <= r["dur"] <= 130:
                byy[r["year"]] += r["pnl"] / CAPITAL
        st("L6b medium 21-130 yearly (frac of capital)", " ".join(f"{y}:{v:+.3f}" for y, v in sorted(byy.items())) + " | t " +
           f"{tstat(list(byy.values()))[1]:+.2f}" if len(byy) > 2 else "n/a")
        acc = np.zeros(4)
        acc_ex = np.zeros(4)
        for i, r in enumerate(R):
            s20, s60, s130 = r.get("snap20"), r.get("snap60"), r.get("snap130")
            c20 = s20[3] if s20 else r["pnl"]
            c60 = s60[3] if s60 else r["pnl"]
            c130 = s130[3] if s130 else r["pnl"]
            v = np.array([c20, c60 - c20, c130 - c60, r["pnl"] - c130])
            acc += v
            if i not in top5:
                acc_ex += v
        st("L7 P&L accrued by age band", f"all: 0-20 {acc[0] / 1e3:+,.0f}k 21-60 {acc[1] / 1e3:+,.0f}k 61-130 {acc[2] / 1e3:+,.0f}k 131+ {acc[3] / 1e3:+,.0f}k"
           f" | excl top5%: 0-20 {acc_ex[0] / 1e3:+,.0f}k 21-60 {acc_ex[1] / 1e3:+,.0f}k 61-130 {acc_ex[2] / 1e3:+,.0f}k 131+ {acc_ex[3] / 1e3:+,.0f}k")
        for a_ in (20, 60):
            rows = defaultdict(list)
            for i, r in enumerate(R):
                s_ = r.get("snap%d" % a_)
                if s_:
                    rows[self._bP(s_[0])].append((i, r, s_))
            out = []
            for b in sorted(rows):
                L_ = rows[b]
                rem = [r["pnl"] - s_[3] for (_, r, s_) in L_]
                out.append(f"profit {PN[b]}: n {len(L_)} reach130 {np.mean([r['dur'] >= 130 for (_, r, _) in L_]):.2f} "
                           f"top5% {np.mean([i in top5 for (i, _, _) in L_]):.2f} remaining P&L {sum(rem) / 1e3:+,.0f}k "
                           f"mean {np.mean(rem) / 1e3:+,.1f}k win-from-here {np.mean([x_ > 0 for x_ in rem]):.2f}")
            st("L8 transition at age %d" % a_, " | ".join(out))
            rows2 = defaultdict(list)
            for i, r in enumerate(R):
                s_ = r.get("snap%d" % a_)
                if s_ and s_[0] >= 1:
                    rows2[(s_[5], s_[4])].append((i, r, s_))
            out = []
            for kk in sorted(rows2):
                L_ = rows2[kk]
                rem = [r["pnl"] - s_[3] for (_, r, s_) in L_]
                out.append(f"had1vol corr {kk[0]} recovered {kk[1]}: n {len(L_)} reach130 {np.mean([r['dur'] >= 130 for (_, r, _) in L_]):.2f} "
                           f"remaining {sum(rem) / 1e3:+,.0f}k")
            st("L8b recovery at age %d (profit>=1)" % a_, " | ".join(out))
        cls = lambda r: ("osc" if (r["flipped"] and r["dur"] < 21) else
                         ("failed" if (r["mfe"] < math.sqrt(21) and r["pnl"] <= 0) else "other"))
        out = []
        for lv in (0.25, 0.5, 1.0):
            reach = [i for i, r in enumerate(R) if r.get("mf10", -9.0) >= lv]
            no = [i for i in range(len(R)) if i not in set(reach)]
            rs = set(reach)
            fs = [i for i, r in enumerate(R) if cls(r) == "failed"]
            os_ = [i for i, r in enumerate(R) if cls(r) == "osc"]
            out.append(f"F>={lv}: reach n {len(reach)} P&L {pnl[reach].sum() / 1e3:+,.0f}k; not n {len(no)} P&L {pnl[no].sum() / 1e3:+,.0f}k; "
                       f"failed reach {np.mean([i in rs for i in fs]) if fs else float('nan'):.2f} osc reach "
                       f"{np.mean([i in rs for i in os_]) if os_ else float('nan'):.2f} top5% reach {np.mean([i in rs for i in top5]):.2f}")
        st("L9 confirmation within 10", " | ".join(out))
        st("L9b F at entry", f"|F0| median {np.median([abs(r['F0']) for r in R]):.2f} p90 {np.percentile([abs(r['F0']) for r in R], 90):.2f}")

    def _ep_tick(self, tk, cum):''')
rep('''                                    F0=x["F0"]))''', '''                                    F0=x["F0"], snap20=x.get("snap20"), snap60=x.get("snap60"),
                                    snap130=x.get("snap130"), mf10=x.get("mf10", -9.0)))''')
rep('''            try:
                self._diag_report(st)
            except Exception:
                st("Z diag error", traceback.format_exc()[-400:])''', '''            try:
                self._diag_report(st)
            except Exception:
                st("Z diag error", traceback.format_exc()[-400:])
            try:
                def st2(k, v):
                    v = str(v)
                    for i in range(0, max(len(v), 1), 200):
                        st(k + ("" if i == 0 else f" .{i // 200}"), v[i:i + 200])
                self._lc_report(st2)
            except Exception:
                st("Z lc error", traceback.format_exc()[-400:])''')
rep('''                tgt[k] = n
                self.p1[k] = n1''', '''                tgt[k] = n
                self.p1[k] = n1
                if len(self.eq) % 21 == 0:
                    self.p1s[k].append(n1)''')
rep('''            if go:
                o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")''', '''            if go:
                self.cnt["L_trades"] += 1
                if abs(cur) <= 1 and abs(want) <= 1:
                    self.cnt["L_zero_zone"] += 1
                o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")''')
rep('''        self.lcp = defaultdict(list)
''', '''        self.lcp = defaultdict(list)
        self.p1s = defaultdict(list)
''')
rep('''        st("L9b F at entry", ''', '''        st("L9c sizing grain", f"trades {self.cnt['L_trades']} of which within +/-1 contract both sides {self.cnt['L_zero_zone']}; "
           "contracts at |F|=1 median by market " + " ".join(f"{k}:{np.median(v):.1f}" for k, v in self.p1s.items() if v))
        st("L9b F at entry", ''')
src = src.replace('DATAFIX = False ', 'DATAFIX = True ', 1).replace('BUFFIX = False ', 'BUFFIX = True ', 1)
pairs.append(['DATAFIX = False ', 'DATAFIX = True ']); pairs.append(['BUFFIX = False ', 'BUFFIX = True '])
open('l1.py', 'w').write(src)
open('edits_l1.json', 'w').write(json.dumps(pairs))
h = 0
for i, ch in enumerate(src): h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
print(len(src), h, '`' in json.dumps(pairs), '${' in json.dumps(pairs))
