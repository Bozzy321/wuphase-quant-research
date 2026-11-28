# %% [5] UNIVERSES: one pass over the universe snapshots; U_obs, U_research, U_trade (two CYP refresh chains), U_rel
KEYREC = globals().get("KEYREC") or {}   # snapshot records survive a re-run in the same notebook session (QC data only)
SYMOF = globals().get("SYMOF") or {}     # sid -> the first Symbol seen (QC returns a new Symbol object in every snapshot)


def u_obs_flag(f):
    """OBS-001's U_broad: classified common primary shares (not depositary receipts) on NYSE, Nasdaq, NYSE American"""
    if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
        return False
    sr = _a(f, "SecurityReference", "security_reference")
    if sr is None:
        return False
    if _a(sr, "IsEtf", "is_etf", None) is True:
        return False
    st = _a(sr, "SecurityType", "security_type", None)
    if st is not None and str(st) != "ST00000001":
        return False
    if _a(sr, "IsPrimaryShare", "is_primary_share", None) is False:
        return False
    if _a(sr, "IsDepositaryReceipt", "is_depositary_receipt", None) is True:
        return False
    return _a(sr, "ExchangeId", "exchange_id", None) in ALLOWED_EXCH


def key_record(key):
    """Everything kept from one snapshot key: U_obs members (sid, Symbol, ticker, sector, raw price, dollar volume),
    the records passing CYP's filters (for its selection) and the counts. None if QC has no such key."""
    if key in KEYREC:
        return KEYREC[key]
    funds = snapshot(key)
    if funds is None:
        KEYREC[key] = None
        return None
    obs = []
    for f in funds:
        if not u_obs_flag(f):
            continue
        sym = _a(f, "Symbol", "symbol")
        ac = _a(f, "AssetClassification", "asset_classification")
        sid = _sys.intern(str(_a(sym, "ID", "id")))
        SYMOF.setdefault(sid, sym)
        obs.append((sid, None, str(_a(sym, "Value", "value")),
                    int(_a(ac, "MorningstarSectorCode", "morningstar_sector_code", 0) or 0),
                    float(_a(f, "Price", "price", 0) or 0), float(_a(f, "DollarVolume", "dollar_volume", 0) or 0)))
    recs, raw, blk = cyp_extract(funds)
    for r in recs:
        SYMOF.setdefault(_sys.intern(r["sid"]), r["sym"])
    rec = dict(obs=obs, cyp=[dict(sid=_sys.intern(r["sid"]), tk=r["tk"], dv=r["dv"], cid=r["cid"], sc=r["sc"])
                             for r in recs], raw=raw)
    KEYREC[key] = rec
    return rec


def chain(cal_f, i_w0, i_end, label):
    """CYP's refreshes for a run whose warm-up starts at session i_w0 of the full calendar (b0-C rule: a universe call
    after every session from the warm-up start; a call refreshes once 7 days have passed since the last refresh; a due
    call without a snapshot is not a refresh). Returns a list of (key date, selected sids, research sids), and the
    min_viable fallback count."""
    out, nxt, last_sel, fb, missing = [], None, [], 0, 0
    t0 = _time.time()
    for i in range(i_w0 + 1, i_end + 1):
        key = cal_f[i - 1] + pd.Timedelta(days=1)
        if nxt is not None and key < nxt:
            continue
        rec = key_record(key)
        if rec is None:
            missing += 1
            continue
        sel = [r["sid"] for r in cyp_select(rec["cyp"])]
        if len(sel) < P["min_viable"] and len(last_sel) >= P["min_viable"]:
            sel, fb = list(last_sel), fb + 1
        elif len(sel) >= P["min_viable"]:
            last_sel = sel
        out.append((key, sel, [r["sid"] for r in rec["cyp"]]))
        nxt = key + pd.Timedelta(days=P["universe_refresh_days"])
        if len(out) % 50 == 0:
            print(f"   {label}: {len(out)} refreshes to {key.date()} ({_time.time() - t0:.0f}s)")
    print(f"   {label}: {len(out)} refreshes {out[0][0].date() if out else '-'} to {out[-1][0].date() if out else '-'}; "
          f"due calls without a snapshot {missing}; min_viable fallbacks {fb}")
    return out


