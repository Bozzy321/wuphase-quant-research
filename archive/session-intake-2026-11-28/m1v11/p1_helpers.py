# %% [3] HELPERS, CALENDAR, SNAPSHOTS, BARS, DELISTINGS (from b0-C; v1.1: the bar join is audited, raw bars added)
_BAN = ["", ""]                                  # current period tag and table label (for the chance tally)


def banner(txt):
    _BAN[1] = txt.split()[0] if txt else ""
    print("\n" + "=" * 112 + "\n" + txt + "\n" + "=" * 112, flush=True)
    print(f"[{_time.time() - T_START:.0f}s since start]", flush=True)


def result(test, item, criterion, status, evidence):
    RESULTS.append((test, item, criterion, status, str(evidence)))
    print(f">>> {test} {item}: {status}\n    criterion: {criterion}\n    evidence: {evidence}", flush=True)


def gv(obj, *paths, default=None):
    for p in paths:
        o, ok = obj, True
        for part in p.split("."):
            try:
                o = getattr(o, part)
            except Exception:
                ok = False
                break
            if o is None:
                ok = False
                break
        if ok:
            return o
    return default


def dnum(ts):
    """Calendar day number of a date (float), the unit of every CYP time comparison in this file."""
    return float((pd.Timestamp(ts).normalize() - EPOCH).days)


def ddays(a, b):
    """CYP's (a - b).days for two times given as day numbers with fractions: floor of the difference."""
    return int(math.floor(a - b + 1e-9))


def norm_daily_index(idx):
    idx = pd.DatetimeIndex(idx)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    midnight = (idx.hour == 0) & (idx.minute == 0)
    return pd.DatetimeIndex(np.where(midnight, idx.normalize() - pd.Timedelta(days=1), idx.normalize()))


def timed(label, fn, *a, **k):
    t0 = _time.time()
    out = fn(*a, **k)
    TIMES.append((label, round(_time.time() - t0, 1)))
    return out


PRE_DATA_HOLIDAYS = ("1997-07-04", "1997-09-01", "1997-11-27", "1997-12-25", "1998-01-01")   # NYSE closures


def calendar():
    """Exchange sessions. QC's US equity data starts on 2 Jan 1998, but LEAN counts warm-up bars on the exchange calendar,
    so the 1999 run's warm-up starts on 3 Dec 1997 (OBS-001). Sessions before the first SPY bar are the NYSE weekdays
    from 1 Jul 1997, holidays removed (as OBS-001's refresh_calls)."""
    spy = qb.add_equity("SPY", Resolution.DAILY).symbol
    h = qb.history(spy, datetime(1997, 6, 1), datetime(2026, 1, 10), Resolution.DAILY,
                   data_normalization_mode=DataNormalizationMode.RAW)
    if isinstance(h.index, pd.MultiIndex):
        h = h.droplevel(list(range(h.index.nlevels - 1)))
    sess = pd.DatetimeIndex(sorted(set(norm_daily_index(h.index))))
    pre = pd.bdate_range("1997-07-01", sess[0] - pd.Timedelta(days=1))
    pre = pre[~pre.isin(pd.to_datetime(list(PRE_DATA_HOLIDAYS)))]
    cal = pre.append(sess)
    print(f"Calendar: {len(pre)} exchange sessions before QC's first SPY bar ({sess[0].date()}), then {len(sess)} SPY "
          f"sessions to {sess[-1].date()}")
    return cal, spy


def warmup_offset(cal):
    """Sessions between the warm-up start and the first session on or after startDate, calibrated on the 1999 run."""
    first = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    w0 = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[1]))))
    if cal[w0] != pd.Timestamp(WARMUP_CALIBRATION[1]):
        raise StopRun(f"calibration session {WARMUP_CALIBRATION[1]} is not in QC's SPY calendar")
    k = first - w0
    print(f"Warm-up offset: {k} sessions (1999-01-04 run starts warm-up at {cal[w0].date()}; SetWarmUp({P['warmup']}))")
    return k


_UNIV = [None]


def univ():
    if _UNIV[0] is None:
        _UNIV[0] = qb.add_universe(lambda fs: [f.symbol for f in fs])
    return _UNIV[0]


_SNAP = {"month": None, "data": {}}


