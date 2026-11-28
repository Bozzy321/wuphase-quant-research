src = open('base.py').read()
E = []
def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (a[:60], src.count(a))
    src = src.replace(a, b)

rep('VERSION = "WuPhase CTA-BASE-002 V1-D2 (B diagnostic, 28 Nov 2026)"',
    'VERSION = "WuPhase CTA-BASE-003 C1 (data and buffer corrections, 28 Nov 2026)"\n'
    'DATAFIX = False                 # True: forecast and risk series built from the liquid contract our own roll rule selects\n'
    'BUFFIX = False                  # True: buffer = 10% of the market\'s |F|=1 position (floor 0.5 contract), no sign override')
rep('''# V1-D adds measurement only''',
'''# CTA-BASE-003 C1 adds two corrections, each behind a flag (both False reproduces frozen B exactly):
#   DATAFIX  The OPEN_INTEREST continuous series is flat on 20% of FX sessions and 12% of SI sessions because LEAN maps
#            to thin off-cycle contracts. With DATAFIX the forecast and risk series are built from day-on-day changes of
#            the contract our own roll rule selects (liquid cycle months, the contract we trade). On a roll the change
#            is still measured on the outgoing contract, so no roll gap enters the series. A day with no bar for that
#            contract adds nothing (no invented flat day); the next bar carries the whole move.
#   BUFFIX   Frozen B traded whenever the rounded target changed sign, bypassing the buffer, and sized the buffer as
#            10% of the current target (which shrinks to nothing near F = 0). With BUFFIX the buffer is 10% of the
#            position the market would hold at |F| = 1 (the spec's own sizing unit), floor 0.5 contract, applied the
#            same way whatever the sign. The 10% is the frozen spec's number; nothing is retuned.
# V1-D adds measurement only''')
# state
rep('''        self.last_bar = {}
''', '''        self.last_bar = {}
        self.cc, self.cc_prev, self.sigc, self.p1 = {}, {}, {}, {}
''')
# record chain contract closes and the datafix update
rep('''            for kv in data.future_chains:
                tk = self.tk_of.get(kv.key)
                if tk is not None:
                    self.chain[tk] = [(c.symbol, c.expiry) for c in kv.value]
            for tk, f in self.F.items():
''', '''            for kv in data.future_chains:
                tk = self.tk_of.get(kv.key)
                if tk is not None:
                    self.chain[tk] = [(c.symbol, c.expiry) for c in kv.value]
                    if DATAFIX:
                        for c in kv.value:
                            s_ = c.symbol
                            if data.bars.contains_key(s_):
                                b_ = data.bars[s_]
                                old = self.cc.get(s_)
                                if old is None or old[1] != b_.end_time:
                                    self.cc_prev[s_] = old
                                    self.cc[s_] = (float(b_.close), b_.end_time)
            if DATAFIX:
                tnp_ = np.datetime64(self.time.date())
                for tk, f in self.F.items():
                    k = self.sigc.get(tk)
                    if k is not None and data.bars.contains_key(k) and k in self.cc:
                        c_now, t_now = self.cc[k]
                        if self.last_bar.get(tk) != t_now:
                            P_ = self.px[tk]
                            if not P_:
                                self.last_bar[tk] = t_now
                                self._dcheck(tk, f, data, c_now)
                                self._market_update(tk, c_now, t_now)
                            elif self.cc_prev.get(k) is not None:
                                self.last_bar[tk] = t_now
                                c = P_[-1] + (c_now - self.cc_prev[k][0])
                                self._dcheck(tk, f, data, c)
                                self._market_update(tk, c, t_now)
                    tg = self._target(tk, tnp_)
                    if tg is not None and data.bars.contains_key(tg[0]):
                        self.sigc[tk] = tg[0]
                    elif k is None and tg is not None:
                        self.sigc[tk] = tg[0]
                return
            for tk, f in self.F.items():
''')
# p1 position at |F| = 1
rep('''                n = a[k] * F * kk / math.sqrt(v)
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                if pxn > 0:
                    cap = MAX_NOTIONAL * tpv / pxn
                    n = max(-cap, min(cap, n))
                tgt[k] = n''', '''                n = a[k] * F * kk / math.sqrt(v)
                n1 = a[k] * kk / math.sqrt(v)
                sym = tgt_sym[k]
                pxn = abs(float(self.securities[sym].price)) * self._m(sym)
                if pxn > 0:
                    cap = MAX_NOTIONAL * tpv / pxn
                    n = max(-cap, min(cap, n))
                    n1 = min(cap, n1)
                tgt[k] = n
                self.p1[k] = n1''')
rep('''            if want == cur:
                self._episode(tk, want)
                continue
            if abs(tgt[tk] - cur) > max(BUFFER * abs(tgt[tk]), 0.5) or np.sign(want) != np.sign(cur):''',
'''            if want == cur:
                self._episode(tk, want)
                continue
            if BUFFIX:
                go = abs(tgt[tk] - cur) > max(BUFFER * (self.p1.get(tk, 0.0) if tk in keys else 0.0), 0.5)
            else:
                go = abs(tgt[tk] - cur) > max(BUFFER * abs(tgt[tk]), 0.5) or np.sign(want) != np.sign(cur)
            if go:''')
rep('''st("A run", f"{VERSION} variant {VARIANT}; ''', '''st("A run", f"{VERSION} variant {VARIANT} DATAFIX {DATAFIX} BUFFIX {BUFFIX}; ''')
open('c1.py','w').write(src)
print(len(src))