def universes(cal_f, cal, k_off):
    """Two chains: the full run's (warm-up from 1997-12-03, the CYP-AS-RUN universe; used for U_obs, sectors and the
    reference cohort) and the 2003 run's (warm-up k_off sessions before 2003-01-02; the universe the pilot backtests
    trade). Names: every U_obs member of any 1999-chain refresh, plus every name either chain selects."""
    i1999 = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    i_endf = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(cal[-1]))))
    ch_full = chain(cal_f, i1999 - k_off, i_endf, "full-run chain")
    i_p = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(f"{PILOT_YEAR}-01-01"))))
    i_pe = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(f"{PILOT_YEAR}-12-31")), side="right")) - 1
    ch_p = chain(cal_f, i_p - k_off, i_pe, f"{PILOT_YEAR} run chain")
    syms, tk = {}, {}
    for key, sel, res in ch_full + ch_p:
        rec = KEYREC[key]
        for o in rec["obs"]:
            syms.setdefault(o[0], SYMOF[o[0]])
            tk.setdefault(o[0], o[2])
        for r in rec["cyp"]:
            syms.setdefault(r["sid"], SYMOF[r["sid"]])
            tk.setdefault(r["sid"], r["tk"])
    sids = sorted(syms)
    col = {s: j for j, s in enumerate(sids)}
    N, T = len(sids), len(cal)
    dn = np.array([dnum(x) for x in cal])

    def in_force(ch, shift_days):
        """index of the refresh in force for each research session: key <= session date + shift_days"""
        kt = np.array([dnum(k) for k, _, _ in ch])
        return np.searchsorted(kt, dn + shift_days + 1e-9, side="right") - 1
    # per refresh of the full chain: U_obs flag, sector, raw price, dollar volume, U_research, U_trade
    def tables(ch):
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
        return dict(OBS=OBS, SEC=SEC, PRC=PRC, DV=DV, RES=RES, TRD=TRD)
    UF, UP = tables(ch_full), tables(ch_p)
    # U_rel per full-chain refresh: top REL_TOP U_obs names by dollar volume, plus U_research and U_trade
    REL = UF["RES"] | UF["TRD"]
    for k in range(len(ch_full)):
        dv = np.where(UF["OBS"][k], np.nan_to_num(UF["DV"][k], nan=0.0), -1.0)
        top = np.argsort(-dv)[:REL_TOP]
        REL[k, top[dv[top] > 0]] = True
    UF["REL"] = REL
    rk_state = in_force(ch_full, 0.0)            # membership during session t (call keyed on or before the session)
    rk_dec_full = in_force(ch_full, 1.0)         # CYP's universe at the pre-open of t + 1 (call keyed t + 1 day)
    rk_dec_p = in_force(ch_p, 1.0)
    print(f"Names: {N:,} (U_obs members of any refresh and every CYP selection). Per refresh, mean U_obs "
          f"{UF['OBS'].sum(1).mean():,.0f}, U_research {UF['RES'].sum(1).mean():,.0f}, U_trade {UF['TRD'].sum(1).mean():,.0f}, "
          f"U_rel {UF['REL'].sum(1).mean():,.0f}; U_rel ever {int(UF['REL'].any(0).sum()):,}")
    MEAS["names"] = dict(all=N, U_obs_mean=float(UF["OBS"].sum(1).mean()), U_rel_mean=float(UF["REL"].sum(1).mean()),
                         U_rel_ever=int(UF["REL"].any(0).sum()), refreshes_full=len(ch_full), refreshes_2003=len(ch_p))
    return dict(sids=sids, col=col, syms=[syms[s] for s in sids], tk=[tk[s] for s in sids], UF=UF, UP=UP,
                ch_full=ch_full, ch_p=ch_p, rk_state=rk_state, rk_dec_full=rk_dec_full, rk_dec_p=rk_dec_p)


# %% [6] BARS (adjusted, fill-forwarded as LEAN feeds CYP; REAL marks traded bars), DELISTINGS, ETFs
def all_bars(U, cal):
    T, N = len(cal), len(U["sids"])
    A = {k: np.full((T, N), np.nan, np.float32) for k in ("O", "H", "L", "C", "V")}
    A["REAL"] = np.zeros((T, N), bool)
    t0 = _time.time()
    s, e = DATA_START, DATA_END
    nb = 0
    for a in range(0, N, 150):
        part = list(range(a, min(a + 150, N)))
        B = load_bars([U["syms"][j] for j in part], [U["sids"][j] for j in part], cal, s, e)
        for k in ("O", "H", "L", "C", "V"):
            A[k][:, part] = B[k]
        A["REAL"][:, part] = B["REAL"]
        nb += int(np.isfinite(B["C"]).any(0).sum())
        if (a // 150) % 5 == 0:
            print(f"   bars: names {part[-1] + 1:,}/{N:,} ({_time.time() - t0:.0f}s, peak memory {rss_mb():,.0f} MB)")
    miss = N - nb
    print(f"Bars loaded for {nb:,} of {N:,} names in {_time.time() - t0:.0f}s ({miss} names without any bar)")
    MEAS["data_gaps"] = dict(names_without_bars=int(miss), real_bar_share=float(A["REAL"].sum() / max(np.isfinite(A["C"]).sum(), 1)))
    return A


def etf_closes(cal):
    out = {}
    for tk_ in BREADTH_ETFS:
        sy = qb.add_equity(tk_, Resolution.DAILY).symbol
        B = load_bars([sy], [str(sy.id)], cal, DATA_START, DATA_END)
        out[tk_] = B["C"][:, 0].astype(float)
    return out
