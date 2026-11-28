# %% [5] POPULATIONS: broad observation (U_broad), relationship (U_rel), executable (CYP's U_trade, flagged only)
def universes(cal_f, cal, k_off):
    """CYP's full-run refresh chain (warm-up from 1997-12-03, as CYP-AS-RUN): every refresh gives U_broad (OBS-001
    classification), U_research and U_trade (CYP's exact selection). U_rel per refresh: the top REL_TOP U_broad names by
    dollar volume plus U_research and U_trade. Names: every U_broad member or CYP selection of any refresh."""
    i1999 = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    i_endf = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(cal[-1]))))
    ch = chain(cal_f, i1999 - k_off, i_endf, "refresh chain")
    syms, tk = {}, {}
    for key, sel, res in ch:
        rec = KEYREC[key]
        for o in rec["obs"]:
            syms.setdefault(o[0], SYMOF[o[0]])
            tk.setdefault(o[0], o[2])
        for r in rec["cyp"]:
            syms.setdefault(r["sid"], SYMOF[r["sid"]])
            tk.setdefault(r["sid"], r["tk"])
    sids = sorted(syms)
    col = {s: j for j, s in enumerate(sids)}
    N = len(sids)
    nR = len(ch)
    OBS = np.zeros((nR, N), bool)
    SEC = np.zeros((nR, N), np.int16)
    PRC = np.full((nR, N), np.nan, np.float32)
    DV = np.full((nR, N), np.nan, np.float32)
    RES = np.zeros((nR, N), bool)
    TRD = np.zeros((nR, N), bool)
    for k, (key, sel, res) in enumerate(ch):
        rec = KEYREC[key]
        for o in rec["obs"]:
            j = col[o[0]]
            OBS[k, j], SEC[k, j], PRC[k, j], DV[k, j] = True, o[3], o[4], o[5]
        for r in rec["cyp"]:
            j = col[r["sid"]]
            RES[k, j] = True
            if SEC[k, j] == 0:
                SEC[k, j] = r["sc"]
        TRD[k, [col[s] for s in sel]] = True
    REL = RES | TRD
    for k in range(nR):
        dv = np.where(OBS[k], np.nan_to_num(DV[k], nan=0.0), -1.0)
        top = np.argsort(-dv)[:REL_TOP]
        REL[k, top[dv[top] > 0]] = True
    dn = np.array([dnum(x) for x in cal])
    kt = np.array([dnum(k) for k, _, _ in ch])
    rk = np.searchsorted(kt, dn + 1e-9, side="right") - 1        # refresh in force during session t (keyed on or before)
    UF = dict(OBS=OBS, SEC=SEC, PRC=PRC, DV=DV, RES=RES, TRD=TRD, REL=REL)
    print(f"Names: {N:,}. Per refresh, mean U_broad {OBS.sum(1).mean():,.0f}, U_rel {REL.sum(1).mean():,.0f}, CYP U_trade "
          f"{TRD.sum(1).mean():,.0f}; U_rel ever {int(REL.any(0).sum()):,}")
    MEAS["names"] = dict(all=N, U_broad_mean=float(OBS.sum(1).mean()), U_rel_mean=float(REL.sum(1).mean()),
                         U_rel_ever=int(REL.any(0).sum()), refreshes=nR)
    return dict(sids=sids, col=col, syms=[syms[s] for s in sids], tk=[tk[s] for s in sids], UF=UF, ch_full=ch, rk_state=rk)


def load_earnings(U, cal):
    """Earnings report dates (EODHD upcoming-earnings data, as b0-B): a date counts only if a listing dated 0 to 3 days
    before it still shows it (a date announced and later moved does not count). Window: report date - 1 to + 2
    sessions; a window is usable at t only once it has ended (window end <= t). Returns a sessions x names array of the
    window's end session (-1 outside windows) and the coverage."""
    T, N = len(cal), len(U["sids"])
    EW = np.full((T, N), -1, np.int16)                # for each window day: the session its window ends (-1: none)
    try:
        sym = qb.add_data(EODHDUpcomingEarnings, "earnings").symbol
    except Exception as ex:
        print(f"   earnings data not available here ({type(ex).__name__}: {str(ex)[:100]}): earnings windows not measured")
        return EW, dict(status="not available", names_with_reports=0)
    raw = []
    for q in pd.period_range(DATA_START, DATA_END, freq="Q"):
        try:
            h = qb.history(EODHDUpcomingEarnings, sym, q.start_time.to_pydatetime(), (q.end_time + pd.Timedelta(days=1)).to_pydatetime())
        except Exception:
            continue
        if h is None or not len(h):
            continue
        h = h.reset_index()
        cols = {c.lower(): c for c in h.columns}
        if "reportdate" not in cols or "symbol" not in cols:
            continue
        rd = pd.to_datetime(h[cols["reportdate"]], errors="coerce")
        ft = pd.to_datetime(h[cols["time"]], errors="coerce") if "time" in cols else pd.Series(pd.NaT, index=h.index)
        try:
            rd = rd.dt.tz_localize(None)
        except Exception:
            pass
        try:
            ft = ft.dt.tz_localize(None)
        except Exception:
            pass
        raw.append(pd.DataFrame(dict(sid=[str(getattr(s, "id", getattr(s, "ID", s))) for s in h[cols["symbol"]]],
                                     rd=rd.dt.normalize(), ft=ft.dt.normalize())))
    if not raw:
        print("   earnings data returned nothing: earnings windows not measured")
        return EW, dict(status="none returned", names_with_reports=0)
    R = pd.concat(raw)
    R = R[R["rd"].notna()]
    if R["ft"].notna().any():                         # a listing without its own date cannot be checked: dropped
        R = R[R["ft"].notna() & ((R["rd"] - R["ft"]).dt.days.between(0, 3))]
    R = R.drop_duplicates(["sid", "rd"])
    cv = cal.values
    n_hit = 0
    names = set()
    for s, d in zip(R["sid"], R["rd"]):
        j = U["col"].get(s)
        if j is None:
            continue
        i = int(np.searchsorted(cv, np.datetime64(d), side="left"))
        if i <= 0 or i >= T:
            continue
        a_, b_ = max(i - 1, 0), min(i + 3, T)
        EW[a_:b_, j] = np.maximum(EW[a_:b_, j], min(i + 2, T - 1))
        n_hit += 1
        names.add(j)
    cov = dict(status="ok", reports=int(n_hit), names_with_reports=len(names), share_of_names=len(names) / max(N, 1))
    print(f"   earnings report dates matched: {n_hit:,} reports on {len(names):,} of {N:,} names")
    return EW, cov
