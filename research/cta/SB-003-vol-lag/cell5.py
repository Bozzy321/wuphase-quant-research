# SB-003 (EXPLORATORY): is the weekly gain forecast lag or volatility-scaling lag? Contract-unit simulation.
# Position in contracts (continuous, no rounding) = forecast_used / sigma_used; P&L = position_{t-1} x price change.
# A2-D-like forecast (established: direction kept, floor 0.5). Variants differ only in how often the forecast and the
# volatility used for sizing are refreshed (D daily, W first session of each ISO week). Sharpe compares at matched risk.
buf5 = io.StringIO()
def run5(g_, fq, vq):
    F, d, age, prog, sd, p = g_.F.values, g_.d.values, g_.age.values, g_.prog.values, g_.sd.values, g_.p.values
    wk = pd.Index(g_.index).isocalendar().week.values if hasattr(pd.Index(g_.index), "isocalendar") else g_.index.isocalendar().week.values
    newwk = np.r_[True, wk[1:] != wk[:-1]]
    fu, su = 0.0, np.nan
    pos = np.zeros(len(g_))
    for i in range(len(g_)):
        f = F[i] if np.isfinite(F[i]) else 0.0
        est = age[i] >= 21 and np.isfinite(prog[i]) and prog[i] >= 1 and d[i] != 0
        ft = d[i] * max(d[i] * f, 0.5) if est else f
        flip = np.sign(ft) != np.sign(fu)
        if fq == "D" or newwk[i] or flip:
            fu = ft
        if vq == "D" or newwk[i] or flip or not np.isfinite(su):
            su = sd[i]
        pos[i] = fu / su if su and np.isfinite(su) and su > 0 else 0.0
    pnl = np.r_[0.0, pos[:-1] * np.diff(p)]
    risk = np.r_[np.nan, np.abs(pos[:-1]) * sd[:-1]]          # held risk in daily price-sigma units
    to = np.r_[0.0, np.abs(np.diff(pos)) * sd[1:]]              # turnover in risk units
    return pnl, risk, to
rows5 = {}
for lab, fq, vq in (("DD daily forecast, daily vol", "D", "D"), ("WW weekly forecast, weekly vol", "W", "W"),
                    ("DW daily forecast, weekly vol", "D", "W"), ("WD weekly forecast, daily vol", "W", "D")):
    parts = []
    for tk, g_ in D.groupby("tk"):
        g_ = g_.sort_index()
        pnl, risk, to = run5(g_, fq, vq)
        s = pd.DataFrame({"pnl": pnl / np.nanmean(risk), "risk": risk / np.nanmean(risk), "to": to / np.nanmean(risk)}, index=g_.index)
        parts.append(s)
    port = pd.concat(parts).groupby(level=0).mean()
    rows5[lab] = port
    for c in (0.0, 0.02):
        net = port.pnl - c * port.to
        print(f"{lab:32s} c {c:.2f}: Sharpe {net.mean() / net.std() * math.sqrt(252):+.2f}; held risk mean {port.risk.mean():.3f}; turnover {port.to.mean():.3f}", file=buf5)
base5 = rows5["DD daily forecast, daily vol"]
print("\nYearly difference vs DD (risk-normalised P&L, c 0; t across years):", file=buf5)
for lab in ("WW weekly forecast, weekly vol", "DW daily forecast, weekly vol", "WD weekly forecast, daily vol"):
    a = rows5[lab].pnl / rows5[lab].pnl.std(); b = base5.pnl / base5.pnl.std()
    dy = (a - b).groupby(a.index.year).sum()
    print(f"  {lab:32s} mean {dy.mean():+.3f} t {dy.mean() / (dy.std(ddof=1) / math.sqrt(len(dy))):+.2f} pos {(dy > 0).sum()}/{len(dy)}", file=buf5)
# risk drift: does held risk rise in established trends when vol is not rescaled, and does that pay?
ww = rows5["DW daily forecast, weekly vol"]
print(f"\nDW held risk vs DD held risk: mean ratio {(ww.risk / base5.risk).mean():.3f}", file=buf5)
print(buf5.getvalue())
