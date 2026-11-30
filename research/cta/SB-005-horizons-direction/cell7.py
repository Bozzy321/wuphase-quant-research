# SB-005 (EXPLORATORY): trend horizons, long/short asymmetry, classical benchmarks, sleeves vs blend, investor outcomes.
# Discovery markets, 2009-06-01 .. 2026-10-31 (all inspected data; NOTHING before 2009-06 is read: 2007-2009 is reserved).
# Continuous positions in risk units (position = signal / sigma, sigma = EWMA alpha 1/61 of price changes), one market at a
# time, equal-risk average across markets; no contracts, no portfolio covariance. Cost proxy c x |change in risk units|.
# Fixed textbook rules; no parameter search; each variant reported once. Statistics from 2011-07 (520-session warm-up).
buf7 = io.StringIO()
P2 = {}
for tk in G:
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2009, 6, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    s = h.groupby("time")["close"].last().astype(float); s.index = pd.to_datetime(s.index).normalize()
    P2[tk] = s[~s.index.duplicated()]
H = (5, 10, 20, 60, 130, 260, 520)
S0 = pd.Timestamp("2011-07-01")
def mk(p):
    d = p.diff(); sd = np.sqrt((d ** 2).ewm(alpha=1 / 61, adjust=False).mean())
    r = d / sd.shift(1)                                   # next-day return per unit of yesterday's risk
    return d, sd, r
def don(p, n):
    hi, lo = p.rolling(n).max().shift(1), p.rolling(n).min().shift(1); pos = np.zeros(len(p)); cur = 0.0
    for i, (c, a, b) in enumerate(zip(p.values, hi.values, lo.values)):
        if np.isfinite(a) and c > a: cur = 1.0
        elif np.isfinite(b) and c < b: cur = -1.0
        pos[i] = cur
    return pd.Series(pos, index=p.index)
SIG = {}
for tk, p in P2.items():
    d, sd, r = mk(p)
    sig = {f"TS{h}": np.sign(p - p.shift(h)) for h in H}
    sig["LONG"] = pd.Series(1.0, index=p.index)
    m12 = np.sign(p - p.shift(252)); sig["TS12m-monthly"] = m12.where(p.index.to_series().dt.month.diff().fillna(1) != 0).ffill()
    sig["DON100"] = don(p, 100)
    sig["MA50/200"] = np.sign(p.rolling(50).mean() - p.rolling(200).mean())
    sig["P>MA200"] = np.sign(p - p.rolling(200).mean())
    sig["BLEND20-260"] = sum(np.sign(p - p.shift(h)) for h in (20, 60, 130, 260)) / 4.0
    SIG[tk] = (r, sig)
def run(name, mode="sym"):
    pnl, to, nlong, nshort = [], [], [], []
    for tk, (r, sig) in SIG.items():
        x = sig[name].fillna(0.0)
        if mode == "long": x = x.clip(lower=0)
        if mode == "short": x = x.clip(upper=0)
        g = (x.shift(1) * r).loc[S0:]; t = x.diff().abs().loc[S0:]
        pnl.append(g.rename(tk)); to.append(t.rename(tk))
    Pn = pd.concat(pnl, axis=1).fillna(0.0); Tn = pd.concat(to, axis=1).fillna(0.0)
    return Pn.mean(axis=1), Tn.mean(axis=1), Pn
def stats(g, t, c=0.0):
    n = g - c * t; sh = n.mean() / n.std() * math.sqrt(252)
    eq = n.cumsum(); dd = (eq - eq.cummax()).min() / (n.std() * math.sqrt(252))
    yr = n.groupby(n.index.year).sum()
    per = {k: n.loc[a:b].mean() / n.loc[a:b].std() * math.sqrt(252) for k, (a, b) in
           {"11-15": ("2011-07", "2015-12"), "16-22": ("2016", "2022"), "23-26": ("2023", "2026-10")}.items()}
    r3 = n.rolling(756).mean() / n.rolling(756).std() * math.sqrt(252)
    uw = (eq < eq.cummax()).astype(int); runs = (uw.groupby((uw != uw.shift()).cumsum()).cumsum()).max()
    return sh, per, t.mean(), (yr > 0).mean(), r3.min(), dd, runs
