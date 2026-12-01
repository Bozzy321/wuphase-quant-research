# ENTRY-001 hourly horizons on the fixed subset (registration). Needs e1_core / e1_rep globals (EDAT, EPRE, EVT, CTL,
# evb, cell, cm). Hourly OHLC, same mapping, loaded year by year with a time budget; the limit reached is printed.
# For every daily bar t: entry = open of the first hourly bar ending after the daily bar's end time (bar must start
# within 4 days); 1 h = close of that bar, 4 h = close of the 4th bar; MFE/MAE over those bars; post-registration
# addition 1 (N05, R1A, J05) within 24 hourly bars. Vol unit = daily sd at t; 3 ticks round trip (1.5 on excursions).
import numpy as np, pandas as pd, time as _t
HMK = ["ES", "NQ", "NKD", "ZN", "ZB", "6E", "6J", "GC", "CL", "ZC"]
HMET = ["F1h", "F4h", "MFE4h", "MAE4h", "N05h", "R1Ah", "J05h"]
HMI = {m: i for i, m in enumerate(HMET)}
HD = globals().get("HD", {}); HLOG = globals().get("HLOG", [])
HBUDGET = globals().get("HBUDGET", 2400)
_h0 = _t.time()
for tk in HMK:
    if tk in HD:
        continue
    parts = []
    for y in range(2009, 2027):
        if _t.time() - _h0 > HBUDGET:
            break
        t1 = _t.time()
        h = qb.history(EDAT[tk]["sym"], datetime(y, 1, 1), datetime(y + 1, 1, 1) if y < 2026 else datetime(2026, 11, 1), Resolution.HOUR)
        if len(h):
            h = h.reset_index(); g = h.groupby("time")[["open", "high", "low", "close"]].last().astype(float).dropna(); parts.append(g)
        HLOG.append(f"{tk}{y}:{len(h)}r/{_t.time() - t1:.0f}s")
    if _t.time() - _h0 > HBUDGET:
        HLOG.append(f"budget reached at {tk}"); break
    df = pd.concat(parts); df = df[~df.index.duplicated(keep="last")].sort_index(); HD[tk] = df
_hl = _t.time() - _h0
MH = {}
for tk in [k for k in HMK if k in HD]:
    P = EPRE[tk]; df = HD[tk]; he = pd.to_datetime(df.index).values
    Oh, Hh, Lh, Ch = (df[c].values for c in ("open", "high", "low", "close")); nh = len(Ch)
    j = np.searchsorted(he, pd.to_datetime(P["tend"]).values, side="right")
    okj = (j + 23 < nh)
    jj = np.where(okj, j, 0)
    gap = (he[jj] - pd.to_datetime(P["tend"]).values) / np.timedelta64(1, "D")
    okj &= gap < 4 + 1 / 24
    sd, tick = P["sd"], P["tick"]; e0 = Oh[jj]
    A = {}
    for d in (1, -1):
        X = np.full((P["n"], len(HMET)), np.nan)
        X[:, 0] = d * (Ch[jj] - e0) / sd - 3 * tick / sd
        X[:, 1] = d * (Ch[np.minimum(jj + 3, nh - 1)] - e0) / sd - 3 * tick / sd
        hm = np.max(np.stack([Hh[np.minimum(jj + k, nh - 1)] for k in range(4)]), 0) - e0
        lm = np.min(np.stack([Lh[np.minimum(jj + k, nh - 1)] for k in range(4)]), 0) - e0
        X[:, 2] = (hm if d > 0 else -lm) / sd - 1.5 * tick / sd; X[:, 3] = (lm if d > 0 else -hm) / sd - 1.5 * tick / sd
        tdn = np.full(P["n"], np.inf); tup = np.full(P["n"], np.inf); reach = np.zeros(P["n"]); touched = np.zeros(P["n"], bool)
        for k in range(24):
            Hk = Hh[np.minimum(jj + k, nh - 1)]; Lk = Lh[np.minimum(jj + k, nh - 1)]
            fav = (Hk >= e0 + sd) if d > 0 else (Lk <= e0 - sd)
            reach[touched & fav] = 1.0
            adv5 = (Lk <= e0 - 0.5 * sd) if d > 0 else (Hk >= e0 + 0.5 * sd)
            fav5 = (Hk >= e0 + 0.5 * sd) if d > 0 else (Lk <= e0 - 0.5 * sd)
            tdn[adv5 & np.isinf(tdn)] = k; tup[fav5 & np.isinf(tup)] = k; touched |= adv5
        X[:, 4] = np.where(tdn < tup, 1.0, np.where(tup < tdn, 0.0, np.where(np.isfinite(tdn), 0.5, np.nan)))
        X[:, 5] = np.where(touched, reach, np.nan); X[:, 6] = reach
        X[~(okj & P["valid"])] = np.nan
        A[d] = X
    MH[tk] = A
