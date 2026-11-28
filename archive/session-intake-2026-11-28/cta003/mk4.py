import json
main = open('main_l2.py').read(); lib = open('wplib.py').read(); cfg = open('wpcfg.py').read()
mp = []
def rep(a, b, n=1):
    global main
    assert main.count(a) == n, (a[:80], main.count(a))
    mp.append([a, b]); main = main.replace(a, b)
rep('VERSION = "WuPhase CTA-LIFE L2 (lifecycle protocol, frozen 28 Nov 2026)"', 'VERSION = "WuPhase CTA-LIFE L3 (entry x management, rebalancing, 28 Nov 2026)"')
rep('from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT\nimport wplib as _lib', 'from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL\nimport wplib as _lib')
rep('''            if POLICY == "BASE" or F is None:
                return F
            blk = self.block.get(k)''', '''            if F is None or (POLICY == "BASE" and ENTRY == "F0"):
                return F
            blk = self.block.get(k)''')
rep('''                mag = max(abs(F) if sF == s else 0.0, FLOOR)
                if POLICY in ("A2DS", "A3"):''', '''                mag = max(abs(F) if sF == s else 0.0, FLOOR)
                self.stc[k] = (1 if (sF == s and abs(F) >= FLOOR) else (2 if sF == s else 3), mag, abs(F) if sF == s else 0.0)
                if POLICY in ("A2DS", "A3"):''')
rep('''            if opening and blk is not None and sF == blk["s"]:
                self.force.add(k)
                return 0.0
            return F''', '''            if opening and blk is not None and sF == blk["s"]:
                self.force.add(k)
                return 0.0
            if opening and ENTRY == "Q05" and not self.qual.get(k):
                self.cnt["Q_wait"] += 1
                return 0.0
            return F''')
rep('''        self.sig[tk] = F
''', '''        self.sig[tk] = F
        if F is not None and F != 0:
            sg_ = 1 if F > 0 else -1
            if self.qsg.get(tk) != sg_:
                self.qsg[tk], self.qual[tk] = sg_, False
                self.cnt["Q_obs"] += 1
            if not self.qual.get(tk) and sg_ * F >= QTH:
                self.qual[tk] = True
                self.cnt["Q_qualified"] += 1
''')
rep('''        today = self.time.date()
''', '''        today = self.time.date()
        wk_ = today.isocalendar()[:2]
        self.rebal_day = wk_ != getattr(self, "lastwk", None)
        self.lastwk = wk_
''')
rep('''            if hs is not None and hs != sym:
                continue                                  # waiting for a priced roll
''', '''            if hs is not None and hs != sym:
                continue                                  # waiting for a priced roll
            if (REBAL == "WEEKLY" and tk not in self.force and not self.rebal_day and cur != 0 and want != 0 and want != cur
                    and np.sign(want) == np.sign(cur) and self._is_estab(tk) and abs(cur) <= self.capq.get(tk, 1e18)):
                self.cnt["W_skip"] += 1
                self.cnt["W_skip_contracts"] += abs(want - cur)
                self._episode(tk, cur)
                continue
''')
rep('''                self.pfe[k] = a[k] * kk * (min(1.0, cap / abs(n_raw)) if (pxn > 0 and n_raw != 0) else 1.0)''',
'''                self.pfe[k] = a[k] * kk * (min(1.0, cap / abs(n_raw)) if (pxn > 0 and n_raw != 0) else 1.0)
                self.capq[k] = cap if pxn > 0 else 1e18''')
