E = []
def e(o, n): E.append([o, n])
e('VERSION = "WuPhase CTA-BASE-002 V1 (28 Nov 2026)"\nVARIANT = "B"',
  'VERSION = "WuPhase CTA-BASE-002 V1-D (B diagnostic, 28 Nov 2026)"\nVARIANT = "B"\nSIGNAL = "MAIN"                 # MAIN (frozen B) or S20 / S60 / S130 / S260 (CTA-SPEED single horizons)')
e("# Output goes to runtime statistics (QC's 100 KB log cap is not used).",
  "# Output goes to runtime statistics (QC's 100 KB log cap is not used).\n# V1-D adds measurement only (PATH-A anatomy, ATTRIBUTION, execution distribution, ledger reconciliation, FX/SI data\n# check). With VARIANT B and SIGNAL MAIN it must reproduce V1-B's trades exactly (final equity 15,606,925).")
e("_E = math.sqrt(2.0 / math.pi)\n", "_E = math.sqrt(2.0 / math.pi)\nSCALE_ONE = 1.0 / _E\n")
e("        self.led_diff = []\n        self.schedule.on(",
  """        self.led_diff = []
        # ---- diagnostics (measurement only; no trading effect) ----
        self.nsess, self.fage, self.fsg = Counter(), {}, {}
        self.ep_x, self.ep_rec, self.post, self.last_exit = {}, [], defaultdict(list), {}
        self.fees_mkt, self.slip_mkt, self.roll_mkt = defaultdict(float), defaultdict(float), defaultdict(float)
        self.dev, self.order_kind = defaultdict(list), {}
        self.gap_hist, self.upd, self.upd_hist = [], 0, []
        self.dchk = defaultdict(Counter)
        self.schedule.on(""")
e("""            if ref is not None and t > 0:
                self.fill_ticks.append(abs(px - ref) / t)
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])""",
"""            if ref is not None and t > 0:
                self.fill_ticks.append(abs(px - ref) / t)
            try:
                kind = self.order_kind.pop(oe.order_id, "trade")
                self.fees_mkt[tk] += fee
                if ref is not None and t > 0:
                    self.dev[kind].append(abs(px - ref) / t)
                    sl = abs(px - ref) * abs(q) * m
                    self.slip_mkt[tk] += sl
                    if kind == "roll":
                        self.roll_mkt[tk] += sl + fee
                elif kind == "roll":
                    self.roll_mkt[tk] += fee
            except Exception:
                pass
        except Exception:
            self.errors.append(traceback.format_exc()[-400:])""")
e("""                    if sym in self.mark and self.pos[sym] != 0:
                        d = self.pos[sym] * (c - self.mark[sym]) * self._m(sym)""",
"""                    if sym in self.mark and self.pos[sym] != 0:
                        try:
                            tkd = self.tk_of.get(sym.canonical, "?")
                            self.dchk[tkd]["held_bars"] += 1
                            self.dchk[tkd]["held_zero_chg"] += int(c == self.mark[sym])
                            self.dchk[tkd]["held_zero_vol"] += int(float(data.bars[sym].volume) <= 0)
                        except Exception:
                            pass
                        d = self.pos[sym] * (c - self.mark[sym]) * self._m(sym)""")
e("""                self.last_bar[tk] = b.end_time
                self._market_update(tk, float(b.close), b.end_time)""",
"""                self.last_bar[tk] = b.end_time
                self._dcheck(tk, f, data, float(b.close))
                self._market_update(tk, float(b.close), b.end_time)""")
e("""            fs = [(P[-1] - P[-1 - h]) / (sp * math.sqrt(h)) for h in SPEEDS]
            F = max(-CLIP, min(CLIP, SCALE_MAIN * float(np.mean(fs))))""",
"""            fs = [(P[-1] - P[-1 - h]) / (sp * math.sqrt(h)) for h in SPEEDS]
            if SIGNAL == "MAIN":
                F = max(-CLIP, min(CLIP, SCALE_MAIN * float(np.mean(fs))))
            else:
                F = max(-CLIP, min(CLIP, SCALE_ONE * fs[SPEEDS.index(int(SIGNAL[1:]))]))""")
