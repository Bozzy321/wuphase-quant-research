# SB-002 (EXPLORATORY): exposure persistence vs target chasing, lightweight simulation on the research node.
# Continuous positions (no rounding, no portfolio interaction), one market at a time, position in risk units:
# x_t = policy forecast (same scale as F), daily P&L = x_{t-1} * (p_t - p_{t-1}) / sigma_{t-1}. Sharpe is scale free,
# so comparing Sharpe compares policies at matched risk. Costs: c x |x_t - x_{t-1}| in daily-sigma units.
# Discovery markets, 2010-2022. Not a LEAN result and not equivalent to a portfolio backtest.
buf4 = io.StringIO()
def pol_run(df, kind):
    F, Fs, d, age, prog = df.F.values, df.Fs.values, df.d.values, df.age.values, df.prog.values
    x = np.zeros(len(df)); held = 0.0
    for i in range(len(df)):
        f = F[i] if np.isfinite(F[i]) else 0.0
        est = age[i] >= 21 and np.isfinite(prog[i]) and prog[i] >= 1 and d[i] != 0
        if kind == "P0 chase":
            t = f
        elif kind == "P1 A2D-like":
            t = d[i] * max(d[i] * f, 0.5) if est else f
        elif kind == "P2 asymmetric":
            if est:
                want = d[i] * max(d[i] * f, 0.5)
                if np.sign(held) != d[i]:
                    t = want
                elif abs(want) >= abs(held):
                    t = want                      # additions follow the forecast
                elif d[i] * f < 0 and abs(want) < 0.5 * abs(held):
                    t = want                      # reductions need fast disagreement and a halving of the target
                else:
                    t = held
            else:
                t = f
        elif kind == "P3 buffer 0.5":
            t = f if abs(f - held) > 0.5 else held
        x[i] = t; held = t
    return x
res = {}
for kind in ("P0 chase", "P1 A2D-like", "P2 asymmetric", "P3 buffer 0.5"):
    port = None; tos = []; ex = []
    for tk, g_ in D.groupby("tk"):
        g_ = g_.sort_index()
        x = pol_run(g_, kind)
        r = np.r_[0.0, (np.diff(g_.p.values) / g_.sd.values[:-1])]
        pnl = np.r_[0.0, x[:-1] * r[1:]]
        to = np.r_[0.0, np.abs(np.diff(x))]
        s = pd.DataFrame({"g": pnl, "to": to}, index=g_.index)
        port = s if port is None else port.add(s, fill_value=0.0)
        tos.append(to.mean()); ex.append(np.abs(x).mean())
    port = port / 20.0
    out = []
    for c in (0.0, 0.02, 0.05):
        net = port.g - c * port.to
        yr = net.groupby(net.index.year).sum()
        out.append(f"c {c:.2f}: Sharpe {net.mean() / net.std() * math.sqrt(252):+.2f}")
        res[(kind, c)] = net
    print(f"{kind:14s} mean|x| {np.mean(ex):.2f} turnover/day {np.mean(tos):.3f}  " + "  ".join(out), file=buf4)
print("\nYearly difference vs P1 A2D-like (pooled portfolio, per-unit-risk Sharpe-scaled not applied; t across years):", file=buf4)
for kind in ("P0 chase", "P2 asymmetric", "P3 buffer 0.5"):
    for c in (0.0, 0.02):
        a = res[(kind, c)]; b = res[("P1 A2D-like", c)]
        a = a / a.std(); b = b / b.std()
        dy = (a - b).groupby(a.index.year).sum()
        print(f"  {kind:14s} c {c:.2f}: mean {dy.mean():+.3f} t {dy.mean() / (dy.std(ddof=1) / math.sqrt(len(dy))):+.2f} pos {(dy > 0).sum()}/{len(dy)}", file=buf4)
print(buf4.getvalue())
