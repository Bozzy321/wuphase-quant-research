# ENTRY-001 core (registration.md committed at 93bf26f before any outcome). Research node, QC data only.
# Loads daily OHLC for the 20 markets (same mapping as wp_load), builds the registered series, events, per-day outcomes
# for long and short entries at the next open, matched controls (amendment 2: all eligible dates in the 252 sessions after the event, pooled) and the trend baseline. No price data leaves
# QC; only result tables are printed. Globals kept for later cells: EDAT, EPRE, EVT, CTL, BASEL.
from AlgorithmImports import *
import numpy as np, pandas as pd, math, time as _t
if "qb" not in globals():
    qb = QuantBook()
EMK = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
EGRP = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
        "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
ECLS = {t: g for g, L_ in EGRP.items() for t in L_}
EH = (1, 5, 20, 60)
ED0, ED1 = pd.Timestamp("2010-01-01"), pd.Timestamp("2026-10-30")
TYPES = ("PB", "BO", "CX", "FB", "LR", "AR")
MET = ["F1", "F5", "F20", "F60", "P1", "P5", "P20", "P60", "MFE1", "MAE1", "MFE5", "MAE5", "MFE20", "MAE20", "MFE60", "MAE60",
       "H1", "H5", "H20", "H60", "UB", "TT", "N05", "R1A", "J05"]
MI = {m: i for i, m in enumerate(MET)}

def eload(tk):
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    g = h.groupby("time")[["open", "high", "low", "close"]].last().astype(float).dropna()
    g["tend"] = pd.to_datetime(g.index)
    g.index = pd.to_datetime(g.index).normalize()
    g = g[~g.index.duplicated(keep="last")]
    tick = float(qb.securities[f.symbol].symbol_properties.minimum_price_variation)
    return dict(df=g, tick=tick, sym=f.symbol)

def onset(c):
    return c & ~np.r_[False, c[:-1]]

def refr(ev, k=10):
    out = np.zeros(len(ev), bool); last = -10 ** 9
    for i in np.flatnonzero(ev):
        if i - last >= k:
            out[i] = True; last = i
    return out