with contextlib.redirect_stdout(buf7):
    print("== SB-005 portfolio of 20 markets, equal risk; Sharpe gross / net c 0.02; turnover; by period (net); "
          "% positive years; worst rolling-3y Sharpe; maxDD in annual-vol units; longest underwater (sessions) ==")
    names = [f"TS{h}" for h in H] + ["TS12m-monthly", "DON100", "MA50/200", "P>MA200", "BLEND20-260", "LONG"]
    for nm in names:
        g, t, _ = run(nm)
        a = stats(g, t, 0.0); b = stats(g, t, 0.02)
        print(f"{nm:14s} SR {a[0]:+.2f}/{b[0]:+.2f} TO {a[2]:.3f} | 11-15 {b[1]['11-15']:+.2f} 16-22 {b[1]['16-22']:+.2f} "
              f"23-26 {b[1]['23-26']:+.2f} | yrs+ {b[3]:.0%} r3min {b[4]:+.2f} DD {b[5]:+.2f} UW {b[6]}")
    print("\n== long-only vs short-only legs (net c 0.02 Sharpe; legs measured separately, same risk units) ==")
    for nm in ["TS20", "TS60", "TS260", "TS520", "TS12m-monthly", "DON100", "BLEND20-260"]:
        gl, tl, _ = run(nm, "long"); gs, ts, _ = run(nm, "short")
        print(f"{nm:14s} long-leg SR {stats(gl, tl, .02)[0]:+.2f} (23-26 {stats(gl, tl, .02)[1]['23-26']:+.2f})  "
              f"short-leg SR {stats(gs, ts, .02)[0]:+.2f} (23-26 {stats(gs, ts, .02)[1]['23-26']:+.2f})")
    gL, tL, _ = run("LONG")
    print("\n== directional skill vs drift: TS260 minus 0.5 x passive LONG (regression beta on LONG, annualised alpha) ==")
    for nm in ["TS60", "TS260", "TS12m-monthly", "BLEND20-260"]:
        g, t, _ = run(nm); n = g - 0.02 * t
        beta = np.cov(n, gL)[0, 1] / np.var(gL); alpha = (n - beta * gL).mean() * 252
        print(f"{nm:14s} beta to passive long {beta:+.2f}; alpha (risk units/yr) {alpha:+.3f}; corr {np.corrcoef(n, gL)[0, 1]:+.2f}")
    print("\n== by asset class, net Sharpe (TS60 / TS260 / BLEND20-260 / LONG) and long-leg / short-leg of BLEND ==")
    for gcls, L in GROUPS.items():
        row = []
        for nm in ["TS60", "TS260", "BLEND20-260", "LONG"]:
            _, _, Pn = run(nm); _, Tn, _ = run(nm)
            n = Pn[L].mean(axis=1); row.append(f"{n.mean() / n.std() * math.sqrt(252):+.2f}")
        _, _, Pl = run("BLEND20-260", "long"); _, _, Ps = run("BLEND20-260", "short")
        nl, ns = Pl[L].mean(axis=1), Ps[L].mean(axis=1)
        print(f"  {gcls:7s} " + " / ".join(row) + f" | long {nl.mean() / nl.std() * math.sqrt(252):+.2f} short {ns.mean() / ns.std() * math.sqrt(252):+.2f} (gross)")
    print("\n== horizon sleeves: correlation of TS sleeve returns, and equal-risk sleeve mix vs blend ==")
    sl = {h: run(f"TS{h}")[0] for h in H}
    C = pd.DataFrame(sl).corr(); print(C.round(2).to_string())
    mix = sum(sl[h] / sl[h].std() for h in (20, 60, 130, 260)) / 4; bl = run("BLEND20-260")[0]
    print(f"equal-risk sleeve mix 20-260 SR {mix.mean() / mix.std() * math.sqrt(252):+.2f} vs blend SR {bl.mean() / bl.std() * math.sqrt(252):+.2f} (gross)")
    mix7 = sum(sl[h] / sl[h].std() for h in H) / len(H)
    print(f"equal-risk sleeve mix 5-520 SR {mix7.mean() / mix7.std() * math.sqrt(252):+.2f} (gross)")
SB005_OUT = buf7.getvalue()
print(SB005_OUT)