def snapshot(key):
    """Funds of the snapshot keyed exactly `key` (the universe call at key 00:00), or None if QC has no such key.
    QC is asked for one calendar month at a time (b0-B: about 0.1 s per key that way) and the month is kept until a key
    in another month is needed."""
    m = key.to_period("M")
    if _SNAP["month"] != m:
        s, e = m.start_time - pd.Timedelta(days=1), m.end_time.normalize() + pd.Timedelta(days=1)
        try:
            uh = qb.universe_history(univ(), s.to_pydatetime(), e.to_pydatetime(), flatten=False)
        except TypeError:
            uh = qb.universe_history(univ(), s.to_pydatetime(), e.to_pydatetime())
        data = {}
        if uh is not None:
            if isinstance(uh, pd.DataFrame):
                uh = uh.iloc[:, 0] if (uh.shape[1] and len(uh)) else pd.Series(dtype=object)
            for k, funds in uh.items():
                t = pd.Timestamp(k[-1] if isinstance(k, tuple) else k)
                if t.tzinfo is not None:
                    t = t.tz_convert("America/New_York").tz_localize(None)
                data[t.normalize()] = funds
        _SNAP["month"], _SNAP["data"] = m, data
    funds = _SNAP["data"].get(key)
    return None if funds is None else list(funds)


def _a(obj, pascal, snake, default=None):
    try:
        return getattr(obj, pascal)
    except Exception:
        try:
            return getattr(obj, snake)
        except Exception:
            return default


def cyp_extract(funds):
    """FundamentalSelectionFunction's filter loop, field for field (main.py). Returns the passing records in snapshot
    order with the values CYP stores for them, and the block counts. Cache updates and selection happen in the
    simulation because the EPS rotation and the pruning depend on its state."""
    recs, raw = [], 0
    blk = defaultdict(int)
    for f in funds:
        raw += 1
        if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
            blk["nofund"] += 1
            continue
        if float(_a(f, "Price", "price", 0) or 0) <= 15:
            blk["price"] += 1
            continue
        if float(_a(f, "DollarVolume", "dollar_volume", 0) or 0) < P["min_adv_usd"]:
            blk["dv"] += 1
            continue
        mc = float(_a(f, "MarketCap", "market_cap", 0) or 0)
        if not (P["min_market_cap_usd"] <= mc <= P["max_market_cap_usd"]):
            blk["mcap"] += 1
            continue
        ac = _a(f, "AssetClassification", "asset_classification")
        sc = int(_a(ac, "MorningstarSectorCode", "morningstar_sector_code", 0) or 0)
        if sc <= 0 or sc in EXCLUDED_SECTORS:
            blk["sector"] += 1
            continue
        sr = _a(f, "SecurityReference", "security_reference")
        if _a(sr, "IsEtf", "is_etf", None) is True:
            blk["etf"] += 1
            continue
        ig = int(_a(ac, "MorningstarIndustryGroupCode", "morningstar_industry_group_code", 0) or 0)
        if ig in FUND_PROXY_GROUPS:
            blk["fund"] += 1
            continue
        eid = _a(sr, "ExchangeId", "exchange_id", None) if sr else None
        if not eid or eid not in ALLOWED_EXCH:
            blk["exch"] += 1
            continue
        sym = _a(f, "Symbol", "symbol")
        tk = str(sym.Value if hasattr(sym, "Value") else sym.value)
        try:
            eps_c = float(f.EarningReports.BasicEPS.ThreeMonths or 0)
        except Exception:
            try:
                eps_c = float(f.earning_reports.basic_eps.three_months or 0)
            except Exception:
                eps_c = 0.0
        cid = _a(_a(f, "CompanyReference", "company_reference"), "CompanyId", "company_id", None)
        recs.append(dict(sid=str(_a(sym, "ID", "id")), sym=sym, tk=tk, mc=mc, eps=eps_c, sc=sc,
                         dv=float(_a(f, "DollarVolume", "dollar_volume", 0) or 0), cid=cid))
    return recs, raw, dict(blk)


def cyp_select(recs):
    """Dedupe by CompanyId (higher dollar volume), sort by (dollar volume, ticker) descending, top 300 (main.py)."""
    seen, no_id = {}, []
    for r in recs:
        if not r["cid"]:
            no_id.append(r)
            continue
        if r["cid"] not in seen or r["dv"] > seen[r["cid"]]["dv"]:
            seen[r["cid"]] = r
    full = list(seen.values()) + no_id
    full.sort(key=lambda r: (r["dv"], r["tk"]), reverse=True)
    return full[:P["universe_size"]]


