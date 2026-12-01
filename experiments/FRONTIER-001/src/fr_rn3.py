# FRONTIER-001 research-node ESTIMATE, part 3: breadth (registration-breadth.md). Runs in the fr001.ipynb kernel after
# fr_rn.py (reuses corr, weights, units, sim, stats and the loaded 20-market chains, then rebuilds the global arrays
# for the broad universe). Result text in FR_OUT3 (o_fr003.py).
import math
import numpy as np
import pandas as pd

NEW = {"GE": ("rates", (3, 6, 9, 12)), "BTC": ("crypto", tuple(range(1, 13))), "MBT": ("crypto", tuple(range(1, 13))),
       "VX": ("vol", tuple(range(1, 13))), "HE": ("livestock", (2, 4, 5, 6, 7, 8, 10, 12)),
       "LE": ("livestock", (2, 4, 6, 8, 10, 12)), "GF": ("livestock", (1, 3, 4, 5, 8, 9, 10, 11)),
       "RB": ("energy", tuple(range(1, 13))), "HO": ("energy", tuple(range(1, 13))), "BZ": ("energy", tuple(range(1, 13))),
       "KE": ("ags", (3, 5, 7, 9, 12)), "ZM": ("ags", (1, 3, 5, 7, 8, 9, 10, 12)), "ZL": ("ags", (1, 3, 5, 7, 8, 9, 10, 12)),
       "SB": ("softs", (3, 5, 7, 10))}
for k, (g, cy) in NEW.items():
    GROUP[k] = g
    CYCLE[k] = cy
PHYSICAL.update({"livestock", "softs"})
NEXT_MONTH.update({"RB", "HO"})
PARENTS = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "GE", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "RB",
           "HO", "BZ", "ZW", "ZC", "ZS", "KE", "ZM", "ZL", "HE", "LE", "GF", "SB", "BTC", "VX"]
MICRO = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC",
         "SI": "SIL", "CL": "MCL", "BTC": "MBT"}
PAR = {m: p for p, m in MICRO.items()}
MSTART["MBT"] = "2021-05-03"
CLS = {p: GROUP[p] for p in PARENTS}
DRV = dict(CLS)
DRV.update({"GC": "precious", "SI": "precious", "HG": "industrial"})
for p in PARENTS:
    if GROUP[p] == "ags":
        DRV[p] = "grains"

if "FRP3" not in globals():
    FRP3 = {}
for tk in PARENTS + list(PAR):
    if tk not in FRP3:
        try:
            P_, sym_, tick_, mult_ = panel(tk, START)
            FRP3[tk] = (P_, build(P_, tk), tick_, mult_)
        except Exception as ex:
            FRP3[tk] = None
            print("load fail", tk, str(ex)[:120])


def nextvol(tk):
    P_, df, _, _ = FRP3[tk]
    V = P_.pivot_table(index="d", columns="expiry", values="volume", aggfunc="last")
    exps = sorted(e for e in V.columns if contract_month(tk, e)[1] in CYCLE[tk])
    nxt = {e: (exps[i + 1] if i + 1 < len(exps) else None) for i, e in enumerate(exps)}
    out = np.zeros(len(df))
    for i, (d, e) in enumerate(zip(df.index, df["held"].values)):
        e2 = nxt.get(pd.Timestamp(e))
        if e2 is not None and d in V.index:
            v = V.at[d, e2]
            out[i] = 0.0 if v != v else float(v)
    return pd.Series(out, index=df.index)


XSV = {}
for tk in PARENTS + list(PAR):
    if FRP3.get(tk) is None or len(FRP3[tk][1]) == 0:
        continue
    df = FRP3[tk][1]
    df = df[df.index >= pd.Timestamp(START)]
    XSV[tk] = (df["vol"].fillna(0.0), nextvol(tk).reindex(df.index).fillna(0.0))

# rebuild the global arrays for the broad universe
FRD = {tk: dict(df=FRP3[tk][1], tick=FRP3[tk][2], mult=FRP3[tk][3]) for tk in FRP3 if FRP3[tk] is not None and len(FRP3[tk][1])}
cal = sorted(set().union(*[set(FRD[t]["df"].index) for t in FRD]))
cal = pd.DatetimeIndex([d for d in cal if d >= pd.Timestamp(START)])
T = len(cal)
TK = [t for t in PARENTS + list(PAR) if t in FRD]
J = {t: j for j, t in enumerate(TK)}
NM = len(TK)
mult = np.array([FRD[t]["mult"] for t in TK])
tick = np.array([FRD[t]["tick"] for t in TK])
fee = np.array([0.62 if t in PAR else 2.47 for t in TK])
DC = np.zeros((T, NM)); PX = np.full((T, NM), np.nan); RL = np.zeros((T, NM), bool)
VB = np.full((T, NM), np.nan); VOL = np.full((T, NM), np.nan); F_M1 = np.full((T, NM), np.nan); Z = np.zeros((T, NM))
NSESS = np.zeros((T, NM)); XS = np.zeros((T, NM), bool)
for t_ in TK:
    j = J[t_]
    df = FRD[t_]["df"]
    df = df[df.index >= pd.Timestamp(START)]
    m = FRD[t_]["mult"]
    dcd = df["dc"].fillna(0.0).values * m
    vb, v = np.zeros(len(df)), None
    for i, x in enumerate(dcd):
        q = x * x
        v = q if v is None else (1 - 1 / 61.0) * v + q / 61.0
        vb[i] = v
    c = df["close"].values
    n_ = np.arange(1, len(df) + 1)
    fm1 = np.full(len(df), np.nan)
    ok = (n_ > 260) & (vb > 0)
    fm1[ok] = np.sign(c[ok] - c[np.where(ok)[0] - 252])
    z = np.zeros(len(df))
    z[1:] = dcd[1:] / np.sqrt(np.where(vb[:-1] > 0, vb[:-1], np.nan))
    nv, xv = XSV[t_]
    nm = nv.rolling(252, min_periods=252).median().values
    xm = xv.rolling(252, min_periods=252).median().values
    xs = (n_ >= 252) & (nm >= 1000) & (xm >= 100)
    if t_ == "GE":
        xs &= df.index < pd.Timestamp("2023-04-01")
    ix = cal.get_indexer(df.index)
    g = ix >= 0
    ix = ix[g]
    DC[ix, j] = dcd[g]; PX[ix, j] = df["c_raw"].values[g]; RL[ix, j] = df["roll"].fillna(False).values[g].astype(bool)
    VB[ix, j] = vb[g]; VOL[ix, j] = df["vol"].values[g]; F_M1[ix, j] = fm1[g]; Z[ix, j] = np.nan_to_num(z[g])
    NSESS[ix, j] = n_[g]; XS[ix, j] = xs[g]
