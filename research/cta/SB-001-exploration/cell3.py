# cell 3: SB-001 A3b granularity with smaller contracts (exploratory; contract size factors from exchange specs)
MICRO = {"ES": .1, "NQ": .1, "RTY": .1, "6E": .1, "6B": .1, "6A": .1, "GC": .1, "SI": .2, "HG": .1, "CL": .1}
MINI = {"NG": .25, "ZW": .2, "ZC": .2, "ZS": .2}
buf3 = io.StringIO()
with contextlib.redirect_stdout(buf3):
    print("== A3b granularity with micro (and mini) contracts, 2022 vol, |F| = 1, IDM 2 ==")
    for lab, fac in (("standard", {}), ("micros", MICRO), ("micros+minis", {**MICRO, **MINI})):
        for K in (1e5, 2.5e5, 5e5, 1e6, 2e6, 5e6):
            n_ = []
            for tk, p in P.items():
                s = p[p.index.year == 2022]
                risk_c = s.diff().std() * MULT[tk] * math.sqrt(252) * fac.get(tk, 1.0)
                n_.append(K * 0.10 * 2.0 * (1 / (6 * len(GROUPS[G[tk]]))) / risk_c)
            n_ = np.array(n_)
            Fg = np.linspace(0.25, 2, 36)
            err = np.mean([np.mean(np.abs(np.round(n_ * f) - n_ * f) / (n_ * f)) for f in Fg])
            print(f"{lab:13s} K {K:>10,.0f}: median {np.median(n_):6.2f}; <1 {np.mean(n_ < 1):4.0%}; <3 {np.mean(n_ < 3):4.0%}; rounding error {err:4.0%}")
    print("markets without a smaller contract:", [t for t in P if t not in MICRO and t not in MINI])
print(buf3.getvalue())
