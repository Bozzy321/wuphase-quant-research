# MOVES-001 CTA capture with the ACTUAL A2-D book (definitions.md section 1 (i)). Needs m_real.py globals and wp_io.
# Reads BD2's order list inside the kernel with the unchanged research/node2/mvm.py ledger (read-only use of an existing
# backtest: project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102), takes its daily marks P&L per market (USD at
# 10M, Panama close-to-close of the held position) and divides by 10 for USD 1M. Attribution by MOVES-001 episode type.
import numpy as np, pandas as pd
exec(open("wp_load.py").read(), globals())
_src = open("mvm.py").read(); _src = _src[:_src.index("LED = globals()")]
exec(_src, globals())
LEDM = globals().get("LEDM") or ledger("A2D")
DP = LEDM["DPNL"]; POS = LEDM["POSD"]
o = [f"MOVES-001 actual A2-D (BD2 10M, marks basis, /10 for USD 1M); orders {LEDM['n_orders']} missing pages {LEDM['miss']}"]
rows, tot, ordn = [], 0.0, 0.0
per_tot = {p: [0.0, 0.0] for p in PERS}
for t, P in MPRE.items():
    if t not in DP:
        continue
    dates = P["dates"]; dp = DP[t].reindex(dates).fillna(0.0).values / 10.0
    ps = np.sign(POS[t].reindex(dates).ffill().fillna(0.0).values)
    inr = (dates >= MD0) & (dates <= MD1)
    tot += dp[inr].sum(); ordn += dp[inr & (P["own"] < 0)].sum()
    pr = per_of(dates)
    for p in PERS:
        m = inr & (pr == p); per_tot[p][0] += dp[m].sum(); per_tot[p][1] += dp[m & (P["own"] < 0)].sum()
    EP = P["EP"]
    for k, e in (EP.iterrows() if len(EP) else []):
        if e.date < MD0 or e.date > MD1 - pd.Timedelta(days=90):
            continue
        a = e.ts
        rows.append(dict(tk=t, typ=e.typ, d=e.d, per=per_of([e.date])[0], al=ps[a] == e.d, op=ps[a] == -e.d,
                         pre=dp[max(0, a - 19):a + 1].sum(), first5=dp[a + 1:a + 6].sum(), dev=dp[a + 1:a + 61].sum(), span=dp[P["own"] == k].sum(),
                         al60=(ps[a + 1:a + 61] == e.d).mean()))
X = pd.DataFrame(rows)
yrs = 16.83
o.append(f"  total USD/yr {tot / yrs:+,.0f}; ordinary days {ordn / yrs:+,.0f}; inside spans {(tot - ordn) / yrs:+,.0f}")
yp = {"10-16": 7.0, "17-22": 6.0, "23-26": 3.83}
for p in PERS:
    o.append(f"  {p}: total {per_tot[p][0] / yp[p]:+,.0f}/yr ordinary {per_tot[p][1] / yp[p]:+,.0f}/yr spans {(per_tot[p][0] - per_tot[p][1]) / yp[p]:+,.0f}/yr")
for typ in ("abrupt", "mixed", "gradual"):
    for p in ("all",) + PERS:
        x = X[(X.typ == typ) & ((X.per == p) if p != "all" else True)]
        if len(x) == 0:
            continue
        o.append(f"  {typ:7s} {p:5s} n {len(x):3d} aligned at start {x.al.mean():.0%} opposite {x.op.mean():.0%} aligned days in dev60 {x.al60.mean():.0%} | USD per episode: pre20 {x.pre.mean():+,.0f} first5 {x.first5.mean():+,.0f} dev60 {x.dev.mean():+,.0f} span {x.span.mean():+,.0f} | span total {x.span.sum() / 1e3:+,.0f}k")
MA2D_OUT = "\n".join(o)
save("o_mva2d" + globals().get("MSUF", ""), MA2D_OUT)
print(MA2D_OUT)
