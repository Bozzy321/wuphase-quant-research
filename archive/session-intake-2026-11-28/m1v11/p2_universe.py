# %% [5] POPULATIONS: broad observation (U_broad), relationship (U_rel), executable (CYP's U_trade, flagged only)
def universes(cal_f, cal, k_off):
    """CYP's full-run refresh chain (warm-up from 1997-12-03, as CYP-AS-RUN): every refresh gives U_broad (OBS-001
    classification), U_research and U_trade (CYP's exact selection). U_rel per refresh: the top REL_TOP U_broad names by
    dollar volume plus U_research and U_trade. Names: every U_broad member or CYP selection of any refresh."""
    i1999 = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    i_endf = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(cal[-1]))))
    ch_all = chain(cal_f, i1999 - k_off, i_endf, "refresh chain")
    ch = [c for c in ch_all if OBS_KEEP[0] <= c[0] <= OBS_KEEP[1]]      # v1.1: the refreshes of this period's data window
    syms, tk = {}, {}
    TKH = defaultdict(list)                     # v1.1: every ticker each security id carried in QC's snapshots, by date
    for key, sel, res in ch:
        rec = KEYREC[key]
        seen = {}
        for o in rec["obs"]:
            syms.setdefault(o[0], SYMOF[o[0]])
            tk.setdefault(o[0], o[2])
            seen[o[0]] = o[2]
        for r in rec["cyp"]:
            syms.setdefault(r["sid"], SYMOF[r["sid"]])
            tk.setdefault(r["sid"], r["tk"])
            seen.setdefault(r["sid"], r["tk"])
        for s_, t_ in seen.items():
            if not TKH[s_] or TKH[s_][-1][1] != t_:
                TKH[s_].append((key, t_))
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
    return dict(sids=sids, col=col, syms=[syms[s] for s in sids], tk=[tk[s] for s in sids], UF=UF, ch_full=ch, rk_state=rk,
                TKH={s: TKH[s] for s in sids}, keys=[k for k, _, _ in ch])


def tk_at(U, j, date):
    """the ticker security j carried in QC's snapshots on the last refresh on or before `date` (point in time)"""
    h = U["TKH"].get(U["sids"][j]) or []
    d = pd.Timestamp(date)
    out = h[0][1] if h else U["tk"][j]
    for k, t_ in h:
        if k <= d + pd.Timedelta(days=1):
            out = t_
    return out


def tk_label(U, j, date):
    """ticker at the date, full security id, and the other tickers the id carried in the period"""
    h = U["TKH"].get(U["sids"][j]) or []
    others = sorted({t_ for _, t_ in h} - {tk_at(U, j, date)})
    return f"{tk_at(U, j, date)} [id {U['sids'][j]}" + (f"; also traded as {', '.join(others)}" if others else "") + "]"


