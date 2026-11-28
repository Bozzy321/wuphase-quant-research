E2 = []
def e(o, n): E2.append([o, n])
e('VERSION = "WuPhase CTA-BASE-002 V1-D (B diagnostic, 28 Nov 2026)"', 'VERSION = "WuPhase CTA-BASE-002 V1-D2 (B diagnostic, 28 Nov 2026)"')
# signed slippage, split into the 1-tick model charge and timing drift
e("""                if ref is not None and t > 0:
                    self.dev[kind].append(abs(px - ref) / t)
                    sl = abs(px - ref) * abs(q) * m
                    self.slip_mkt[tk] += sl
                    if kind == "roll":
                        self.roll_mkt[tk] += sl + fee""",
"""                if ref is not None and t > 0:
                    self.dev[kind].append(abs(px - ref) / t)
                    sl = (px - ref) * q * m
                    self.slip_mkt[tk] += sl
                    self.tickc += t * abs(q) * m
                    if kind == "roll":
                        self.roll_mkt[tk] += sl + fee""")
e("""        self.dchk = defaultdict(Counter)
""", """        self.dchk = defaultdict(Counter)
        self.tickc, self.qmis = 0.0, []
""")
# holdings check against LEAN
e("""            self.gap_hist.append((lean - self.ledger, gap))""",
"""            self.gap_hist.append((lean - self.ledger, gap))
            mis = 0.0
            for kv in self.portfolio:
                h_ = kv.value
                if h_.symbol.security_type == SecurityType.FUTURE and abs(float(h_.quantity) - self.pos.get(h_.symbol, 0.0)) > 1e-9:
                    mis += abs(float(h_.quantity) - self.pos.get(h_.symbol, 0.0))
            self.qmis.append(mis)""")
# store F at entry
e("""                                 roll0=self.roll_mkt[tk], pmin=0.0, ppk=0.0,""",
"""                                 roll0=self.roll_mkt[tk], pmin=0.0, ppk=0.0, F0=self.sig.get(tk) or 0.0,""")
e("""                                    flipped=False, post21=None, post63=None, v=x["v"], q0=x["q0"], mult=self.mult[tk]))""",
"""                                    flipped=False, post21=None, post63=None, v=x["v"], q0=x["q0"], mult=self.mult[tk],
                                    F0=x["F0"]))""")
# split long statistics into 200-character pieces
e("""    def _diag_report(self, st):
        R = self.ep_rec""",
"""    def _diag_report(self, st0):
        def st(k, v):
            v = str(v)
            for i in range(0, max(len(v), 1), 200):
                st0(k + ("" if i == 0 else f" .{i // 200}"), v[i:i + 200])
        R = self.ep_rec""")
e("""        st("P6 costs", f"fees {fees / 1e3:,.0f}k slippage {slip / 1e3:,.0f}k, of which rolls (fees+slippage) {roll / 1e3:,.0f}k; \"""",
"""        st("P6 costs", f"fees {fees / 1e3:,.0f}k signed slippage {slip / 1e3:,.0f}k (1-tick model charge {self.tickc / 1e3:,.0f}k, timing drift "
           f"{(slip - self.tickc) / 1e3:,.0f}k), rolls (fees+slippage) {roll / 1e3:,.0f}k; \"""")
e("""        st("E sessions",""", """        Qm = np.array(self.qmis) if self.qmis else np.array([0.0])
        st("E qty", f"decisions where LEAN holdings differ from the ledger's {int((Qm > 0).sum())}; max contracts differing {Qm.max():.0f}; "
           f"LEAN total fees {float(self.portfolio.total_fees):,.0f} vs ledger {self.fees:,.0f}")
        mat = [r for r in R if abs(r["F0"]) >= 0.5]
        if mat:
            mp_ = np.array([r["pnl"] for r in mat])
            st("P9 material", f"episodes entered with |F| >= 0.5: n {len(mat)}, winners {int((mp_ > 0).sum())}, P&L {mp_.sum() / 1e3:,.0f}k, "
               f"duration median {np.median([r['dur'] for r in mat]):.0f}; smaller-signal episodes n {len(R) - len(mat)} P&L "
               f"{(pnl.sum() - mp_.sum()) / 1e3:,.0f}k")
        st("E sessions",""")
