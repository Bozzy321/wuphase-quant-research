# Mandate 2026-11-30e section 5: contract-level reconciliation of A2-D's fill-based P&L against the continuous-series
# marks (the ~9.8M residual in results-A2D-ledger.md). Research node, QC data only, exploratory; frozen A2-D untouched.
# Input: every filled order of BD2 (project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102), read in the kernel by
# rr_orders.py. Needs wp_load.py globals (P2 Panama closes, MULT, FSYM, G).
# Exact identity used (per contract c, multiplier m, position q_c after the fills of bar D, contract close C_c):
#   fill P&L = sum_t q_c(t-1) (C_c(t) - C_c(t-1)) m  +  sum_fills dq (C_c(D) - px) m  -  fees
# The continuous marks (CONT) are the root net position Q(t-1) x Panama change x m (switching at the fill bar close, as
# in a2d_ledger.py). So fills - CONT = [contract marks - CONT] + [fill terms] - fees, split as:
#  (a) mapping: contract marks - CONT on days when every held contract is the contract the continuous series maps to
#      that day (back-adjustment and data differences between the Panama series and the held contract);
#  (b) roll: (b1) the same difference on days when a held contract is not the mapped contract (the strategy rolled on a
#      different day from the series, so a calendar spread moved between them) plus (b2) all execution terms of the
#      roll legs (tag "roll in/out");
#  non-roll fills, per fill bar of the traded contract (O, H, L = trade bar, Qs = quote open on the order's side):
#  (e1) execution timing, fill-bar leg: dq (C(D) - O) m (the position changed at the open, not at the close the marks use)
#  (c) spread at the fill: dq (O - Qs) m (traded open versus the quote side the fill used)
#  (d) modelled slippage: dq (Qs - px) m (LEAN's 1 tick on top of the quote)
#  (f) quote-quality outliers, fixed rule stated in advance: the order-side quote open lies more than 1% outside the same
#      bar's traded high-low range; for those fills (c) is moved to (f)
#  (g) remainder: fills without a usable bar (whole fill term) plus the arithmetic remainder of the identity.
#  Memo (not part of the gap, which is measured against marks that switch at the fill bar close): (e2) decision-to-fill
#  move, dq (O - C(D-1)) m, the overnight wait from the 19:00 decision to the next regular-session open; and the quoted
#  half-spread at the open, |dq| (ask open - bid open) / 2 m.
import math, traceback
exec(open("rr_orders.py").read())
ROOTS = ["NKD", "RTY", "6E", "6J", "6B", "6A", "ES", "NQ", "ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
def root_of(v):
    for r in ROOTS:
        if v.startswith(r): return r
    return None
END = pd.Timestamp("2026-10-30")
# Run configuration (default A2-D; the order cache key matches mvm.py). Micro contracts (CE runs) are mapped to their
# parent market: own multiplier for cash and contract marks, parent-equivalent quantity for the continuous marks.
RRCFG = globals().get("RRCFG", ("A2D", 40112505, "76eab85bc8554c0d0298fba1cfc7f102", 42447))
PAR_ = {"MES": "ES", "MNQ": "NQ", "M2K": "RTY", "M6E": "6E", "MJY": "6J", "M6B": "6B", "M6A": "6A", "MGC": "GC", "SIL": "SI", "MCL": "CL"}
MM_ = {"MES": 5, "MNQ": 2, "M2K": 5, "M6E": 12500, "MJY": 1250000, "M6B": 6250, "M6A": 10000, "MGC": 10, "SIL": 1000, "MCL": 100}
def own_(v):
    for r in list(PAR_) + ROOTS:
        if v.startswith(r): return r
    return None
O = load_orders(*RRCFG)
O["own"] = O.v.map(own_); O["tk"] = O.own.map(lambda r: PAR_.get(r, r)); O["m"] = O.own.map(lambda r: MM_.get(r, MULT.get(r)))
O["micro"] = O.own.isin(list(PAR_))
out = [f"run {RRCFG[0]} ({RRCFG[2]}): orders filled {len(O)}, missing pages {O.attrs.get('missing_pages')}, fees {O.fee.sum():,.2f} (fee schedule), contracts {O.sid.nunique()}, micro fills {int(O.micro.sum())}"]
# ---- grouped fills per contract, fill date, side, roll flag
O["side"] = np.sign(O.qty); O["cash"] = O.qty * O.px
F = O.groupby(["sid", "fd", "side", "roll"]).agg(tk=("tk", "first"), m=("m", "first"), dq=("qty", "sum"), cash=("cash", "sum"), fee=("fee", "sum"),
                                                dd=("dd", "first"), sym=("sym", "first")).reset_index()
F["px"] = F.cash / F.dq; F["dqe"] = F.dq * F.m / F.tk.map(MULT)
SYM = O.groupby("sid").sym.first().to_dict()
EXP = {s: pd.Timestamp(str(SYM[s].id.date)[:10]) for s in SYM}
# ---- contract histories (trade and quote bars), batched per market (kept across reruns)
HB = globals().get("HB_" + RRCFG[0], {})
def _norm(h):
    h = h.reset_index(); h["d"] = pd.to_datetime(h["time"]).dt.normalize()
    return h
for tk in ROOTS:
    sids = sorted(s for s in F[F.tk == tk].sid.unique() if s not in HB)
    if not sids: continue
    syms = [SYM[s] for s in sids]
    for i in range(0, len(syms), 40):
        part = syms[i:i + 40]
        try:
            h = _norm(qb.history(part, datetime(2009, 4, 1), datetime(2026, 11, 2), Resolution.DAILY))
        except Exception:
            continue
        for key, g in h.groupby("symbol"):
            ks = str(key)
            cols = [c for c in ("open", "high", "low", "close", "askopen", "bidopen", "askclose", "bidclose") if c in g.columns]
            HB[ks] = g.groupby("d")[cols].last()
miss_h = [s for s in SYM if s not in HB]
for s in miss_h:   # per contract retry
    try:
        h = _norm(qb.history(SYM[s], datetime(2009, 4, 1), datetime(2026, 11, 2), Resolution.DAILY))
        cols = [c for c in ("open", "high", "low", "close", "askopen", "bidopen", "askclose", "bidclose") if c in h.columns]
        HB[s] = h.groupby("d")[cols].last()
    except Exception:
        pass
globals()["HB_" + RRCFG[0]] = HB
out.append(f"contract histories {sum(s in HB for s in SYM)} of {len(SYM)} (batched miss {len(miss_h)})")
# ---- which contract the continuous series maps to each day: the RAW continuous close equals the mapped contract's own
# close, so a held contract is "on the map" on day t when its close equals the raw continuous close on t and on t-1
# (relative difference below 1e-7). (The history 'expiry' column was not usable for this: first run classified almost all
# held days as off-map, so that version's a/b1 split is withdrawn.)
RAWC = {}
for tk in ROOTS:
    try:
        h = qb.history(FSYM[tk], datetime(2009, 6, 1), datetime(2026, 11, 1), Resolution.DAILY, data_normalization_mode=DataNormalizationMode.RAW).reset_index()
    except Exception:
        f_ = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.RAW, data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
        h = qb.history(f_.symbol, datetime(2009, 6, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    h["d"] = pd.to_datetime(h["time"]).dt.normalize()
    RAWC[tk] = h.groupby("d").close.last()
# ---- contract marks, fill terms
def cser(hb):
    c = hb["close"].copy() if "close" in hb else pd.Series(dtype=float)
    if "askclose" in hb and "bidclose" in hb:
        mid = (hb["askclose"] + hb["bidclose"]) / 2
        c = c.where(c.notna() & (c > 0), mid)
    return c.dropna()
MK, HELDX = {}, {}   # MK[tk]: daily contract-level marks; HELDX[tk]: per day, all held contracts at t-1 are the mapped one
FT = []
fill_total, endval = 0.0, 0.0
for tk in ROOTS:
    mk_tk = []; held_rows = []
    for sid, f in F[F.tk == tk].groupby("sid"):
        m = f.m.iloc[0]; hb = HB.get(sid)
        if hb is None:
            hb = pd.DataFrame(columns=["close"])
        C = cser(hb)
        dq = f.groupby("fd").dq.sum()
        idx = C.index.union(dq.index); idx = idx[(idx >= dq.index.min()) & (idx <= END)]
        Cc = C.reindex(C.index.union(idx)).ffill()
        Ci = Cc.reindex(idx)
        q = dq.reindex(idx).fillna(0.0).cumsum()
        mk = (q.shift(1) * Ci.diff() * m).fillna(0.0)
        mk_tk.append(mk)
        held_rows.append(pd.DataFrame({"q": q.shift(1).fillna(0.0), "c0": Ci.values, "c1": Ci.shift(1).values}, index=idx))
        qend = q.iloc[-1] if len(q) else 0.0
        endval += qend * Ci.iloc[-1] * m if qend else 0.0
        fill_total += (-(f.dq * f.px).sum() * m)
        prevC = Cc.shift(1)
        for _, r in f.iterrows():
            D = r.fd; cD = Cc.get(D, np.nan); cp = prevC.get(D, np.nan)
            b = hb.loc[D] if D in hb.index else None
            O_ = b["open"] if b is not None and "open" in b else np.nan
            H_ = b["high"] if b is not None and "high" in b else np.nan
            L_ = b["low"] if b is not None and "low" in b else np.nan
            ao = b["askopen"] if b is not None and "askopen" in b else np.nan
            bo = b["bidopen"] if b is not None and "bidopen" in b else np.nan
            Qs = ao if r.dq > 0 else bo
            tot = r.dq * (cD - r.px) * m
            ok = all(pd.notna(x) and float(x) > 0 for x in (O_, Qs, cD))
            outl = bool(ok and np.isfinite(H_) and np.isfinite(L_) and (Qs > H_ * 1.01 or Qs < L_ * 0.99))
            FT.append(dict(tk=tk, sid=sid, d=D, roll=r.roll, dq=r.dq, fee=r.fee, tot=tot, ok=ok, outl=outl,
                           e1=r.dq * (cD - O_) * m if ok else np.nan, c=r.dq * (O_ - Qs) * m if ok else np.nan,
                           dsl=r.dq * (Qs - r.px) * m if ok else np.nan,
                           e2=r.dq * (O_ - cp) * m if ok and np.isfinite(cp) else np.nan,
                           hs=abs(r.dq) * (ao - bo) / 2 * m if ok and np.isfinite(ao) and np.isfinite(bo) else np.nan,
                           pxq=abs(r.px - Qs) if ok else np.nan))
    MK[tk] = pd.concat(mk_tk, axis=1).sum(axis=1).groupby(level=0).sum() if mk_tk else pd.Series(dtype=float)
    if not held_rows:
        HELDX[tk] = pd.Series(dtype=bool); continue
    hr = pd.concat(held_rows); hr = hr[hr.q != 0]
    rc = RAWC[tk]; rcu = rc.reindex(rc.index.union(hr.index.unique()))
    r0 = rcu.reindex(hr.index).values; r1 = rcu.shift(1).reindex(hr.index).values
    hr["onmap"] = (np.abs(hr.c0.values - r0) <= 1e-7 * np.abs(r0)) & (np.abs(hr.c1.values - r1) <= 1e-7 * np.abs(r1))
    HELDX[tk] = hr.groupby(level=0).onmap.all()
FT = pd.DataFrame(FT)
fees = O.fee.sum()
fill_pnl = fill_total + endval - fees
# ---- continuous marks with the root net position (switch at the fill bar close)
CONT, rows = {}, []
for tk in ROOTS:
    p = P2[tk]; f = F[F.tk == tk]
    Q = f.groupby("fd").dqe.sum().cumsum()
    Q = Q.groupby(level=0).last()
    pos = Q.reindex(p.index.union(Q.index)).ffill().reindex(p.index).fillna(0.0)
    CONT[tk] = (pos.shift(1) * p.diff() * MULT[tk]).fillna(0.0)
# ---- decomposition per market and day
rec = []
for tk in ROOTS:
    mk, ct = MK[tk], CONT[tk]
    idx = pd.DatetimeIndex(ct.index.union(pd.DatetimeIndex(mk.index)))
    df = pd.DataFrame({"mk": mk.reindex(idx).fillna(0.0), "ct": ct.reindex(idx).fillna(0.0)})
    onm = HELDX[tk].reindex(idx)
    df["onmap"] = onm.fillna(True).astype(bool)     # days with nothing held: both sides are zero
    df["diff"] = df.mk - df.ct
    for y, g in df.groupby(df.index.year):
        rec.append(dict(tk=tk, y=y, a=g[g.onmap]["diff"].sum(), b1=g[~g.onmap]["diff"].sum(), mk=g.mk.sum(), ct=g.ct.sum()))
R = pd.DataFrame(rec)
FT["y"] = FT.d.dt.year
nr = FT[~FT.roll & FT.ok]; rl = FT[FT.roll & FT.ok]; bad = FT[~FT.ok]
agg = []
for (tk, y), g in FT.groupby(["tk", "y"]):
    n_ = g[~g.roll & g.ok]; r_ = g[g.roll & g.ok]; b_ = g[~g.ok]
    agg.append(dict(tk=tk, y=y, b2=r_.tot.sum(), c=n_[~n_.outl].c.sum(), f=n_[n_.outl].c.sum(), d=n_.dsl.sum(), e1=n_.e1.sum(),
                    gnobar=b_.tot.sum(), fee=g.fee.sum(), e2=n_.e2.sum(), hs=n_.hs.sum(), b2_e1=r_.e1.sum(), b2_c=r_.c.sum(), b2_d=r_.dsl.sum(),
                    b2_f=r_[r_.outl].c.sum(), nfill=len(g), nout=int(n_.outl.sum() + r_.outl.sum()), nbad=len(b_)))
A = pd.DataFrame(agg)
T = R.merge(A, on=["tk", "y"], how="outer").fillna(0.0)
T["fills"] = T.mk + T.b2 + T.c + T.f + T.d + T.e1 + T.gnobar - T.fee
T["gap"] = T.fills - T.ct
ident = fill_pnl - (T.mk.sum() + FT.tot.sum() - fees)
out.append(f"fill-based P&L (cash flows + held contracts at their last close - fees) {fill_pnl:,.0f}; ledger total 5,632,455; contract marks {T.mk.sum():,.0f}; "
           f"fill terms {FT.tot.sum():,.0f}; fees {fees:,.0f}; identity remainder {ident:,.0f}")
out.append(f"continuous marks {T.ct.sum():,.0f} (a2d_ledger: +15.59M); gap fills - continuous {fill_pnl - T.ct.sum():,.0f}")
out.append(f"fills checked {len(FT)} groups; usable bars {FT.ok.mean():.1%}; |fill - quote side open| median {FT.pxq.median():.6g}; outliers (rule) {int(FT.outl.sum())}")
COLS = ["gap", "a", "b1", "b2", "c", "d", "e1", "f", "g", "fee", "e2", "hs"]
def row(lab, g):
    v = dict(gap=g.fills.sum() - g.ct.sum(), a=g.a.sum(), b1=g.b1.sum(), b2=g.b2.sum(), c=g.c.sum(), d=g.d.sum(), e1=g.e1.sum(), f=g.f.sum(),
             g=g.gnobar.sum(), fee=-g.fee.sum(), e2=g.e2.sum(), hs=-g.hs.sum())
    rem = v["gap"] - sum(v[k] for k in ("a", "b1", "b2", "c", "d", "e1", "f", "g", "fee"))
    return lab + "," + ",".join(f"{v[k] / 1e3:.0f}" for k in COLS) + f",{rem / 1e3:.0f},{int(g.nfill.sum())},{int(g.nout.sum())}"
out.append("== decomposition of fills minus continuous marks, USD k. gap = a + b1 + b2 + c + d + e1 + f + g + fee + rem; e2 and hs are memo ==")
out.append("group," + ",".join(COLS) + ",rem,fills,outliers")
out.append(row("ALL", T)); out.append(row("2010-22", T[T.y <= 2022])); out.append(row("2023-26", T[T.y >= 2023]))
out.append(f"roll legs (inside b2): e1 {T.b2_e1.sum() / 1e3:+,.0f}k c {T.b2_c.sum() / 1e3:+,.0f}k d {T.b2_d.sum() / 1e3:+,.0f}k, of which outlier fills {T.b2_f.sum() / 1e3:+,.0f}k")
out.append("== by market, all years | 2010-22 | 2023-26 ==")
for tk in ROOTS: out.append(row(tk, T[T.tk == tk]))
for tk in ROOTS: out.append(row(tk + " 10-22", T[(T.tk == tk) & (T.y <= 2022)]))
for tk in ROOTS: out.append(row(tk + " 23-26", T[(T.tk == tk) & (T.y >= 2023)]))
out.append("== by year ==")
for y in sorted(T.y.unique()): out.append(row(str(int(y)), T[T.y == y]))
# off-map days: how many, and whether the held contract was later (rolled before the series) or earlier (after it)
om = []
for tk in ROOTS:
    hx = HELDX[tk]; n_off = int((~hx).sum())
    om.append(f"{tk} {n_off}/{len(hx)}")
out.append("off-map held days per market (b1 days / held days): " + ", ".join(om))
o_ = FT[FT.outl].copy(); o_["eff"] = o_.c
out.append(f"== outlier fills (rule: order-side quote open more than 1% outside the bar's traded range): {len(o_)} of {len(FT)}; c on them {o_.eff.sum() / 1e3:+,.0f}k; by market: "
           + ", ".join(f"{k} {len(g)} {g.eff.sum() / 1e3:+,.0f}k" for k, g in o_.groupby("tk")))
out.append("outliers 10-22 " + f"{int((o_.y <= 2022).sum())} {o_[o_.y <= 2022].eff.sum() / 1e3:+,.0f}k | 23-26 {int((o_.y >= 2023).sum())} {o_[o_.y >= 2023].eff.sum() / 1e3:+,.0f}k")
for _, r in o_.reindex(o_.eff.abs().sort_values(ascending=False).index).head(10).iterrows():
    out.append(f"   {r.tk} {str(r.d.date())} {'roll' if r.roll else 'trade'} dq {r.dq:+.0f} effect {r.eff / 1e3:+,.1f}k")
RR_OUT = "\n".join(out)
print(RR_OUT)