JOIN = Counter()                      # v1.1 bar-join audit: how each history group was matched to a security id


def parse_bars(h, keymap, cal, tick_ok=None):
    """groups of a QC history frame -> columns. v1.1: a group is matched by its security id; a plain string key is
    accepted only if it is the full id string, and a ticker only if exactly one security in the request carries it.
    Two groups landing on one column (a collision) are both dropped and counted (never silently overwritten)."""
    out = {}
    if h is None or len(h) == 0 or not isinstance(h.index, pd.MultiIndex):
        return out
    bad = set()
    for key, g in h.groupby(level=0, sort=False):
        j, how = None, None
        sid_k = str(getattr(key, "id", getattr(key, "ID", "")) or "")
        if sid_k and sid_k in keymap:
            j, how = keymap[sid_k], "id"
        elif str(key) in keymap and " " in str(key):
            j, how = keymap[str(key)], "id string"
        else:
            tkk = str(getattr(key, "value", getattr(key, "Value", key)))
            if tick_ok is not None and tkk in tick_ok:
                j, how = tick_ok[tkk], "unique ticker"
        if j is None:
            JOIN["unmatched group"] += 1
            continue
        if j in out:
            bad.add(j)
            JOIN["collision"] += 1
            continue
        JOIN[how] += 1
        g = g.droplevel(list(range(g.index.nlevels - 1)))
        idx = norm_daily_index(g.index)
        keep = ~idx.duplicated(keep="last")
        g, idx = g[keep], idx[keep]
        pos = cal.get_indexer(idx)
        ok = pos >= 0
        cols = {c.lower(): c for c in g.columns}
        out[j] = (pos[ok], {c: g[cols[c]].to_numpy(float)[ok] for c in ("open", "high", "low", "close", "volume") if c in cols})
    for j in bad:
        out.pop(j, None)
        JOIN["columns dropped (collision)"] += 1
    return out


def load_bars(syms, sids, cal, s, e, chunk=150, raw=False):
    """Adjusted daily bars with fill-forward (raw=False), or raw bars without fill-forward (raw=True), sessions x
    names. REAL marks bars that are not fill-forward copies (a copy repeats the previous OHLC with volume 0)."""
    T, N = len(cal), len(syms)
    A = {k: np.full((T, N), np.nan) for k in ("O", "H", "L", "C", "V")}
    for a in range(0, N, chunk):
        part = syms[a:a + chunk]
        keymap = {}
        for j, sym in enumerate(part):
            keymap[sids[a + j]] = a + j
        tks = [str(getattr(sym, "value", getattr(sym, "Value", ""))) for sym in part]
        cnt = Counter(tks)
        tick_ok = {tk: a + j for j, tk in enumerate(tks) if tk and cnt[tk] == 1}
        try:
            if raw:
                h = qb.history(part, s, e, Resolution.DAILY, fill_forward=False,
                               data_normalization_mode=DataNormalizationMode.RAW)
            else:
                h = qb.history(part, s, e, Resolution.DAILY, fill_forward=True,
                               data_normalization_mode=DataNormalizationMode.ADJUSTED)
        except Exception as ex:
            print(f"   history error (names {a} to {a + len(part) - 1}{', raw' if raw else ''}): {type(ex).__name__}: {str(ex)[:150]}")
            JOIN["history errors"] += 1
            continue
        for j, (pos, d) in parse_bars(h, keymap, cal, tick_ok).items():
            for f_, k_ in (("open", "O"), ("high", "H"), ("low", "L"), ("close", "C"), ("volume", "V")):
                if f_ in d:
                    A[k_][pos, j] = d[f_]
    with np.errstate(invalid="ignore"):
        prev = {k: np.vstack([np.full((1, N), np.nan), A[k][:-1]]) for k in ("O", "H", "L", "C")}
        ff = (A["V"] == 0) & np.all([A[k] == prev[k] for k in ("O", "H", "L", "C")], axis=0)
    A["REAL"] = np.isfinite(A["C"]) & ~ff
    return A