e("""        self.sig[tk] = F

""", """        self.sig[tk] = F
        self._diag_update(tk, c, F)

""")
e("""        self.led_diff.append(abs(lean - self.ledger))
""", """        self.led_diff.append(abs(lean - self.ledger))
        try:
            gap = 0.0
            for sym, qv in self.pos.items():
                if qv != 0 and sym in self.mark:
                    gap += qv * (float(self.securities[sym].price) - self.mark[sym]) * self._m(sym)
            self.gap_hist.append((lean - self.ledger, gap))
            self.upd_hist.append(self.upd)
            self.upd = 0
        except Exception:
            pass
""")
e("""                    self.market_order(hs, -q, tag=f"roll out {tk}")
                    self.market_order(tgt_sym[tk], q, tag=f"roll in {tk}")""",
"""                    o1 = self.market_order(hs, -q, tag=f"roll out {tk}")
                    o2 = self.market_order(tgt_sym[tk], q, tag=f"roll in {tk}")
                    self._tagk(o1, hs, "roll")
                    self._tagk(o2, tgt_sym[tk], "roll")""")
e("""                            self.market_order(hs, -q, tag=f"forced flat {tk}")""",
"""                            self._tagk(self.market_order(hs, -q, tag=f"forced flat {tk}"), hs, "forced")""")
e("""    def _episode(self, tk, q):
        s = int(np.sign(q))
        e = self.ep.get(tk)
        cum = self.pnl_mkt[tk]
        if e is not None:
            e[2] = max(e[2], cum - e[1])
            if s != e[0]:
                self.episodes.append((tk, e[0], cum - e[1], e[2], len(self.eq) - e[3]))
                e = None
                self.ep.pop(tk, None)
        if e is None and s != 0:
            self.ep[tk] = [s, cum, 0.0, len(self.eq)]
""", """    def _episode(self, tk, q):
        s = int(np.sign(q))
        e = self.ep.get(tk)
        cum = self.pnl_mkt[tk]
        self._ep_tick(tk, cum)
        if e is not None:
            e[2] = max(e[2], cum - e[1])
            if s != e[0]:
                self.episodes.append((tk, e[0], cum - e[1], e[2], len(self.eq) - e[3]))
                self._ep_close(tk, cum)
                e = None
                self.ep.pop(tk, None)
        if e is None and s != 0:
            self.ep[tk] = [s, cum, 0.0, len(self.eq)]
            self._ep_open(tk, s, q)

    # ---------- diagnostics (measurement only) ----------
    def _tagk(self, o, sym, kind):
        try:
            self.order_ref[o.order_id] = float(self.securities[sym].price)
            self.order_kind[o.order_id] = kind
        except Exception:
            pass

    def _dcheck(self, tk, f, data, c):
        try:
            D = self.dchk[tk]
            D["cont_bars"] += 1
            P = self.px[tk]
            zero = bool(P) and c == P[-1]
            D["cont_zero_chg"] += int(zero)
            mp = f.mapped
            if mp is None or not data.bars.contains_key(mp):
                D["oi_mapped_no_bar"] += 1
            if mp is not None:
                serial = self._contract_month(tk, mp.id.date)[1] not in CYCLE[tk]
                D["oi_mapped_serial"] += int(serial)
                D["zero_and_serial"] += int(zero and serial)
        except Exception:
            pass

    def _diag_update(self, tk, c, F):
        try:
            self.nsess[tk] += 1
            self.upd += 1
            n = self.nsess[tk]
            if F is not None:
                s = int(np.sign(F))
                if self.fsg.get(tk) == s:
                    self.fage[tk] = self.fage.get(tk, 0) + 1
                else:
                    self.fsg[tk], self.fage[tk] = s, 0
            x = self.ep_x.get(tk)
            if x is not None:
                fav = x["s"] * (c - x["p0"])
                x["cf"] += x["q0"] * (c - x["pl"]) * self.mult[tk]
                x["pl"] = c
                if fav > x["best"]:
                    x["best"], x["t_best"] = fav, n
                    if fav > x["best_at_dd"]:
                        x["rec"] = True
                x["worst"] = min(x["worst"], fav)
                dd = x["best"] - fav
                if dd > x["maxdd"]:
                    x["maxdd"], x["best_at_dd"], x["rec"] = dd, x["best"], False
            keep = []
            for p in self.post[tk]:
                p[0] += 1
                mv = p[1] * (c - p[2]) / p[3]
                if p[0] == 21:
                    self.ep_rec[p[4]]["post21"] = mv
                if p[0] == 63:
                    self.ep_rec[p[4]]["post63"] = mv
                    continue
                keep.append(p)
            self.post[tk] = keep
        except Exception:
            self.errors.append("diag " + traceback.format_exc()[-300:])

    def _ep_tick(self, tk, cum):
        x = self.ep_x.get(tk)
        if x is not None:
            pv = cum - x["cum0"]
            x["pmin"], x["ppk"] = min(x["pmin"], pv), max(x["ppk"], pv)

    def _ep_open(self, tk, s, q):
        try:
            c = self.px[tk][-1]
            v = math.sqrt(self.risk[tk].vb) / self.mult[tk]
            prev = self.last_exit.get(tk)
            n = self.nsess[tk]
            self.ep_x[tk] = dict(s=s, p0=c, pl=c, v=v, q0=abs(q) * s, cf=0.0, best=0.0, worst=0.0, t_best=n, maxdd=0.0,
                                 best_at_dd=0.0, rec=True, n0=n, d0=len(self.eq), age=self.fage.get(tk, 0),
                                 cum0=self.pnl_mkt[tk], fee0=self.fees_mkt[tk], slip0=self.slip_mkt[tk],
                                 roll0=self.roll_mkt[tk], pmin=0.0, ppk=0.0,
                                 reentry=(prev is not None and prev[1] == s and n - prev[0] <= 21),
                                 flip_in=(prev is not None and prev[1] == -s and n - prev[0] <= 5))
            if prev is not None and prev[1] == -s and n - prev[0] <= 5:
                self.ep_rec[prev[2]]["flipped"] = True
        except Exception:
            self.errors.append("ep_open " + traceback.format_exc()[-300:])

    def _ep_close(self, tk, cum):
        try:
            x = self.ep_x.pop(tk, None)
            if x is None:
                return
            n = self.nsess[tk]
            pnl = cum - x["cum0"]
            c = self.px[tk][-1]
            self.ep_rec.append(dict(tk=tk, s=x["s"], pnl=pnl, peak=max(x["ppk"], pnl), mfe=x["best"] / x["v"],
                                    mae=x["worst"] / x["v"], maxdd=x["maxdd"] / x["v"], rec=x["rec"], dur=n - x["n0"],
                                    since_best=n - x["t_best"], age=x["age"], year=self.eq[max(0, x["d0"] - 1)][0].year,
                                    cf=x["cf"], fees=self.fees_mkt[tk] - x["fee0"], slip=self.slip_mkt[tk] - x["slip0"],
                                    roll=self.roll_mkt[tk] - x["roll0"], reentry=x["reentry"], flip_in=x["flip_in"],
                                    flipped=False, post21=None, post63=None, v=x["v"], q0=x["q0"], mult=self.mult[tk]))
            self.post[tk].append([0, x["s"], c, x["v"] * math.sqrt(21), len(self.ep_rec) - 1])
            self.last_exit[tk] = (n, x["s"], len(self.ep_rec) - 1)
        except Exception:
            self.errors.append("ep_close " + traceback.format_exc()[-300:])

    def _diag_report(self, st):
        R = self.ep_rec
        if not R:
            st("P0", "no episodes")
            return
        pnl = np.array([r["pnl"] for r in R])
        peak = np.array([r["peak"] for r in R])
        dur = np.array([r["dur"] for r in R])
        mfe = np.array([r["mfe"] for r in R])
        mae = np.array([r["mae"] for r in R])
        win, pp = pnl > 0, peak > 0
        gb = peak[pp] - pnl[pp]
        st("P1 episodes", f"n {len(R)} winners {int(win.sum())} losers {int((~win).sum())}; P&L winners {pnl[win].sum() / 1e3:,.0f}k "
           f"losers {pnl[~win].sum() / 1e3:,.0f}k; duration median {np.median(dur):.0f} p90 {np.percentile(dur, 90):.0f}; winners "
           f"{np.median(dur[win]):.0f} losers {np.median(dur[~win]):.0f} sessions")
        st("P2 path", f"MFE (daily vol units) median {np.median(mfe):.1f} p90 {np.percentile(mfe, 90):.1f}; MAE median {np.median(mae):.1f} "
           f"p10 {np.percentile(mae, 10):.1f}; deepest correction median {np.median([r['maxdd'] for r in R]):.1f}; recovered to a new "
           f"extreme after it {np.mean([r['rec'] for r in R]):.2f}; sessions from best price to exit median "
           f"{np.median([r['since_best'] for r in R]):.0f}; trend age at entry median {np.median([r['age'] for r in R]):.0f}")
        st("P3 giveback", f"ever in profit {int(pp.sum())} of {len(R)}, of which ended losing {int((pp & ~win).sum())}; given back from peak "
           f"{gb.sum() / 1e3:,.0f}k (winners {(peak[pp & win] - pnl[pp & win]).sum() / 1e3:,.0f}k, turned losers "
           f"{(peak[pp & ~win] - pnl[pp & ~win]).sum() / 1e3:,.0f}k); ratio median {np.median(gb / peak[pp]):.2f} p75 {np.percentile(gb / peak[pp], 75):.2f}")
        p21 = [r for r in R if r["post21"] is not None]
        p63 = [r for r in R if r["post63"] is not None]
        mean = lambda rs, k: float(np.mean([r[k] for r in rs])) if rs else float("nan")
        st("P4 post-exit", f"direction-adjusted move after exit (monthly vol units): 21s mean {mean(p21, 'post21'):+.2f} share>=1 "
           f"{np.mean([r['post21'] >= 1 for r in p21]):.2f}; 63s mean {mean(p63, 'post63'):+.2f} share>=1 {np.mean([r['post63'] >= 1 for r in p63]):.2f} "
           f"share<=-1 {np.mean([r['post63'] <= -1 for r in p63]):.2f}; 63s winners {mean([r for r in p63 if r['pnl'] > 0], 'post63'):+.2f} "
           f"losers {mean([r for r in p63 if r['pnl'] <= 0], 'post63'):+.2f}")
        st("P5 re-entry", f"same-direction re-entry within 21 sessions {np.mean([r['reentry'] for r in R]):.2f}; opposite entry within 5 "
           f"{np.mean([r['flip_in'] for r in R]):.2f}; episodes per market-year {len(R) / max(1, len(set((r['tk'], r['year']) for r in R))):.1f}")
        fees, slip, roll = (sum(r[k] for r in R) for k in ("fees", "slip", "roll"))
        st("P6 costs", f"fees {fees / 1e3:,.0f}k slippage {slip / 1e3:,.0f}k, of which rolls (fees+slippage) {roll / 1e3:,.0f}k; "
           f"episode P&L before costs {(pnl.sum() + fees + slip) / 1e3:,.0f}k, after {pnl.sum() / 1e3:,.0f}k")
        cf = np.array([r["cf"] for r in R])
        st("P7 exposure changes", f"actual minus constant-entry-size P&L {(pnl.sum() - cf.sum()) / 1e3:,.0f}k (winners "
           f"{(pnl[win].sum() - cf[win].sum()) / 1e3:,.0f}k, losers {(pnl[~win].sum() - cf[~win].sum()) / 1e3:,.0f}k); constant-size {cf.sum() / 1e3:,.0f}k")
        per, cls = defaultdict(float), defaultdict(lambda: [0.0, 0.0])
        srt = sorted(R, key=lambda r: -r["pnl"])
        k5 = max(1, len(R) // 20)
        top = set(id(r) for r in srt[:k5])
        for r in R:
            per["2010-15" if r["year"] <= 2015 else ("2016-19" if r["year"] <= 2019 else "2020-22")] += r["pnl"]
            g = GROUP_OF[r["tk"]]
            cls[g][0] += r["pnl"]
            cls[g][1] += r["pnl"] if id(r) in top else 0.0
        st("P8 concentration", "by entry period $k " + " ".join(f"{k}:{v / 1e3:+,.0f}" for k, v in sorted(per.items())) +
           "; by class total/top5% " + " ".join(f"{k}:{v[0] / 1e3:+,.0f}/{v[1] / 1e3:+,.0f}" for k, v in sorted(cls.items())) +
           f"; top 5% episodes {sum(r['pnl'] for r in srt[:k5]) / 1e3:,.0f}k")
        A = defaultdict(lambda: [0, 0.0, 0.0])
        for r in R:
            fore = (r["post63"] or 0.0) * r["v"] * math.sqrt(21) * abs(r["q0"]) * r["mult"]
            if r["flipped"] and r["dur"] < 21:
                k = "1 oscillation"
            elif r["mfe"] < math.sqrt(21) and r["pnl"] <= 0:
                k = "2 failed start"
            elif r["post63"] is not None and r["post63"] >= 1:
                k = "3 premature exit"
            elif r["peak"] > 0 and r["pnl"] < 0.5 * r["peak"] and (r["post63"] is None or r["post63"] <= 0):
                k = "4 late exit"
            elif r["pnl"] > 0:
                k = "5 winner kept"
            else:
                k = "6 other loss"
            A[k][0] += 1
            A[k][1] += r["pnl"]
            A[k][2] += max(fore, 0.0)
        st("AT classes", " | ".join(f"{k}: n {v[0]} P&L {v[1] / 1e3:+,.0f}k continuation after exit {v[2] / 1e3:,.0f}k" for k, v in sorted(A.items())))
        ys = {y: v for y, v in getattr(self, "yearly", {}).items() if y >= 2010}
        ex = [v for y, v in ys.items() if y not in (2020, 2022)]
        st("AT ex2020_2022", f"annualised {100 * (np.prod([1 + v for v in ex]) ** (1 / max(1, len(ex))) - 1):+.2f}% over {len(ex)} years; "
           f"all {len(ys)} years {100 * (np.prod([1 + v for v in ys.values()]) ** (1 / max(1, len(ys))) - 1):+.2f}%")
        q = lambda a: " ".join(f"p{p} {np.percentile(a, p):.1f}" for p in (50, 75, 90, 95, 99)) + f" max {np.max(a):.1f}"
        st("E dev ticks", "; ".join(f"{k} n {len(v)}: {q(np.array(v))}" for k, v in self.dev.items() if v))
        G = np.array(self.gap_hist) if self.gap_hist else np.zeros((1, 2))
        res = G[:, 0] - G[:, 1]
        st("E ledger", f"LEAN minus ledger final {G[-1, 0]:,.0f} = price-source gap {G[-1, 1]:,.0f} + residual {res[-1]:,.0f}; max |total| "
           f"{np.abs(G[:, 0]).max():,.0f} max |gap| {np.abs(G[:, 1]).max():,.0f} max |residual| {np.abs(res).max():,.0f}")
        U = np.array(self.upd_hist) if self.upd_hist else np.array([0])
        st("E sessions", f"decisions {len(self.eq)}; market updates per decision median {np.median(U):.0f} p5 {np.percentile(U, 5):.0f} "
           f"max {U.max()}; decisions with fewer than 10 markets {int((U < 10).sum())}; sessions per market {min(self.nsess.values())} to {max(self.nsess.values())}")
        rows = []
        for tk in self.F:
            D = self.dchk[tk]
            cb, hb = max(D["cont_bars"], 1), max(D["held_bars"], 1)
            rows.append(f"{tk} c0 {D['cont_zero_chg'] / cb:.3f} oiNoBar {D['oi_mapped_no_bar'] / cb:.2f} oiSerial {D['oi_mapped_serial'] / cb:.2f} "
                        f"z&s {D['zero_and_serial']} h0 {D['held_zero_chg'] / hb:.3f} hv0 {D['held_zero_vol'] / hb:.3f}")
        st("D data 1", "; ".join(rows[:10]))
        st("D data 2", "; ".join(rows[10:]))
""")
e("""                self.episodes.append((tk, e[0], cum - e[1], max(e[2], cum - e[1]), len(self.eq) - e[3]))
            E = np.array""", """                self.episodes.append((tk, e[0], cum - e[1], max(e[2], cum - e[1]), len(self.eq) - e[3]))
                self._ep_close(tk, cum)
            E = np.array""")
e("""            st("Z err", self.errors[0][-300:] if self.errors else "none")""",
"""            try:
                self._diag_report(st)
            except Exception:
                st("Z diag error", traceback.format_exc()[-400:])
            st("Z err", self.errors[0][-300:] if self.errors else "none")""")
