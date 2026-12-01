# FRONTIER-001 research-node estimate (vectorised risk-unit frontier; labelled an ESTIMATE, native runs confirm it).
# Run on the research node (project 40208954): the notebook cell is exec(open('fr_rn_run.py').read()), which loads
# wp_data.py / wp_io.py and execs this file; the result text goes to FR_OUT and is saved as o_fr001.py.
# Data: held-contract chains from wp_data.load (DI-001, fa2908b), from 2009-06-01 only (earlier history is reserved).
# Rules mirror the native harness (CE-002 eligibility at fixed USD 1M with TV 0.10, class weights, R0 IDM cap 2.5,
# notional cap 2 x equity per market, BASE daily with the 10% buffer, M1 monthly sign and monthly hold with the 1.5x
# overshoot rule); approximations: decisions at the close act from the next close (no open fill), fees 2.47 per
# standard and 0.62 per micro contract plus 1 tick per contract, rolls cost 2 x |position| x (tick + fee), no margin
# model (gross notional reported instead), micro risk = parent risk x multiplier ratio.
import math
import numpy as np
import pandas as pd
from datetime import datetime

PARENTS = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
MICRO = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC", "SI": "SIL", "CL": "MCL"}
PAR = {m: p for p, m in MICRO.items()}
CLS = {**{t: "equity" for t in ("ES", "NQ", "RTY", "NKD")}, **{t: "rates" for t in ("ZT", "ZF", "ZN", "ZB")},
       **{t: "fx" for t in ("6E", "6J", "6B", "6A")}, **{t: "metals" for t in ("GC", "SI", "HG")},
       **{t: "energy" for t in ("CL", "NG")}, **{t: "ags" for t in ("ZW", "ZC", "ZS")}}
DRV = dict(CLS)
DRV.update({"GC": "precious", "SI": "precious", "HG": "industrial", "ZW": "grains", "ZC": "grains", "ZS": "grains"})
MSTART = {"MES": "2019-05-01", "MNQ": "2019-05-01", "M2K": "2019-05-01", "M6E": "2009-03-01", "M6A": "2009-03-01",
          "M6B": "2009-03-01", "MJY": "2010-12-01", "MGC": "2010-10-01", "SIL": "2013-06-01", "MCL": "2021-07-01"}
SPEEDS = (20, 60, 130, 260)
_E = math.sqrt(2 / math.pi)
SCALE_MAIN = 1.0 / (_E * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SPEEDS for b in SPEEDS)) / len(SPEEDS))
TVS = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)
START = datetime(2009, 6, 1)

if "FRD" not in globals():
    FRD = {}
for tk in PARENTS + list(PAR):
    if tk not in FRD:
        try:
            FRD[tk] = load(tk, start=START)
        except Exception as ex:
            FRD[tk] = None
            print("load fail", tk, str(ex)[:100])

cal = sorted(set().union(*[set(FRD[t]["df"].index) for t in FRD if FRD[t] is not None]))
cal = pd.DatetimeIndex([d for d in cal if d >= pd.Timestamp(START)])
T = len(cal)
TK = [t for t in PARENTS + list(PAR) if FRD.get(t) is not None]
J = {t: j for j, t in enumerate(TK)}
NM = len(TK)
mult = np.array([FRD[t]["mult"] for t in TK])
tick = np.array([FRD[t]["tick"] for t in TK])
fee = np.array([0.62 if t in PAR else 2.47 for t in TK])
DC = np.zeros((T, NM)); PX = np.full((T, NM), np.nan); CH = np.full((T, NM), np.nan); RL = np.zeros((T, NM), bool)
VB = np.full((T, NM), np.nan); HAS = np.zeros((T, NM), bool); VOL = np.full((T, NM), np.nan)
F_M1 = np.full((T, NM), np.nan); F_B = np.full((T, NM), np.nan); Z = np.zeros((T, NM)); NSESS = np.zeros((T, NM))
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
    sdp = np.sqrt(vb) / m
    fm1 = np.full(len(df), np.nan)
    fb = np.full(len(df), np.nan)
    ok = (n_ >= 120) & (n_ > 260) & (vb > 0)
    for i in np.where(ok)[0]:
        fm1[i] = float(np.sign(c[i] - c[i - 252]))
        fs = [(c[i] - c[i - h]) / (sdp[i] * math.sqrt(h)) for h in SPEEDS]
        fb[i] = max(-2.0, min(2.0, SCALE_MAIN * float(np.mean(fs))))
    z = np.zeros(len(df))
    z[1:] = dcd[1:] / np.sqrt(np.where(vb[:-1] > 0, vb[:-1], np.nan))
    ix = cal.get_indexer(df.index)
    g = ix >= 0
    ix = ix[g]
    DC[ix, j] = dcd[g]; CH[ix, j] = c[g]; PX[ix, j] = df["c_raw"].values[g]; RL[ix, j] = df["roll"].fillna(False).values[g].astype(bool)
    VB[ix, j] = vb[g]; HAS[ix, j] = True; VOL[ix, j] = df["vol"].values[g]; F_M1[ix, j] = fm1[g]; F_B[ix, j] = fb[g]
    Z[ix, j] = np.nan_to_num(z[g]); NSESS[ix, j] = n_[g]