PX, VB, F_M1, NSESS = ff(PX), ff(VB), ff(F_M1), ff(NSESS)
XS = pd.DataFrame(XS.astype(float)).replace(0.0, np.nan).ffill(limit=5).fillna(0.0).values > 0
for mk, p in PAR.items():
    if mk in J and p in J:
        r_ = FRD[mk]["mult"] / FRD[p]["mult"]
        VB[:, J[mk]] = VB[:, J[p]] * r_ * r_
        F_M1[:, J[mk]] = F_M1[:, J[p]]
SD = np.sqrt(VB)
F_B = F_M1
months = pd.Series(cal).dt.to_period("M").values
first = np.r_[True, months[1:] != months[:-1]]
ACT, NXS = {}, []
for t in np.where(first)[0]:
    rep = {}
    nxs = 0
    for p in PARENTS:
        if p not in J:
            continue
        cands = ([MICRO[p]] if MICRO.get(p) in J else []) + [p]
        if not any(XS[t, J[x]] for x in cands):
            continue
        nxs += 1
        for x in cands:
            j = J[x]
            v = VOL[max(0, t - 200):t + 1, j]
            v = v[~np.isnan(v)][-63:]
            if NSESS[t, j] < 63 or len(v) < 63 or np.median(v) < 1000:
                continue
            if x in MSTART and np.busday_count(np.datetime64(MSTART[x]), np.datetime64(cal[t].date())) < 63:
                continue
            sdh = SD[max(0, t - 251):t + 1, J[p]]
            sdh = sdh[~np.isnan(sdh)]
            if len(sdh) < 63:
                continue
            rep[p] = (x, float(np.median(sdh)) * (FRD[x]["mult"] / FRD[p]["mult"]))
            break
    NXS.append(nxs)
    S = sorted(x for x, _ in rep.values())
    md = {x: m_ for x, m_ in rep.values()}
    while True:
        while S:
            a = weights(S)
            idx = [J[k] for k in S]
            C = corr(t, idx) if len(S) > 1 else None
            xv_ = np.array([a[k] for k in S])
            pv = math.sqrt(max(float(xv_ @ C @ xv_), 0)) if C is not None else 0
            idm = min(2.5, 1 / pv) if pv > 0 else 1.0
            nn = {k: a[k] * idm * 0.10 * 1e6 / math.sqrt(252) / md[k] for k in S}
            low = [k for k in S if nn[k] < 2.0]
            if not low:
                break
            S.remove(sorted(low, key=lambda k: (nn[k], -md[k], k))[0])
        byd = {}
        for k in S:
            byd.setdefault(DRV[PAR.get(k, k)], []).append(k)
        drop = []
        for d_, Lk in byd.items():
            if len(Lk) > 2:
                drop += sorted(Lk, key=lambda k: (md[k], k))[2:]
        if not drop:
            break
        S = [k for k in S if k not in drop]
    ACT[t] = S
act, ACTD = None, []
for t in range(T):
    if t in ACT:
        act = ACT[t]
    ACTD.append(act or [])
na = [len(ACT[t]) for t in ACT if cal[t] >= pd.Timestamp("2010-07-01")]
nd = [len(set(DRV[PAR.get(k, k)] for k in ACT[t])) for t in ACT if cal[t] >= pd.Timestamp("2010-07-01")]
out3 = [f"FR research-node ESTIMATE part 3 (breadth); loaded {len(TK)}; XS-eligible markets per month mean {np.mean(NXS[12:]):.1f}; "
        f"active mean {np.mean(na):.1f} min {min(na)} max {max(na)}; drivers mean {np.mean(nd):.1f}; Jan sets: "
        + " | ".join(f"{cal[t].year}:{','.join(ACT[t])}" for t in sorted(ACT) if cal[t].month == 1)]
U, U1, FF = units("M1")
for tv in (0.10, 0.15, 0.20):
    eq, cost, s1, gn, ctr = sim("M1", U, U1, FF, tv)
    line, mr, d0 = stats(eq, s1, gn, cost, ctr, tv)
    out3.append(f"M1W {line}")
    out3.append(f"MONTHS M1W {tv:.2f} {d0} " + " ".join(f"{100 * v:.2f}" for v in mr))
FR_OUT3 = "\n".join(out3)
print(FR_OUT3[:3000])