def id_audit(U, A, cal):
    """K1: security identity. (a) tickers per id over the period (ticker changes), (b) one ticker on two ids at the same
    refresh (a true conflict), (c) one ticker on different ids at different times (reuse), (d) the id's own embedded
    ticker against the snapshot ticker, (e) the shared identifier suffix, (f) bar join, (g) every name's raw bar close
    against the raw price in QC's snapshot at each refresh (the snapshot's Price is the previous session's close).
    Returns the columns whose identity is doubtful (more than ID_BAD_SHARE of their comparisons differ by > ID_TOL)."""
    banner("K1  SECURITY IDENTITY: ids, tickers and bars reconciled against QC's own snapshot objects")
    sids, TKH = U["sids"], U["TKH"]
    N = len(sids)
    multi = [s for s in sids if len({t for _, t in TKH.get(s, [])}) > 1]
    print(f"{N:,} security ids. Ids that carried more than one ticker in the period (ticker changes, same security): {len(multi):,}")
    for s in multi[:8]:
        print("   " + s + ": " + " -> ".join(f"{t} (from {k.date()})" for k, t in TKH[s]))
    conflict, by_tk = Counter(), defaultdict(set)
    for key, sel, res in U["ch_full"]:
        rec = KEYREC[key]
        cnt = defaultdict(set)
        for o in rec["obs"]:
            cnt[o[2]].add(o[0])
            by_tk[o[2]].add(o[0])
        for t_, ss in cnt.items():
            if len(ss) > 1:
                conflict[(t_, tuple(sorted(ss)))] += 1
    print(f"One ticker on two or more ids at the same refresh (a true identity conflict): {len(conflict):,}"
          + ("" if not conflict else ": " + "; ".join(f"{t} on {', '.join(ss)} ({n} refreshes)" for (t, ss), n in list(conflict.items())[:6])))
    reuse = {t: ss for t, ss in by_tk.items() if len(ss) > 1}
    print(f"Tickers used by different ids at different times in the period (reuse; the id keeps them apart): {len(reuse):,}"
          + ("" if not reuse else ", e.g. " + "; ".join(f"{t}: {', '.join(sorted(ss))}" for t, ss in list(reuse.items())[:5])))
    emb = [s for s in sids if " " in s and s.split(" ")[0] != U["tk"][U["col"][s]]]
    print(f"Ids whose embedded ticker (the ticker on the security's first QC date) differs from its first ticker in this "
          f"period: {len(emb):,} (expected for renamed companies)")
    suf = Counter(s.split(" ")[-1] for s in sids if " " in s)
    top = suf.most_common(1)
    if top:
        print(f"Identifier suffixes: {len(suf):,} distinct among {N:,} ids; the most common, {top[0][0]}, is shared by {top[0][1]:,} ids. "
              "QC's identifier is ticker + suffix, and the suffix encodes the security's first date and market, so every "
              "equity whose QC history starts on the same date shares it. The suffix alone is not an identity; the full "
              "id string is, and every join in this file uses the full string.")
    j = MEAS.get("data_gaps", {}).get("join", {})
    print(f"Bar join: {j}. 'id' and 'id string' are joins on the full security id; 'unique ticker' is a fallback used only "
          "when QC returned no id and one requested security carried that ticker; collisions are dropped, never merged.")
    # (g) raw price check
    UF, rk = U["UF"], U["rk_state"]
    kd = np.array([dnum(k) for k in U["keys"]])
    sess = np.searchsorted(cal.values, np.array([np.datetime64(k - pd.Timedelta(days=1)) for k in U["keys"]]), side="right") - 1
    n_cmp = np.zeros(N)
    n_bad = np.zeros(N)
    worst = []
    for k in range(len(U["keys"])):
        t = sess[k]
        if t < 0 or t >= len(cal):
            continue
        p_snap = UF["PRC"][k].astype(float)
        p_bar = A["CR"][t].astype(float)
        ok = UF["OBS"][k] & np.isfinite(p_snap) & (p_snap > 0) & np.isfinite(p_bar) & (p_bar > 0)
        with np.errstate(all="ignore"):
            d = np.abs(np.log(p_bar / p_snap))
        n_cmp[ok] += 1
        bad = ok & (d > ID_TOL)
        n_bad[bad] += 1
    share = np.where(n_cmp > 0, n_bad / np.maximum(n_cmp, 1), np.nan)
    doubt = np.nonzero((n_cmp >= 4) & (share > ID_BAD_SHARE))[0]
    tot_c, tot_b = int(n_cmp.sum()), int(n_bad.sum())
    print(f"Raw bar close against QC's snapshot raw price at each refresh: {tot_c:,} comparisons on {int((n_cmp > 0).sum()):,} names; "
          f"{tot_b:,} differ by more than {ID_TOL:.0%} ({tot_b / max(tot_c, 1):.3%}). Names where more than {ID_BAD_SHARE:.0%} of the "
          f"comparisons differ (identity doubtful, excluded from the v1.1 study population and from peer pools): {len(doubt):,}"
          + ("" if not len(doubt) else ": " + ", ".join(f"{U['tk'][j_]} [{sids[j_]}] {share[j_]:.0%} of {int(n_cmp[j_])}" for j_ in doubt[:10])))
    no_raw = int(((n_cmp == 0) & UF["OBS"].any(0)).sum())
    print(f"U_broad names with no comparison possible (no raw bar on the refresh sessions): {no_raw:,}")
    MEAS["identity"] = dict(ids=N, multi_ticker=len(multi), conflicts=len(conflict), reuse=len(reuse), compared=tot_c,
                            differing=tot_b, doubtful=int(len(doubt)), join=j)
    return doubt



def load_earnings(U, cal):
    """Earnings report dates (EODHD upcoming-earnings data, as b0-B): a date counts only if a listing dated 0 to 3 days
    before it still shows it (a date announced and later moved does not count). Window: report date - 1 to + 2
    sessions; a window is usable at t only once it has ended (window end <= t). Returns a sessions x names array of the
    window's end session (-1 outside windows), the coverage array (v1.1: the last session on or before t at which the
    vendor listed any upcoming report for the name, -1 never; a name is covered at t when that session is within
    COV_SESSIONS) and the coverage summary."""
    T, N = len(cal), len(U["sids"])
    EW = np.full((T, N), -1, np.int16)                # for each window day: the session its window ends (-1: none)
    EL = np.full((T, N), -1, np.int16)                # v1.1: last vendor sighting session up to t (-1: none yet)
    try:
        sym = qb.add_data(EODHDUpcomingEarnings, "earnings").symbol
    except Exception as ex:
        print(f"   earnings data not available here ({type(ex).__name__}: {str(ex)[:100]}): earnings windows not measured")
        return EW, EL, dict(status="not available", names_with_reports=0)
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
        return EW, EL, dict(status="none returned", names_with_reports=0)
    R = pd.concat(raw)
    cv = cal.values
    # v1.1 coverage: every vendor listing (before the moved-date filter) is a sighting on the day it was known
    seen = R["ft"].where(R["ft"].notna(), R["rd"])
    n_sight = 0
    for s, d in zip(R["sid"], seen):
        j = U["col"].get(s)
        if j is None or pd.isna(d):
            continue
        i = int(np.searchsorted(cv, np.datetime64(d), side="left"))
        if 0 <= i < T:
            EL[i, j] = i
            n_sight += 1
    EL = pd.DataFrame(np.where(EL >= 0, EL, np.nan)).ffill().fillna(-1).to_numpy().astype(np.int16)
    R = R[R["rd"].notna()]
    if R["ft"].notna().any():                         # a listing without its own date cannot be checked: dropped
        R = R[R["ft"].notna() & ((R["rd"] - R["ft"]).dt.days.between(0, 3))]
    R = R.drop_duplicates(["sid", "rd"])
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
    cov = dict(status="ok", reports=int(n_hit), names_with_reports=len(names), share_of_names=len(names) / max(N, 1),
               vendor_sightings=int(n_sight), names_ever_listed=int((EL[-1] >= 0).sum()))
    print(f"   earnings report dates matched: {n_hit:,} reports on {len(names):,} of {N:,} names; vendor listings (coverage) on "
          f"{cov['names_ever_listed']:,} names")
    return EW, EL, cov