def indicators(A):
    """CYP's indicators on each name's fill-forwarded bar sequence (LEAN feeds fill-forward bars to them):
    SMA200 of close including the bar; hh_prev = previous bar's MAX(100, high); ATR(20, simple) of true range;
    avgvol = previous bar's SMA(20, volume). Values exist only once the LEAN indicator would be ready."""
    C, H, L, V = A["C"], A["H"], A["L"], A["V"]
    T, N = C.shape
    out = {k: np.full((T, N), np.nan) for k in ("SMA", "HHP", "ATR", "AVV")}
    for j in range(N):
        rows = np.nonzero(np.isfinite(C[:, j]))[0]
        if len(rows) < 2:
            continue
        c, h, l, v = C[rows, j], H[rows, j], L[rows, j], np.nan_to_num(V[rows, j])
        s = pd.Series(c)
        out["SMA"][rows, j] = s.rolling(200, min_periods=200).mean().to_numpy()
        mx = pd.Series(h).rolling(P["N_entry"], min_periods=P["N_entry"]).max()
        out["HHP"][rows, j] = mx.shift(1).to_numpy()
        pc = np.r_[np.nan, c[:-1]]
        tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
        tr[0] = h[0] - l[0]
        out["ATR"][rows, j] = pd.Series(tr).rolling(20, min_periods=20).mean().to_numpy()
        out["AVV"][rows, j] = pd.Series(v).rolling(20, min_periods=20).mean().shift(1).to_numpy()
    return out


def load_delistings(syms, sids, s, e):
    """QC's Delisting events (security master). Returns {sid: sorted delisting dates}: the 'Delisted' events, else the
    'Warning' events, each dated by the day it belongs to (an id can be delisted, reused and delisted again). The simulation liquidates at 00:00 after the last
    session on or before that date, at the last cached close; the convention is checked against CYP-AS-RUN's 38
    delisting liquidations in PART R (C13). Empty when the request is not supported: the bars-end fallback is then used
    and reported."""
    out, warn = {}, {}
    try:
        cls = Delisting
    except Exception:
        return out, "Delisting type unavailable"
    smap = {}
    for sy, sd in zip(syms, sids):
        smap[sd] = sd                                     # v1.1: the full id only (a reused ticker cannot attach an event)
    note = "ok"
    for a in range(0, len(syms), 300):
        part = syms[a:a + 300]
        try:
            h = qb.history(cls, part, s, e)
        except Exception as ex:
            try:
                h = qb.history[cls](part, s, e)
            except Exception as ex2:
                return out, f"history(Delisting) failed: {type(ex).__name__}: {str(ex)[:80]} / {type(ex2).__name__}"
        rows = []
        if isinstance(h, pd.DataFrame):
            if len(h) == 0:
                continue
            for idx, r in h.iterrows():
                sym = idx[0] if isinstance(idx, tuple) else r.get("symbol")
                t = idx[-1] if isinstance(idx, tuple) else idx
                typ = None
                for c in ("type", "Type"):
                    if c in r:
                        typ = r[c]
                rows.append((sym, t, typ))
        else:
            try:
                for item in h:
                    vals = item.values() if hasattr(item, "values") else [item]
                    for d in vals:
                        rows.append((d.symbol, d.time, getattr(d, "type", None)))
            except Exception as ex:
                note = f"unparsed Delisting result {type(h).__name__}"
                continue
        for sym, t, typ in rows:
            sd = None
            for cand in (str(getattr(sym, "id", "")), str(getattr(sym, "ID", "")), str(sym) if " " in str(sym) else ""):
                if cand in smap:
                    sd = smap[cand]
                    break
            if sd is None:
                continue
            day = pd.Timestamp(t)
            if day.tzinfo is not None:
                day = day.tz_convert("America/New_York").tz_localize(None)
            ts = str(typ).lower()
            if "delisted" in ts or ts in ("1", "1.0"):
                # LEAN stamps Delisted at DelistingDate + 1 day 00:00: the event belongs to the previous day
                out.setdefault(sd, set()).add(norm_daily_index([day])[0])
            elif "warning" in ts or ts in ("0", "0.0"):
                # Warning is stamped at the delisting date itself
                warn.setdefault(sd, set()).add(day.normalize())
    for sd, d in warn.items():
        out.setdefault(sd, d)
    return {k: sorted(v) for k, v in out.items()}, note