def eprep(df, tick):
    O, H, L, C = (df[c].values.astype(float) for c in ("open", "high", "low", "close")); n = len(C)
    Cs = pd.Series(C); dC = Cs.diff()
    sd = np.sqrt((dC ** 2).ewm(alpha=1 / 61, adjust=False).mean()).values
    sd = np.where(sd > 0, sd, np.nan)
    r = (dC / pd.Series(sd).shift(1)).values
    Cp = Cs.shift(1).values
    TR = np.maximum(H, np.where(np.isnan(Cp), H, Cp)) - np.minimum(L, np.where(np.isnan(Cp), L, Cp))
    TRs = pd.Series(TR)
    A20 = TRs.rolling(20).mean().values; A250 = TRs.rolling(250).mean().values
    Z20 = pd.Series(r).rolling(20).sum().values / math.sqrt(20)
    T12 = np.sign(C - Cs.shift(252).values); T60b = np.sign(Cs.shift(5).values - Cs.shift(65).values)
    rk = pd.Series(sd).rolling(252).apply(lambda x: np.mean(x < x[-1]), raw=True).values
    V = np.where(np.isnan(rk), 0, np.where(rk < 1 / 3, 1, np.where(rk < 2 / 3, 2, 3)))
    dates = df.index
    E = np.r_[O[1:], np.nan]
    valid = np.isfinite(sd) & np.isfinite(T12) & (T12 != 0) & (V > 0) & np.isfinite(E) & (dates >= ED0) & (dates <= ED1)
    cst = 3 * tick / sd; c1 = 1.5 * tick / sd
    # forward closes, rolling extremes from t+1
    Fk = {h: (np.r_[C[h:], [np.nan] * h] - E) for h in EH}
    Hs, Ls = pd.Series(H), pd.Series(L)
    hm = {h: Hs.rolling(h).max().shift(-h).values - E for h in EH}
    lm = {h: Ls.rolling(h).min().shift(-h).values - E for h in EH}
    tu = np.full(n, np.inf); td = np.full(n, np.inf)
    for k in range(1, 61):
        Hk = np.r_[H[k:], [np.nan] * k]; Lk = np.r_[L[k:], [np.nan] * k]
        cu = (Hk >= E + sd) & np.isinf(tu); tu[cu] = k
        cd = (Lk <= E - sd) & np.isinf(td); td[cd] = k
    # post-registration addition 1: -0.5 first, and +1 after -0.5 (bar strictly after the touch bar), 60 bars
    X05 = {}
    for d in (1, -1):
        tdn = np.full(n, np.inf); tup = np.full(n, np.inf); reach = np.zeros(n); touched = np.zeros(n, bool)
        for k in range(1, 61):
            Hk = np.r_[H[k:], [np.nan] * k]; Lk = np.r_[L[k:], [np.nan] * k]
            fav = (Hk >= E + sd) if d > 0 else (Lk <= E - sd)
            reach[touched & fav] = 1.0
            adv5 = (Lk <= E - 0.5 * sd) if d > 0 else (Hk >= E + 0.5 * sd)
            fav5 = (Hk >= E + 0.5 * sd) if d > 0 else (Lk <= E - 0.5 * sd)
            tdn[adv5 & np.isinf(tdn)] = k; tup[fav5 & np.isinf(tup)] = k
            touched = touched | adv5
        n05 = np.where(tdn < tup, 1.0, np.where(tup < tdn, 0.0, np.where(np.isfinite(tdn), 0.5, np.nan)))
        X05[d] = (n05, np.where(touched, reach, np.nan), reach)
    idx = np.arange(n)
    M = {}
    for d in (1, -1):
        A = np.full((n, len(MET)), np.nan)
        for h in EH:
            ok = idx + h < n
            f = d * Fk[h] / sd - cst
            A[:, MI[f"F{h}"]] = np.where(ok, f, np.nan)
            A[:, MI[f"P{h}"]] = np.where(ok & np.isfinite(f), (f > 0).astype(float), np.nan)
            mfe = (hm[h] if d > 0 else -lm[h]) / sd - c1; mae = (lm[h] if d > 0 else -hm[h]) / sd - c1
            A[:, MI[f"MFE{h}"]] = np.where(ok, mfe, np.nan); A[:, MI[f"MAE{h}"]] = np.where(ok, mae, np.nan)
        up, dn = (tu, td) if d > 0 else (td, tu)
        for h in EH:
            A[:, MI[f"H{h}"]] = np.where(idx + h < n, (up <= h).astype(float), np.nan)
        ub = np.where(up < dn, 1.0, np.where(dn < up, 0.0, np.where(np.isfinite(up), 0.5, np.nan)))
        A[:, MI["UB"]] = np.where(idx + 60 < n, ub, np.nan)
        A[:, MI["TT"]] = np.where((idx + 60 < n) & np.isfinite(up), up, np.nan)
        for j, m in enumerate(("N05", "R1A", "J05")):
            A[:, MI[m]] = np.where(idx + 60 < n, X05[d][j], np.nan)
        A[~valid] = np.nan
        M[d] = A
    # ---- events (registered definitions)
    ev = {}
    for d in (1, -1):
        c = (T12 == d) & (T60b == d) & (d * (C - Cs.shift(5).values) / sd <= -2)
        ev[("PB", d)] = refr(onset(np.nan_to_num(c, nan=0).astype(bool)))
    hi50 = Hs.rolling(50).max().shift(1).values; lo50 = Ls.rolling(50).min().shift(1).values
    bol = C > hi50; bos = C < lo50
    ev[("BO", 1)] = refr(bol); ev[("BO", -1)] = refr(bos)
    a20p = np.r_[np.nan, A20[:-1]]; a250p = np.r_[np.nan, A250[:-1]]
    cx = (a20p / a250p <= 0.75) & (TR >= 2 * a20p)
    ev[("CX", 1)] = refr(cx & (C > Cp)); ev[("CX", -1)] = refr(cx & (C < Cp))
    fs = np.zeros(n, bool); fl = np.zeros(n, bool)
    for b in np.flatnonzero(bol):
        for t in range(b + 1, min(b + 6, n)):
            if C[t] < hi50[b]:
                fs[t] = True; break
    for b in np.flatnonzero(bos):
        for t in range(b + 1, min(b + 6, n)):
            if C[t] > lo50[b]:
                fl[t] = True; break
    ev[("FB", -1)] = refr(fs); ev[("FB", 1)] = refr(fl)
    r3 = pd.Series(r).rolling(3).sum().values; tr3 = TRs.rolling(3).max().values; a20b = np.r_[[np.nan] * 3, A20[:-3]]
    for d in (1, -1):
        s_ = onset(np.nan_to_num((-d * r3 >= 3) & (tr3 >= 2 * a20b), nan=0).astype(bool))
        e_ = np.zeros(n, bool)
        for s in np.flatnonzero(s_):
            for t in range(s + 1, min(s + 6, n)):
                if d * (C[t] - C[t - 1]) > 0:
                    e_[t] = True; break
        ev[("LR", d)] = refr(e_)
    dZ = Z20 - np.r_[[np.nan] * 5, Z20[:-5]]
    ev[("AR", 1)] = refr(onset(np.nan_to_num((dZ >= 2) & (Z20 >= 1), nan=0).astype(bool)))
    ev[("AR", -1)] = refr(onset(np.nan_to_num((dZ <= -2) & (Z20 <= -1), nan=0).astype(bool)))
    for k in ev:
        ev[k] = ev[k] & valid
    return dict(n=n, dates=dates, O=O, H=H, L=L, C=C, sd=sd, cst=cst, T12=T12, V=V, valid=valid, M=M, ev=ev,
                tend=df["tend"].values, years=dates.year.values, tick=tick)