ff = lambda A: pd.DataFrame(A).ffill().to_numpy(copy=True)
PX, VB, F_M1, F_B, NSESS = ff(PX), ff(VB), ff(F_M1), ff(F_B), ff(NSESS)
# micros trade the parent's forecast and parent-scaled risk
for mk, p in PAR.items():
    if mk in J and p in J:
        r_ = FRD[mk]["mult"] / FRD[p]["mult"]
        VB[:, J[mk]] = VB[:, J[p]] * r_ * r_
        F_M1[:, J[mk]] = F_M1[:, J[p]]
        F_B[:, J[mk]] = F_B[:, J[p]]
SD = np.sqrt(VB)


def corr(t, idx, n=252):
    X = Z[max(0, t - n + 1):t + 1][:, idx]
    if X.shape[0] < 30:
        return None
    C = np.corrcoef(X.T)
    C = np.nan_to_num(C)
    np.fill_diagonal(C, 1.0)
    return C


def weights(S):
    g = {}
    for k in S:
        g.setdefault(CLS[PAR.get(k, k)], []).append(k)
    return {k: 1.0 / (len(g) * len(g[CLS[PAR.get(k, k)]])) for k in S}


# CE-002 eligibility, monthly, at fixed USD 1M and TV 0.10 (identical in every arm)
months = pd.Series(cal).dt.to_period("M").values
first = np.r_[True, months[1:] != months[:-1]]
ACT = {}
for t in np.where(first)[0]:
    rep = {}
    for p in PARENTS:
        if p not in J:
            continue
        for x in ([MICRO[p]] if MICRO.get(p) in J else []) + [p]:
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
            md = float(np.median(sdh)) * (FRD[x]["mult"] / FRD[p]["mult"])
            rep[p] = (x, md)
            break
    S = sorted(x for x, _ in rep.values())
    md = {x: m_ for x, m_ in rep.values()}
    while True:
        while S:
            a = weights(S)
            idx = [J[k] for k in S]
            C = corr(t, idx) if len(S) > 1 else None
            xv = np.array([a[k] for k in S])
            pv = math.sqrt(max(float(xv @ C @ xv), 0)) if C is not None else 0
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
act = None
ACTD = []
for t in range(T):
    if t in ACT:
        act = ACT[t]
    ACTD.append(act or [])


def units(fam):
    """Per day: target contracts per unit of (TV x equity) before caps and rounding, and the |F| = 1 position."""
    Fsrc = F_M1 if fam == "M1" else F_B
    U = np.zeros((T, NM)); U1 = np.zeros((T, NM)); Fm = None
    FF = np.full((T, NM), np.nan)
    for t in range(T):
        if fam == "M1":
            if first[t] or Fm is None:
                Fm = Fsrc[t].copy()
            Ft = Fm
        else:
            Ft = Fsrc[t]
        keys = [k for k in ACTD[t] if Ft[J[k]] == Ft[J[k]] and SD[t, J[k]] > 0 and PX[t, J[k]] == PX[t, J[k]]]
        if not keys:
            continue
        idx = [J[k] for k in keys]
        a = weights(keys)
        av = np.array([a[k] for k in keys])
        F = Ft[idx]
        C = corr(t, idx)
        if C is None:
            C = np.eye(len(idx))
        xh = av * np.sign(F)
        pv = math.sqrt(max(float(xh @ C @ xh), 0)) if C is not None else 0
        idm = min(2.5, 1 / pv) if pv > 0 else 1.0
        U[t, idx] = av * F * idm / math.sqrt(252) / SD[t, idx]
        U1[t, idx] = av * idm / math.sqrt(252) / SD[t, idx]
        FF[t, idx] = F
    return U, U1, FF


