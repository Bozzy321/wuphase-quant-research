# Mandate 2026-12-01 section 4: contract economics. Measurement, not optimisation: one pre-stated rule set, evaluated
# once, no roll-date search. Research node, QC data only. Needs wp_load.py globals (P2, MULT, FSYM, SD) and mvm.py's LED
# (position paths of A2D and M1, parent-equivalent contracts) and ORD (order lists, for the actual roll dates).
# Point-in-time chains: on each month-end sample date the QC future chain provider lists the contracts trading then; the
# three nearest expiries of every snapshot (plus every contract A2-D or M1 actually rolled between) form the contract set,
# each with its own daily trade close, volume, open interest and closing bid/ask. Expiry = the contract's security
# identifier date. Day by day, the "front" is the nearest-expiry contract with a close that day and expiry after it, the
# "next" the second nearest.
# (a) term structure: annualised roll yield = ln(front / next) / ((T_next - T_front) / 365.25), month-end samples,
#     positive = backwardation (a long earns it as the contract converges); 2010-22 and 2023-26 separately.
# (b) liquidity: open-interest and volume share of the front, quoted spread at the close in ticks (front, next), monthly;
#     and at the actual rolls of A2-D and M1 (orders tagged "roll out"/"roll in"): the new contract's OI share on the day
#     before the roll fill and calendar days from the roll to the old contract's expiry.
# (d) contract-selection rules, fixed before running, evaluated once on the SAME daily position paths (A2-D, M1):
#     LTD = hold the front to its last trade date (what the theoretical LAST_TRADING_DAY continuous series does);
#     OI  = hold whichever of front and next had the larger open interest at the previous close;
#     M30 = hold the front until its expiry is within 30 calendar days, then the next (a round, pre-delivery roll).
#     Daily P&L = previous position x the held contract's own close-to-close change x multiplier (choice made at the
#     previous close). Switch cost per contract = half the closing quoted spread of each leg + 1 tick per leg + 2 fees
#     (2.47, ES NQ RTY 2.15), from the switch day's previous close quotes. Position changes are common to all rules and
#     are not charged here. Physically delivered markets cannot in practice be held to the last trade date (LTD is a
#     reference, not an implementable choice for them).
import math
PAR_ = {"MES": "ES", "MNQ": "NQ", "M2K": "RTY", "M6E": "6E", "MJY": "6J", "M6B": "6B", "M6A": "6A", "MGC": "GC", "SIL": "SI", "MCL": "CL"}
ROOTS = ["NKD", "RTY", "6E", "6J", "6B", "6A", "ES", "NQ", "ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
MKTS = ROOTS + list(PAR_)
CAN, TICK = {}, {}
for tk in MKTS:
    if tk in FSYM: s_ = FSYM[tk]
    else: s_ = qb.add_future(tk, Resolution.DAILY).symbol
    CAN[tk] = s_
    try: TICK[tk] = float(qb.securities[s_].symbol_properties.minimum_price_variation)
    except Exception: TICK[tk] = np.nan
ME = P2["ES"].loc["2010-06-01":"2026-10-30"]
ME = ME.groupby([ME.index.year, ME.index.month]).tail(1).index
def chain(s_, d):
    try:
        return list(qb.future_chain_provider.get_future_contract_list(s_, d.to_pydatetime()))
    except Exception:
        return []
CS = {tk: {} for tk in MKTS}; nchain = {tk: 0 for tk in MKTS}
for tk in MKTS:
    for d in ME:
        L_ = sorted(chain(CAN[tk], d), key=lambda x: x.id.date)
        L_ = [x for x in L_ if pd.Timestamp(str(x.id.date)[:10]) > d][:3]
        nchain[tk] += len(L_) > 0
        for x in L_: CS[tk][str(x.id)] = x
# add the contracts actually rolled between
ROLLS = []
for key in ("A2D", "M1"):
    if key not in ORD: continue
    O_ = ORD[key]; R_ = O_[O_.roll].copy()
    R_["own"] = R_.v.map(lambda v: next((r for r in list(PAR_) + ROOTS if v.startswith(r)), None))
    for (sub, own), g in R_.groupby(["submit", "own"]):
        outs = g[g.tag.str.startswith("roll out")]; ins = g[g.tag.str.startswith("roll in")]
        if len(outs) == 0 or len(ins) == 0: continue
        o, i = outs.iloc[0], ins.iloc[0]
        CS[own][o.sid] = o.sym; CS[own][i.sid] = i.sym
        ROLLS.append(dict(key=key, tk=own, d=o.fd, so=o.sid, si=i.sid, eo=pd.Timestamp(str(o.sym.id.date)[:10])))
ROLLS = pd.DataFrame(ROLLS)
COLS_ = ("close", "volume", "openinterest", "askclose", "bidclose")
PAN = {} if not globals().get("PAN_KEEP") else PAN_KEEP
for tk in [t for t in MKTS if t not in PAN]:
    syms = list(CS[tk].values()); frames = {c: {} for c in COLS_}
    for i in range(0, len(syms), 40):
        try:
            h = qb.history(syms[i:i + 40], datetime(2009, 10, 1), datetime(2026, 11, 2), Resolution.DAILY).reset_index()
        except Exception:
            continue
        h["d"] = pd.to_datetime(h["time"]).dt.normalize()
        for key_, g in h.groupby("symbol"):
            gg = g.groupby("d").last()
            for c in COLS_:
                if c in gg: frames[c][str(key_)] = gg[c]
    PAN[tk] = {c: pd.DataFrame(v) for c, v in frames.items()}
# open interest is a separate QC data type: request it explicitly
for tk in MKTS:
    if not PAN[tk]["openinterest"].empty: continue
    syms = list(CS[tk].values()); oi = {}
    for i in range(0, len(syms), 40):
        try:
            h = qb.history(OpenInterest, syms[i:i + 40], datetime(2009, 10, 1), datetime(2026, 11, 2), Resolution.DAILY).reset_index()
        except Exception:
            continue
        if "openinterest" not in h.columns and "value" in h.columns: h["openinterest"] = h["value"]
        if "openinterest" not in h.columns: continue
        h["d"] = pd.to_datetime(h["time"]).dt.normalize()
        for key_, g in h.groupby("symbol"): oi[str(key_)] = g.groupby("d").openinterest.last()
    PAN[tk]["openinterest"] = pd.DataFrame(oi)
PAN_KEEP = PAN
EXPS = {tk: {sid: pd.Timestamp(str(x.id.date)[:10]) for sid, x in CS[tk].items()} for tk in MKTS}
def fn_panel(tk):
    C = PAN[tk]["close"]
    if C.empty: return None
    C = C.where(C > 0)
    sids = sorted(C.columns, key=lambda s: EXPS[tk].get(s, pd.Timestamp("2100-01-01")))
    C = C[sids]; ex = np.array([EXPS[tk].get(s, pd.Timestamp("2100-01-01")).value for s in sids])
    vals = C.values; days = C.index.values.astype("datetime64[ns]").astype(np.int64)
    f0 = np.full(len(C), -1); f1 = np.full(len(C), -1)
    for r in range(len(C)):
        ok = np.where(np.isfinite(vals[r]) & (ex > days[r]))[0]
        if len(ok): f0[r] = ok[0]
        if len(ok) > 1: f1[r] = ok[1]
    return C, sids, ex, f0, f1
out = ["chain snapshots with contracts (of %d month ends): " % len(ME) + ", ".join(f"{tk} {nchain[tk]}" for tk in MKTS),
       "contracts per market: " + ", ".join(f"{tk} {len(CS[tk])}" for tk in MKTS)]
out.append("== (a) roll yield %/yr (median, mean, share backwardated) and (b) liquidity at month ends: front OI share, front volume share, spread ticks front/next (medians) ==")
out.append("market,ry_med_10_22,ry_mean_10_22,back_10_22,ry_med_23_26,ry_mean_23_26,back_23_26,oi_front,vol_front,spr_front,spr_next,months")
PANELS = {}
for tk in MKTS:
    P = fn_panel(tk); PANELS[tk] = P
    if P is None: out.append(f"{tk},no data"); continue
    C, sids, ex, f0, f1 = P
    OI = PAN[tk]["openinterest"].reindex(index=C.index, columns=sids); VO = PAN[tk]["volume"].reindex(index=C.index, columns=sids)
    AS = PAN[tk]["askclose"].reindex(index=C.index, columns=sids); BI = PAN[tk]["bidclose"].reindex(index=C.index, columns=sids)
    rows = []
    for d in ME:
        if d not in C.index: continue
        r = C.index.get_loc(d); a, b = f0[r], f1[r]
        if a < 0 or b < 0: continue
        pf, pn = C.iat[r, a], C.iat[r, b]; dt = (ex[b] - ex[a]) / 8.64e13 / 365.25
        ry = math.log(pf / pn) / dt if pf > 0 and pn > 0 and dt > 0 else np.nan
        oif, oin = OI.iat[r, a], OI.iat[r, b]; vf, vn = VO.iat[r, a], VO.iat[r, b]
        sf = (AS.iat[r, a] - BI.iat[r, a]) / TICK[tk] if TICK[tk] == TICK[tk] else np.nan
        sn = (AS.iat[r, b] - BI.iat[r, b]) / TICK[tk] if TICK[tk] == TICK[tk] else np.nan
        rows.append(dict(d=d, ry=ry, oi=oif / (oif + oin) if (oif + oin) > 0 else np.nan, vo=vf / (vf + vn) if (vf + vn) > 0 else np.nan, sf=sf, sn=sn))
    X = pd.DataFrame(rows)
    if X.empty: out.append(f"{tk},no pairs"); continue
    a_, b_ = X[X.d < "2023-01-01"], X[X.d >= "2023-01-01"]
    out.append(f"{tk},{a_.ry.median() * 100:.2f},{a_.ry.mean() * 100:.2f},{(a_.ry > 0).mean():.0%},{b_.ry.median() * 100:.2f},{b_.ry.mean() * 100:.2f},{(b_.ry > 0).mean():.0%},"
               f"{X.oi.median():.2f},{X.vo.median():.2f},{X.sf.median():.1f},{X.sn.median():.1f},{len(X)}")
out.append("== (b) actual rolls: n, median new-contract OI share the day before, median days from roll to old expiry, median old/new spread ticks ==")
for key in ("A2D", "M1"):
    R_ = ROLLS[ROLLS.key == key] if len(ROLLS) else ROLLS
    parts = []
    for tk, g in R_.groupby("tk"):
        sh, dd_, so_, sn_ = [], [], [], []
        OI = PAN[tk]["openinterest"]; AS = PAN[tk]["askclose"]; BI = PAN[tk]["bidclose"]
        for _, r in g.iterrows():
            if OI.empty or r.so not in OI or r.si not in OI: continue
            prev = OI.index[OI.index < r.d]
            if len(prev) == 0: continue
            p = prev[-1]; oo, oi_ = OI.at[p, r.so], OI.at[p, r.si]
            if oo == oo and oi_ == oi_ and oo + oi_ > 0: sh.append(oi_ / (oo + oi_))
            dd_.append((r.eo - r.d).days)
            if r.so in AS and r.si in AS and p in AS.index:
                so_.append((AS.at[p, r.so] - BI.at[p, r.so]) / TICK[tk]); sn_.append((AS.at[p, r.si] - BI.at[p, r.si]) / TICK[tk])
        parts.append(f"{tk} n{len(g)} oi_new {np.nanmedian(sh) if sh else np.nan:.2f} days {np.median(dd_) if dd_ else np.nan:.0f} spr {np.nanmedian(so_) if so_ else np.nan:.1f}/{np.nanmedian(sn_) if sn_ else np.nan:.1f}")
    out.append(f"{key}: " + "; ".join(parts))
# ---- (d) rules on the same position paths
FEE = {"ES": 2.15, "NQ": 2.15, "RTY": 2.15}
def rule_pnl(tk, Q, rule):
    P = PANELS.get(tk)
    if P is None: return None
    C, sids, ex, f0, f1 = P
    OI = PAN[tk]["openinterest"].reindex(index=C.index, columns=sids).values
    AS = PAN[tk]["askclose"].reindex(index=C.index, columns=sids).values; BI = PAN[tk]["bidclose"].reindex(index=C.index, columns=sids).values
    days = C.index; vals = C.values; dv = days.values.astype("datetime64[ns]").astype(np.int64)
    q = Q.reindex(days.union(Q.index)).ffill().reindex(days).fillna(0.0).values
    m = MULT[tk]; tick = TICK[tk]; fee = FEE.get(tk, 2.47)
    pnl = np.zeros(len(days)); cost = np.zeros(len(days)); held = -1; nsw = 0
    for r in range(1, len(days)):
        a, b = f0[r - 1], f1[r - 1]
        if a < 0: held = -1; continue
        if rule == "LTD": k = a
        elif rule == "OI":
            k = a
            if b >= 0 and np.isfinite(OI[r - 1, b]) and np.isfinite(OI[r - 1, a]) and OI[r - 1, b] > OI[r - 1, a]: k = b
        else:
            k = b if (b >= 0 and (ex[a] - dv[r - 1]) / 8.64e13 <= 30) else a
        if held >= 0 and k != held and q[r - 1] != 0:
            so = AS[r - 1, held] - BI[r - 1, held]; sn = AS[r - 1, k] - BI[r - 1, k]
            so = so if np.isfinite(so) and so > 0 else tick; sn = sn if np.isfinite(sn) and sn > 0 else tick
            cost[r] = abs(q[r - 1]) * ((so + sn) / 2 + 2 * tick) * m + 2 * fee * abs(q[r - 1]); nsw += 1
        held = k
        p1, p0 = vals[r, k], vals[r - 1, k]
        if np.isfinite(p1) and np.isfinite(p0): pnl[r] = q[r - 1] * (p1 - p0) * m
    return pd.DataFrame({"pnl": pnl, "cost": cost}, index=days), nsw
out.append("== (d) same daily positions, instrument choice only (USD k): LTD / OI / M30 gross marks, switch costs, net, switches; Panama continuous marks for reference ==")
out.append("run,market,period,cont,LTD_g,LTD_c,OI_g,OI_c,M30_g,M30_c,LTD_n,OI_n,M30_n,sw_LTD,sw_OI,sw_M30")
SUMS = {}
for key in ("A2D", "M1"):
    if key not in LED: continue
    L = LED[key]; tot = {}
    for tk in ROOTS:
        Q = L["POSD"][tk]
        if (Q != 0).sum() == 0: continue
        res = {r_: rule_pnl(tk, Q, r_) for r_ in ("LTD", "OI", "M30")}
        if any(v is None for v in res.values()): continue
        cont = L["DPNL"][tk]
        for per, sl in (("10-22", slice("2010-06-01", "2022-12-31")), ("23-26", slice("2023-01-01", "2026-10-30"))):
            v = [cont.loc[sl].sum()] + [x for r_ in ("LTD", "OI", "M30") for x in (res[r_][0].pnl.loc[sl].sum(), -res[r_][0].cost.loc[sl].sum())]
            net = [v[1] + v[2], v[3] + v[4], v[5] + v[6]]
            out.append(f"{key},{tk},{per}," + ",".join(f"{x / 1e3:.0f}" for x in v + net) + "," + ",".join(str(res[r_][1]) for r_ in ("LTD", "OI", "M30")))
            t_ = tot.setdefault(per, np.zeros(10)); t_ += np.array(v + net)
    for per, t_ in tot.items():
        out.append(f"{key},ALL,{per}," + ",".join(f"{x / 1e3:.0f}" for x in t_))
CE_OUT = "\n".join(out)
print(CE_OUT)
