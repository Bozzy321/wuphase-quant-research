# Addendum to mvm.py (needs its globals LED, OPW, BEG, FIN): (1) opportunity alignment and size-weighted capture only
# over windows in which the strategy held the market at some point (separates "not in the eligible set" from "in the
# set but on the wrong side or flat"); (2) A2-D and BASE marks restricted to the market-days on which M1 held a position,
# per unit of each strategy's average dollar risk (same markets, same days; mechanism, not a filter).
import math
out = []
for k, L in LED.items():
    o_ = L["OPP"]; m_ = o_.anyp
    for per in ("10-22", "23-26", "all"):
        sel = m_ & ((OPW.per == per) if per != "all" else True)
        w_, x = OPW[sel], o_[sel]; wd = w_.n
        if len(w_) == 0: continue
        out.append(f"{k:4s} {per}: windows positioned at some point {len(w_)} | aligned {(x.al * wd).sum() / wd.sum():.0%} flat {(x.fl * wd).sum() / wd.sum():.0%} opposite {(x.op * wd).sum() / wd.sum():.0%}"
                   f" | size-weighted capture {x.usd.sum() / (w_.move.sum() * L['risk']):+.2f} | directional capture {x.cap_r.sum() / w_.move.sum():+.2f}")
M1h = {t: (LED["M1"]["POSD"][t].shift(1).fillna(0.0) != 0) for t in P2}
for k in ("A2D", "BASE", "M1"):
    L = LED[k]; tot = {"10-22": 0.0, "23-26": 0.0}; tot_all = {"10-22": 0.0, "23-26": 0.0}
    for t in P2:
        dp = L["DPNL"][t].loc[BEG:FIN]; mk = M1h[t].reindex(dp.index).fillna(False)
        for per, sl in (("10-22", slice(None, "2022")), ("23-26", slice("2023", None))):
            tot[per] += dp[mk].loc[sl].sum(); tot_all[per] += dp.loc[sl].sum()
    out.append(f"{k:4s} marks per unit of own average dollar risk, on M1's held market-days: 10-22 {tot['10-22'] / L['risk']:+,.0f}, 23-26 {tot['23-26'] / L['risk']:+,.0f}"
               f" | on all its own days: 10-22 {tot_all['10-22'] / L['risk']:+,.0f}, 23-26 {tot_all['23-26'] / L['risk']:+,.0f}")
MVM2_OUT = "\n".join(out)
print(MVM2_OUT)