def sim(fam, U, U1, FF, tv):
    E = 1e6
    eq = np.zeros(T); cost = 0.0; pos = np.zeros(NM); s1 = np.zeros(T); gn = np.zeros(T); ctr = 0.0
    for t in range(T):
        if t > 0:
            E += float(np.sum(pos * DC[t]))
            rl = RL[t] & (pos != 0)
            if rl.any():
                c_ = float(np.sum(2 * np.abs(pos[rl]) * (tick[rl] * mult[rl] + fee[rl])))
                E -= c_; cost += c_
        eq[t] = E
        cap = np.where(PX[t] > 0, 2.0 * E / (np.abs(PX[t]) * mult), 0.0)
        tgt = np.clip(tv * E * U[t], -cap, cap)
        n1 = np.minimum(tv * E * U1[t], cap)
        want = np.round(tgt)
        new = pos.copy()
        for j in np.where((want != pos) | (pos != 0))[0]:
            cur, w = pos[j], want[j]
            if w == cur:
                continue
            if fam == "M1" and not first[t] and cur != 0 and w != 0 and np.sign(w) == np.sign(cur) \
                    and abs(cur) <= cap[j] and abs(cur) <= 1.5 * abs(w):
                continue
            if abs(tgt[j] - cur) > max(0.10 * n1[j], 0.5):
                new[j] = w
        d = np.abs(new - pos)
        if d.any():
            c_ = float(np.sum(d * (tick * mult + fee)))
            E -= c_; cost += c_; ctr += float(d.sum())
            eq[t] = E
        pos = new
        s1[t] = float(np.sum(np.abs(pos) * np.nan_to_num(SD[t]))) / E if E > 0 else 0
        gn[t] = float(np.sum(np.abs(pos) * np.nan_to_num(np.abs(PX[t])) * mult)) / E if E > 0 else 0
    return eq, cost, s1, gn, ctr


def stats(eq, s1, gn, cost, ctr, tv):
    i0 = int(np.argmax(s1 > 0))
    E = eq[i0:]; D = cal[i0:]
    r = E[1:] / E[:-1] - 1
    n = len(r)
    cg = 100 * ((E[-1] / E[0]) ** (252 / n) - 1)
    vol = r.std() * math.sqrt(252)
    dd = E / np.maximum.accumulate(E) - 1
    it = int(np.argmin(dd)); ip = int(np.argmax(E[:it + 1]))
    rec = next((k for k in range(it, len(E)) if E[k] >= E[ip]), None)
    uw, best = 0, 0
    for x in dd:
        uw = uw + 1 if x < 0 else 0
        best = max(best, uw)
    me = pd.Series(E, index=D).groupby(D.to_period("M")).last()
    mr = me.pct_change().dropna().values
    mr = np.r_[me.iloc[0] / E[0] - 1, mr]
    x = mr - mr.mean()
    sk = float((x ** 3).mean() / x.std() ** 3)
    c = np.r_[0, np.cumsum(np.log1p(r))]
    w = {k: 100 * (math.exp(float((c[k:] - c[:-k]).min())) - 1) for k in (1, 21, 63)}
    cm = np.r_[0, np.cumsum(np.log1p(mr))]
    wm = {k: 100 * (math.exp(float((cm[k:] - cm[:-k]).min())) - 1) for k in (12, 36, 60)}
    S = s1[i0:] * math.sqrt(252)
    line = (f"TV {tv:.2f} from {D[0].date()} CAGR {cg:+.2f}% vol {100 * vol:.2f}% Sharpe {r.mean() / r.std() * math.sqrt(252):.2f} "
            f"maxDD {100 * dd[it]:.1f}% ({D[ip].date()} to {D[it].date()}, rec {rec - it if rec else 'open'}) Calmar {cg / (-100 * dd[it]):.2f} "
            f"longest uw {best} skew {sk:+.2f} worst d/21/63 {w[1]:.1f}/{w[21]:.1f}/{w[63]:.1f} worst 12/36/60m {wm[12]:+.1f}/{wm[36]:+.1f}/{wm[60]:+.1f} "
            f"costs/yr {100 * cost / (n / 252) / E.mean():.2f}% ctr/yr {ctr / (n / 252):,.0f} corr1 mean/max {100 * S.mean():.1f}/{100 * S.max():.1f}% "
            f"notional/eq mean/max {gn[i0:].mean():.1f}/{gn[i0:].max():.1f} final {E[-1]:,.0f} min {E.min():,.0f}")
    return line, mr, str(D[0].date())


out = [f"FR research-node ESTIMATE; markets {len(TK)}; calendar {cal[0].date()} to {cal[-1].date()}; active set Jan snapshots: "
       + " | ".join(f"{cal[t].date()}:{','.join(ACT[t])}" for t in sorted(ACT) if cal[t].month == 1)]
for fam in ("M1", "B"):
    U, U1, FF = units(fam)
    for tv in TVS:
        eq, cost, s1, gn, ctr = sim(fam, U, U1, FF, tv)
        line, mr, d0 = stats(eq, s1, gn, cost, ctr, tv)
        out.append(f"{fam} {line}")
        out.append(f"MONTHS {fam} {tv:.2f} {d0} " + " ".join(f"{100 * v:.2f}" for v in mr))
FR_OUT = "\n".join(out)
print(FR_OUT[:3000])