def pools(P):
    # amendment 2: pools keyed by (12m sign, vol tercile); the window restriction is applied per event in match()
    d = {}
    for t in np.flatnonzero(P["valid"]):
        d.setdefault((int(P["T12"][t]), int(P["V"][t])), []).append(t)
    return {k: np.array(v) for k, v in d.items()}

def per_of(ts):
    y = pd.DatetimeIndex(ts).year
    return np.where(y <= 2016, "10-16", np.where(y <= 2022, "17-22", "23-26"))

def exzone(evmask):
    # amendment 2: exclude event days and the 5 sessions after an event (past-only), not the sessions before one
    e = evmask.astype(int); z = np.zeros(len(e), bool)
    for k in range(6):
        z |= np.r_[[0] * k, e[:len(e) - k]].astype(bool)
    return z

def match(P, PL, ex, t, lo=6, hi=252):
    # amendment 2: ALL eligible sessions t+6 .. t+252 after the event (same market, same 12m sign and vol tercile at the
    # control date, not within 5 sessions after an event of the same type and direction); pooled with weight 1 per
    # (event, control date) pair, so each control's weight is known at its own date
    pool = PL.get((int(P["T12"][t]), int(P["V"][t])), np.array([], int))
    pool = pool[(pool >= t + lo) & (pool <= t + hi)]
    return pool[~ex[pool]] if len(pool) else pool

_t0 = _t.time()
EDAT = globals().get("EDAT", {})
for tk in EMK:
    if tk not in EDAT:
        EDAT[tk] = eload(tk)
_tl = _t.time() - _t0
EPRE = {tk: eprep(EDAT[tk]["df"], EDAT[tk]["tick"]) for tk in EMK}
rows, CTL = [], {}
for tk in EMK:
    P = EPRE[tk]; PL = pools(P)
    for (typ, d), em in P["ev"].items():
        ex = exzone(em)
        for t in np.flatnonzero(em):
            c = match(P, PL, ex, t)
            rec = dict(typ=typ, d=d, tk=tk, cls=ECLS[tk], t=int(t), date=P["dates"][t], nctl=len(c))
            ev_ = P["M"][d][t]; X = P["M"][d][c]
            cs = np.nansum(X, axis=0); cn = np.isfinite(X).sum(axis=0)
            for m in MET:
                rec["e_" + m] = ev_[MI[m]]; rec["s_" + m] = cs[MI[m]]; rec["n_" + m] = cn[MI[m]]
            CTL[len(rows)] = c
            rows.append(rec)
EVT = pd.DataFrame(rows)
EVT["per"] = per_of(EVT.date); EVT["month"] = pd.DatetimeIndex(EVT.date).to_period("M")
brows = []
for tk in EMK:
    P = EPRE[tk]
    for t in np.flatnonzero(P["valid"]):
        brows.append((tk, P["dates"][t], int(P["T12"][t])) + tuple(P["M"][int(P["T12"][t])][t]))
BASEL = pd.DataFrame(brows, columns=["tk", "date", "d"] + MET); BASEL["per"] = per_of(BASEL.date)
o = [f"loaded {len(EDAT)} markets in {_tl:.0f}s; first/last dates: " + " ".join(f"{tk}:{EDAT[tk]['df'].index[0].date()}/{EDAT[tk]['df'].index[-1].date()}/{len(EDAT[tk]['df'])}/tick{EDAT[tk]['tick']}" for tk in EMK)]
o.append(f"events {len(EVT)}; dropped (no eligible control) {int((EVT.nctl == 0).sum())}; mean eligible controls per event {EVT.nctl.mean():.1f}; baseline market-days {len(BASEL)}")
o.append("events by type/dir and period: " + "; ".join(f"{k[0]}{'+' if k[1] > 0 else '-'} {len(g)} ({'/'.join(str(int((g.per == p).sum())) for p in ('10-16', '17-22', '23-26'))})" for k, g in EVT.groupby(["typ", "d"])))
E1_CORE_OUT = "\n".join(o)
print(E1_CORE_OUT)
