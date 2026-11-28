E = []
def e(old, new): E.append([old, new])
e('VERSION = "WuPhase UNI-002 pilot v1.0 (28 Nov 2026)"', 'VERSION = "WuPhase UNI-002 pilot v1.1 (28 Nov 2026)"')
# classify returns a reason for K2
e('''    if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
        return 0, False
    sr = _a(f, "SecurityReference", "security_reference")
    if sr is None:
        return 2, False
    dr = _a(sr, "IsDepositaryReceipt", "is_depositary_receipt", None) is True
    if _a(sr, "IsEtf", "is_etf", None) is True:
        return 2, dr
    st = _a(sr, "SecurityType", "security_type", None)
    if st is not None and str(st) != "ST00000001":
        return 2, dr
    if _a(sr, "IsPrimaryShare", "is_primary_share", None) is False:
        return 2, dr
    if dr:
        return 2, dr
    return (1 if _a(sr, "ExchangeId", "exchange_id", None) in ALLOWED_EXCH else 2), dr''',
'''    if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
        return 0, False, ""
    sr = _a(f, "SecurityReference", "security_reference")
    if sr is None:
        return 2, False, "no SecurityReference"
    dr = _a(sr, "IsDepositaryReceipt", "is_depositary_receipt", None) is True
    if _a(sr, "IsEtf", "is_etf", None) is True:
        return 2, dr, "IsEtf"
    st = _a(sr, "SecurityType", "security_type", None)
    if st is not None and str(st) != "ST00000001":
        return 2, dr, f"type {st}"
    if _a(sr, "IsPrimaryShare", "is_primary_share", None) is False:
        return 2, dr, "not primary share"
    if dr:
        return 2, dr, "depositary receipt"
    ex = _a(sr, "ExchangeId", "exchange_id", None)
    return (1, dr, "") if ex in ALLOWED_EXCH else (2, dr, f"exchange {ex}")''')
e('"k", "kl", "tk", "tks", "ndiv", "nspl", "jump", "hist", "dvsum", "ne", "nk1", "dr", "kchg")',
  '"k", "kl", "tk", "tks", "ndiv", "nspl", "jump", "hist", "dvsum", "ne", "nk1", "dr", "kchg", "why")')
e('self.hist, self.dvsum, self.ne, self.nk1, self.dr, self.kchg = [], 0.0, 0, 0, False, 0',
  'self.hist, self.dvsum, self.ne, self.nk1, self.dr, self.kchg, self.why = [], 0.0, 0, 0, False, 0, ""')
e('''        self.reclass = Counter()
        self.errors = []''', '''        self.reclass = Counter()
        self.dup_days, self.dup_n, self.rep_day = Counter(), [], []
        self.errors = []''')
e('''        uncl = []
        for f in fl:''', '''        uncl = []
        tkday, ndup, nrep, ncons = {}, 0, 0, 0
        for f in fl:''')
e('''            mc = fnum(_a(f, "MarketCap", "market_cap", 0)) if hf else 0.0''', '''            o = tkday.get(tk)
            if o is None:
                tkday[tk] = sid
            else:
                ndup += 1
                self.dup_days[(tk, o, sid) if o < sid else (tk, sid, o)] += 1
            mc = fnum(_a(f, "MarketCap", "market_cap", 0)) if hf else 0.0''')
e('''            if r.li == i - 1:
                if p > 0 and p == r.p:
                    r.rep += 1''', '''            if r.li == i - 1:
                ncons += 1
                if p > 0 and p == r.p:
                    nrep += 1
                    r.rep += 1''')
e('''                k, dr = classify(f)''', '''                k, dr, why = classify(f)
                r.why = why''')
e('''                a = fnum(_a(f, "AdjustedPrice", "adjusted_price", 0))
                if a > 0 and pf > 0:
                    iadj.append(a / (p * pf))''', '''                a = fnum(_a(f, "AdjustedPrice", "adjusted_price", 0))
                if a > 0 and pf > 0 and sf > 0:
                    iadj.append(a / (p * pf * sf))''')
e('''        self.pops.append((len(fl), kc[1], kc[2], kc[3], kc[4], kc[5]))''', '''        self.pops.append((len(fl), kc[1], kc[2], kc[3], kc[4], kc[5]))
        self.dup_n.append(ndup)
        self.rep_day.append((s, nrep / ncons if ncons else float("nan"), ncons))''')