rep('''                self._l2_trade(tk, x, c, n, fav)
''', '''                self._l2_trade(tk, x, c, n, fav)
                self._l3_trade(tk, x, c, n, fav, F)
            self._l3_after(tk, c)
''')
rep('''        self.sigs, self.f60, self.block, self.force = {}, {}, {}, set()
''', '''        self.sigs, self.f60, self.block, self.force = {}, {}, {}, set()
        self.qsg, self.qual, self.capq, self.stc = {}, {}, {}, {}
        _lib.l3_init(self)
''')
rep('''    _l2_report = _lib.l2_report
''', '''    _l2_report = _lib.l2_report
    _l3_trade = _lib.l3_trade
    _l3_after = _lib.l3_after

    def _is_estab(self, tk):
        x = self.ep_x.get(tk)
        return bool(x is not None and x.get("grad"))
''')
rep('''                self._l2_report(st2)
''', '''                self._l2_report(st2)
                _lib.l3_report(self, st2)
''')
rep('''        PFX = {1: ("M1",), 2: ("M2", "M3", "M5"), 3: ("M4", "M9"), 4: ("P ", "A years", "A class")}.get(OUT, ("",))''',
'''        PFX = {1: ("M1",), 2: ("M2", "M3", "M5"), 3: ("M4", "M9"), 4: ("P ", "A years", "A class", "L3")}.get(OUT, ("",))''')
# protocol text in main header (short, main is near the 64k cap; full text lives in wplib)
rep('''# ============================== L2 PROTOCOL (frozen before any L2 output was seen) ==============================''',
'''# L3 (28 Nov 2026): ENTRY Q05 entry qualification, REBAL WEEKLY for established positions. Protocol text: wplib.py.
# ============================== L2 PROTOCOL (frozen before any L2 output was seen) ==============================''')
cfg2 = cfg + '''ENTRY = "F0"                    # F0 original entry | Q05 entry qualification (see wplib L3 protocol)
QTH = 0.5                       # qualification level (fixed; no other value is run)
REBAL = "DAILY"                 # DAILY original | WEEKLY discretionary resizing of established positions on the first decision of each week
'''
lib_add = r'''


# ============================== L3 PROTOCOL (frozen before any L3 output was seen, 28 Nov 2026) ==============================
# Q05 ENTRY QUALIFICATION (native, prospective, every market every session)
#   Observation state per market: sign of the combined forecast F. A new observation episode starts at every sign
#   change of F (F = 0 or no forecast changes nothing). It starts unqualified and becomes qualified at the first session
#   with s x F >= QTH (0.5); it stays qualified until the next sign change, whatever |F| does in between.
#   A position may OPEN (from flat, or as a reversal) only in the direction of a qualified observation episode. Until the
#   current episode qualifies the target is zero, so under original management a sign change of F closes the position
#   and the reversal waits for qualification (never-qualifying episodes simply stay flat and are counted).
#   Once open, original management sizes by F exactly as before; A2-D management governs established positions exactly
#   as in L2. After any mandatory exit, the L2 re-entry rule applies AND the new direction must be qualified.
# WEEKLY REBALANCING (established positions only, i.e. graduated and persistent until closed)
#   Discretionary size changes (same direction, non-zero target) are executed only at the first decision of each ISO
#   week. Daily, unchanged: trend invalidation (sign change, A2-D slow exit), mandatory exits, opening and closing,
#   notional-cap breaches (a position above the cap is cut at once), rolls and expiry handling. Young positions daily.
# A2-D ATTRIBUTION (A2-D runs): each session of an established position is classed S1 (F agrees, |F| >= floor: base
#   sizing), S2 (F agrees, |F| < floor: floor lifts size), S3 (F opposes, Fs supports: base would have exited or
#   reversed). Before the first S3 session of a trade is "pre-break", after it "post-break". Avoided premature exit =
#   all P&L after the break (split S3 / resumed S1-S2); floor share pre-break = S2 P&L x (1 - |F| / floor). Oscillation
#   and cost effects come from the run comparison (direction changes, fees and slippage). Winner retention uses fixed
#   base reference windows (market, entry date, exit date of the base top-5% trades), so merged episodes are not counted
#   twice: a candidate earns each window once, and P&L between two merged windows is counted in neither.
# INTERACTION INFERENCE: samples young trades at ages 3, 8, 13, 18 and established trades at graduation and every 10
#   sessions after. Forward 21 and 63 session market move in U0. Weighted least squares: f = a + b estab + pullback bin
#   dummies (0.5-1, 1-2, 2+) + estab x bins + controls (signed forecast s F, slow forecast s Fs, current/entry vol ratio,
#   open profit in U0, log age). Session weights (1) and episode weights (1 / samples in the episode). Standard errors
#   clustered by calendar month (absorbs overlapping windows within a month and cross-market dependence) and by year.


def l3_init(self):
    self.l3eid = 0
    self.l3p = defaultdict(list)
    self.l3s = []
    self.l3att = defaultdict(float)
    self.l3n = Counter()
    self.l3last = {}


def l3_trade(self, tk, x, c, n, fav, F):
    try:
        if "eid" not in x:
            self.l3eid += 1
            x["eid"] = self.l3eid
            x["nsmp"] = 0
        u0 = x["v"] * math.sqrt(21)
        if not u0 > 0:
            return
        age = n - x["n0"]
        prog, pb = fav / u0, (x["best"] - fav) / u0
        g = x.get("grad")
        take = (not g and age in (3, 8, 13, 18)) or (g and (age - g) % 10 == 0)
        if take and F is not None:
            vb = self.risk[tk].vb
            vr = (math.sqrt(vb) / self.mult[tk]) / x["v"] if (vb and vb > 0 and x["v"] > 0) else 1.0
            Fs = self.sigs.get(tk)
            pbin = 0 if pb < 0.5 else (1 if pb < 1 else (2 if pb < 2 else 3))
            feat = [1.0 if g else 0.0, pbin, x["s"] * F, x["s"] * (Fs or 0.0), vr, prog, math.log(max(age, 1))]
            mid = self.time.year * 12 + self.time.month
            x["nsmp"] += 1
            self.l3p[tk].append([0, x["s"], c, u0, feat, self.time.year, mid, x["eid"], None])
        if g and POLICY in ("A2D", "A2DS", "A3"):
            st_ = self.stc.get(tk)
            hs = self.held.get(tk)
            q = float(self.pos.get(hs, 0.0)) if hs is not None else 0.0
            pl = self.l3last.get(tk)
            if st_ is not None and pl is not None and q != 0:
                d = q * (c - pl) * self.mult[tk]
                if st_[0] == 3:
                    x["brk"] = True
                ph = "post" if x.get("brk") else "pre"
                self.l3att[(ph, st_[0])] += d
                self.l3n[(ph, st_[0])] += 1
                if ph == "pre" and st_[0] == 2 and st_[1] > 0:
                    self.l3att["floor_share_pre"] += d * (1.0 - st_[2] / st_[1])
    except Exception:
        self.errors.append("l3_trade " + traceback.format_exc()[-300:])


def l3_after(self, tk, c):
    try:
        self.l3last[tk] = c
        keep = []
        for p in self.l3p[tk]:
            p[0] += 1
            mv = p[1] * (c - p[2]) / p[3]
            if p[0] == 21:
                p[8] = mv
            if p[0] == 63:
                self.l3s.append((p[4], p[8], mv, p[5], p[6], p[7]))
                continue
            keep.append(p)
        self.l3p[tk] = keep
    except Exception:
        self.errors.append("l3_after " + traceback.format_exc()[-300:])


def _wls_cluster(X0, y, w, groups):
    keep = [0] + [j for j in range(1, X0.shape[1]) if np.std(X0[:, j]) > 1e-9]
    X = X0[:, keep]
    W = w[:, None]
    XtWX = X.T @ (X * W)
    try:
        inv = np.linalg.inv(XtWX)
    except Exception:
        inv = np.linalg.pinv(XtWX)
    b = inv @ (X.T @ (w * y))
    u = y - X @ b
    meat = np.zeros_like(XtWX)
    for g in np.unique(groups):
        m = groups == g
        s = (X[m] * (w[m] * u[m])[:, None]).sum(axis=0)
        meat += np.outer(s, s)
    G = len(np.unique(groups))
    k = X.shape[1]
    adj = G / max(G - 1, 1) * (len(y) - 1) / max(len(y) - k, 1)
    V = adj * inv @ meat @ inv
    bf = np.full(X0.shape[1], np.nan)
    sf = np.full(X0.shape[1], np.nan)
    bf[keep] = b
    sf[keep] = np.sqrt(np.maximum(np.diag(V), 0))
    return bf, sf, G


def l3_report(self, st):
    try:
        tot = sum(self.pnl_mkt.values())
        R = self.ep_rec
        fees_, slip_ = (sum(r["fees"] for r in R), sum(r["slip"] for r in R)) if R else (0.0, 0.0)
        dirchg = sum(1 for r in R if r.get("flipped"))
        st("L3 run", f"POLICY {POLICY} ENTRY {ENTRY} REBAL {REBAL}; net {tot / 1e3:+,.0f}k gross {(tot + fees_ + slip_) / 1e3:+,.0f}k "
           f"fees {fees_ / 1e3:,.0f}k slip {slip_ / 1e3:,.0f}k; episodes {len(R)}; reversals within 5 sessions {dirchg}; "
           f"obs episodes {self.cnt['Q_obs']} qualified {self.cnt['Q_qualified']} entry-waits {self.cnt['Q_wait']}; "
           f"weekly skips {self.cnt['W_skip']} contracts not traded {self.cnt['W_skip_contracts']:,.0f}; contracts traded {sum(self.ctr.values()):,.0f}")
        if self.l3n:
            A = self.l3att
            st("L3 A2D attribution", " ".join(f"{ph}/S{s_}: {A[(ph, s_)] / 1e3:+,.0f}k ({self.l3n[(ph, s_)]})" for ph in ("pre", "post") for s_ in (1, 2, 3)) +
               f"; floor share pre-break {A['floor_share_pre'] / 1e3:+,.0f}k; avoided premature exit (all post-break) "
               f"{sum(A[('post', s_)] for s_ in (1, 2, 3)) / 1e3:+,.0f}k")
        S = [s for s in self.l3s if s[1] is not None]
        if len(S) > 50:
            for hz, yi in (("f63", 2), ("f21", 1)):
                F_ = np.array([s[0] for s in S], dtype=float)
                y = np.array([s[yi] for s in S], dtype=float)
                est = F_[:, 0]
                pbin = F_[:, 1].astype(int)
                d1, d2, d3 = (pbin == 1) * 1.0, (pbin == 2) * 1.0, (pbin == 3) * 1.0
                X = np.column_stack([np.ones(len(y)), est, d1, d2, d3, est * d1, est * d2, est * d3, F_[:, 2], F_[:, 3], F_[:, 4], F_[:, 5], F_[:, 6]])
                eid = np.array([s[5] for s in S])
                cnts = Counter(eid.tolist())
                for wn, w in (("session", np.ones(len(y))), ("episode", np.array([1.0 / cnts[e] for e in eid]))):
                    for cn, grp in (("month", np.array([s[4] for s in S])), ("year", np.array([s[3] for s in S]))):
                        b, se, G = _wls_cluster(X, y, w, grp)
                        st(f"L3 interaction {hz} {wn} {cn}", f"n {len(y)} clusters {G}; estab x pb1-2 {b[6]:+.3f} (t {b[6] / se[6] if se[6] > 0 else float('nan'):+.2f}); "
                           f"estab x pb2+ {b[7]:+.3f} (t {b[7] / se[7] if se[7] > 0 else float('nan'):+.2f}); pb1-2 young {b[3]:+.3f} (t {b[3] / se[3] if se[3] > 0 else float('nan'):+.2f}); "
                           f"estab {b[1]:+.3f}; sF {b[8]:+.3f} sFs {b[9]:+.3f} volratio {b[10]:+.3f} prog {b[11]:+.3f} logage {b[12]:+.3f}")
                raw = {}
                for g in (0, 1):
                    for pbv in (0, 2):
                        m = (est == g) & (pbin == pbv)
                        raw[(g, pbv)] = (float(y[m].mean()) if m.any() else float("nan"), int(m.sum()))
                st(f"L3 raw cells {hz}", " ".join(f"{'estab' if g else 'young'}/pb{('<.5', '', '1-2')[pbv]}: {raw[(g, pbv)][0]:+.3f} ({raw[(g, pbv)][1]})" for g in (0, 1) for pbv in (0, 2)) +
                   f"; raw DiD {(raw[(1, 2)][0] - raw[(1, 0)][0]) - (raw[(0, 2)][0] - raw[(0, 0)][0]):+.3f}")
        M = [r["m60"] for r in R if r.get("m60")]
        if M:
            c3 = sum(1 for m in M if m["cur"] >= 3)
            e3 = sum(1 for m in M if m["ent"] >= 3)
            b3 = sum(1 for m in M if m["cur"] >= 3 and m["ent"] >= 3)
            vr = [m["ent"] / m["cur"] for m in M if m["cur"] > 0.5]
            st("L3 reconcile 47 vs 66", f"trades open at 60 with a position {len(M)}; current-vol 3+ {c3}; entry-vol 3+ {e3}; both {b3}; "
               f"entry-vol only {e3 - b3}; current-vol only {c3 - b3}; median progress ratio entry/current units {np.median(vr) if vr else float('nan'):.2f}")
    except Exception:
        st("Z l3 error", traceback.format_exc()[-400:])
'''
lib2 = lib.replace('from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT', 'from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL') + lib_add
open('main_l3.py', 'w').write(main); open('wplib3.py', 'w').write(lib2); open('wpcfg3.py', 'w').write(cfg2)
json.dump(mp, open('edits_main_l3.json', 'w'))
def ck(x):
    h = 0
    for i, ch in enumerate(x): h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
    return h
print('main', len(main), ck(main), 'lib', len(lib2), ck(lib2), 'cfg', len(cfg2), ck(cfg2), 'mainedits', len(json.dumps(mp)))