# %% [4] SNAPSHOT RECORDS AND CYP'S REFRESH CHAIN (from Build 1 / OBS-001, unchanged)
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
    """Everything kept from one snapshot key: CYP's selection (always), and inside OBS_KEEP the U_obs members (sid,
    Symbol, ticker, sector, raw price, dollar volume) and the records passing CYP's filters. None if QC has no such key.
    A cached record without members is fetched again when a later period needs them."""
    need = OBS_KEEP[0] <= key <= OBS_KEEP[1]
    if key in KEYREC:
        rec = KEYREC[key]
        if rec is None:
            return None
        if "sel" in rec and (rec.get("obs") is not None or not need):
            return rec
    funds = snapshot(key)
    if funds is None:
        KEYREC[key] = None
        return None
    recs, raw, blk = cyp_extract(funds)
    sel = [_sys.intern(r["sid"]) for r in cyp_select(recs)]
    obs, cyp = None, None
    if need:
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
        for r in recs:
            SYMOF.setdefault(_sys.intern(r["sid"]), r["sym"])
        cyp = [dict(sid=_sys.intern(r["sid"]), tk=r["tk"], dv=r["dv"], cid=r["cid"], sc=r["sc"]) for r in recs]
    rec = dict(obs=obs, cyp=cyp, sel=sel, raw=raw)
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
        sel = list(rec["sel"])
        if len(sel) < P["min_viable"] and len(last_sel) >= P["min_viable"]:
            sel, fb = list(last_sel), fb + 1
        elif len(sel) >= P["min_viable"]:
            last_sel = sel
        out.append((key, sel, [r["sid"] for r in (rec["cyp"] or [])]))
        nxt = key + pd.Timedelta(days=P["universe_refresh_days"])
        if len(out) % 50 == 0:
            print(f"   {label}: {len(out)} refreshes to {key.date()} ({_time.time() - t0:.0f}s)")
    print(f"   {label}: {len(out)} refreshes {out[0][0].date() if out else '-'} to {out[-1][0].date() if out else '-'}; "
          f"due calls without a snapshot {missing}; min_viable fallbacks {fb}")
    return out


def all_bars(U, cal):
    """adjusted bars with fill-forward (states, returns) and raw bars without fill-forward (v1.1: dollar volume,
    identity check against QC's snapshot prices)"""
    T, N = len(cal), len(U["sids"])
    A = {k: np.full((T, N), np.nan, np.float32) for k in ("O", "H", "L", "C", "V", "CR", "VR")}
    A["REAL"] = np.zeros((T, N), bool)
    t0 = _time.time()
    s, e = DATA_START, DATA_END
    nb, nr = 0, 0
    JOIN.clear()
    for a in range(0, N, 150):
        part = list(range(a, min(a + 150, N)))
        sy, sd = [U["syms"][j] for j in part], [U["sids"][j] for j in part]
        B = load_bars(sy, sd, cal, s, e)
        for k in ("O", "H", "L", "C", "V"):
            A[k][:, part] = B[k]
        A["REAL"][:, part] = B["REAL"]
        nb += int(np.isfinite(B["C"]).any(0).sum())
        del B
        Br = load_bars(sy, sd, cal, s, e, raw=True)
        A["CR"][:, part], A["VR"][:, part] = Br["C"], Br["V"]
        nr += int(np.isfinite(Br["C"]).any(0).sum())
        del Br
        if (a // 150) % 5 == 0:
            print(f"   bars: names {part[-1] + 1:,}/{N:,} ({_time.time() - t0:.0f}s, peak memory {rss_mb():,.0f} MB)")
    miss = N - nb
    print(f"Bars loaded for {nb:,} of {N:,} names (raw bars for {nr:,}) in {_time.time() - t0:.0f}s ({miss} names without any bar)")
    print(f"   bar join (adjusted and raw requests together): " + ", ".join(f"{k} {v:,}" for k, v in sorted(JOIN.items())))
    MEAS["data_gaps"] = dict(names_without_bars=int(miss), names_without_raw_bars=int(N - nr),
                             real_bar_share=float(A["REAL"].sum() / max(np.isfinite(A["C"]).sum(), 1)), join=dict(JOIN))
    return A