e('''            self.say(f"AdjustedPrice / (Price x PriceFactor), {len(a):,} entry-sessions: "''',
  '''            self.say(f"AdjustedPrice / (Price x PriceFactor x SplitFactor), {len(a):,} entry-sessions: "''')
# P3: simultaneous duplicates
e('''        ch = Counter(len({t for t, _ in r.tks}) for r in multi.values())
        self.say(f"Number of distinct tickers per multi-ticker identifier: {dict(sorted(ch.items()))}.")''',
'''        ch = Counter(len({t for t, _ in r.tks}) for r in multi.values())
        self.say(f"Number of distinct tickers per multi-ticker identifier: {dict(sorted(ch.items()))}.")
        dn = np.array(self.dup_n)
        self.say(f"Same ticker on two identifiers in the SAME session: {len(self.dup_days):,} pairs; per session min {dn.min()}, "
                 f"mean {dn.mean():.1f}, max {dn.max()}. Largest pairs by sessions shared (ticker: identifier, class, "
                 f"fundamentals | identifier, class, fundamentals):")
        for (t, a_, b_), n in sorted(self.dup_days.items(), key=lambda kv: -kv[1])[:20]:
            ra, rb = self.st[a_], self.st[b_]
            self.say(f"   {t} {n} sessions: {a_} K{ra.kl} {'F' if ra.hft else '-'} dv {ra.dvsum / max(ra.n, 1):,.0f} | "
                     f"{b_} K{rb.kl} {'F' if rb.hft else '-'} dv {rb.dvsum / max(rb.n, 1):,.0f}")''')
# P5: K2 reasons
e('''        for s, n_uncl, n_pick, cov, pset in self.probes:''', '''        why = defaultdict(lambda: [0, 0.0, []])
        for s_, r in self.st.items():
            if r.k == 2:
                w = why[r.why]
                w[0] += 1
                w[1] += r.dvsum
                w[2].append((r.dvsum, s_))
        tdv = sum(r.dvsum for r in self.st.values() if r.k == 2) or 1.0
        self.say("K2 by reason (securities, share of K2 dollar volume, largest names):\\n" + "\\n".join(
            f"   {k_ or '?'}: {w[0]:,}, {w[1] / tdv:.3f}, " + ", ".join(self._tk_of(x[1]) for x in sorted(w[2], reverse=True)[:8])
            for k_, w in sorted(why.items(), key=lambda kv: -kv[1][1])))
        for s, n_uncl, n_pick, cov, pset in self.probes:''')
# P6: repeats per session and by price
e('''        self._uprice = J.loc[~J["fail"] & J["K"].isin([1, 3]), "ne"].sum() if len(J) else 0''', '''        R = sorted(self.rep_day, key=lambda x: -x[1] if x[1] == x[1] else 0)
        rv = np.array([x[1] for x in self.rep_day if x[1] == x[1]])
        self.say(f"Share of names repeating yesterday's close, per session: median {np.median(rv):.4f}, 95th percentile "
                 f"{np.percentile(rv, 95):.4f}, max {rv.max():.4f}. Highest sessions: "
                 + ", ".join(f"{x[0]} {x[1]:.3f}" for x in R[:12]))
        pr = np.array([self.st[s].p for s in self.st])
        D["px"] = pr
        J = J.join(D["px"])
        J["pb"] = pd.cut(J["px"], [0, 1, 5, 15, 50, 1e12], labels=["<1", "1-5", "5-15", "15-50", ">50"])
        tb = J.groupby(["K", "pb"], observed=True).agg(n=("rep", "size"), rep_median=("rep", "median"), fail_repeat=("fail_rep", "mean"))
        self.say("Repeated closes by last price (securities, median repeat rate, share failing the 5% rule):\\n"
                 + tb.to_string(float_format=lambda x: f"{x:.4f}"))
        self._uprice = J.loc[~J["fail"] & J["K"].isin([1, 3]), "ne"].sum() if len(J) else 0''')
e('''f"{(_time.time() - self.t0) / T * 7000 / 60:,.0f} minutes''', '''f"{(_time.time() - self.t0) / T * 7000 / 60:,.0f} minutes (memory is the binding limit, see the table)''')