HR = []
for i, r in EVT.iterrows():
    if r.tk not in MH or r.nctl == 0:
        continue
    A = MH[r.tk][r.d]; c = CTL[i]; Xc = A[c]
    rec = dict(typ=r.typ, d=r.d, tk=r.tk, cls=r.cls, date=r.date, per=r.per, nctl=len(c))
    cs = np.nansum(Xc, 0); cn = np.isfinite(Xc).sum(0)
    for m in HMET:
        rec["e_" + m] = A[r.t, HMI[m]]; rec["s_" + m] = cs[HMI[m]]; rec["n_" + m] = cn[HMI[m]]
    HR.append(rec)
HR = pd.DataFrame(HR)
o = [f"ENTRY-001 hourly subset: loaded {', '.join(f'{k} {len(HD[k])} bars {HD[k].index[0]}..{HD[k].index[-1]}' for k in HD)} in {_hl:.0f}s; not loaded: {[k for k in HMK if k not in HD]}",
     "per market-year load log (first 12): " + " ".join(HLOG[:12]),
     f"events with hourly outcome: {int(HR.e_F1h.notna().sum())} of {len(HR)}; EV units daily vol; P-type in points; * = month-block 95% excludes 0"]
for (typ, d), g in HR.groupby(["typ", "d"], sort=False):
    o.append(f"{typ}{'+' if d > 0 else '-'} n{int(g.e_F1h.notna().sum())}: ev/ctl F1h {g.e_F1h.mean():+.3f}/{cm(g, 'F1h'):+.3f} F4h {g.e_F4h.mean():+.3f}/{cm(g, 'F4h'):+.3f} | EV F1h {cell(g, 'F1h', z=True, dec=3)} F4h {cell(g, 'F4h', z=True, dec=3)} MFE4h {cell(g, 'MFE4h', dec=3)} MAE4h {cell(g, 'MAE4h', dec=3)}"
             + " | F4h by period " + " ".join(f"{p} {cell(g[g.per == p], 'F4h', dec=3)}" for p in ("10-16", "17-22", "23-26")))
    if typ in ("PB", "LR"):
        o.append(f"   [post-reg add 1, 24 h bars] N05h ev {g.e_N05h.mean():.0%} ctl {cm(g, 'N05h'):.0%} EV {cell(g, 'N05h', pct=True)}; R1Ah ev {g.e_R1Ah.mean():.0%} ctl {cm(g, 'R1Ah'):.0%} EV {cell(g, 'R1Ah', pct=True)}; J05h EV {cell(g, 'J05h', pct=True)}"
                 + " | R1Ah by period " + " ".join(f"{p} {cell(g[g.per == p], 'R1Ah', pct=True)}" for p in ("10-16", "17-22", "23-26"))
                 + " | NKD only R1Ah " + cell(g[g.tk == "NKD"], "R1Ah", pct=True) + " N05h " + cell(g[g.tk == "NKD"], "N05h", pct=True))
E1_HOUR_OUT = "\n".join(o)
print(E1_HOUR_OUT)
