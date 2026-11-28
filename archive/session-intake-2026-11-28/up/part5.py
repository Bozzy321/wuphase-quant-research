# %% [13] CORRECTION REPORTS, COMPARISON WITH v1.0, MAIN
def t_coverage(R, C, EWcov, DL, U):
    banner("T1  COVERAGE: populations, observation rows, outcomes, stopped trading, earnings coverage (v1.1 population)")
    em = C["emerging"].astype(bool)
    D = R.assign(emerging=em, trend189=C["trend_189"], fail189=C["fail_189"], year=R["date"].dt.year)
    g = D.groupby("year")
    T = pd.DataFrame({"weekly_dates": g["t"].nunique(), "rows": g.size(), "names": g["col"].nunique(),
                      "in_U_rel": g["in_rel"].mean(), "in_CYP_U_trade": g["in_trade"].mean(),
                      "emerging_rows": g["emerging"].sum(), "P_trend189_emerging": g.apply(lambda x: np.nanmean(x["trend189"][x["emerging"]])),
                      "P_fail189_emerging": g.apply(lambda x: np.nanmean(x["fail189"][x["emerging"]])),
                      "complete_252": g["complete_252"].mean(), "stopped_252": g["stopped_252"].mean(),
                      "stop_with_QC_event_252": g["stop_event_252"].mean(),
                      "earn_no_coverage": g["earn_status"].apply(lambda x: float((x == 0).mean())),
                      "earn_covered_no_report": g["earn_status"].apply(lambda x: float((x == 1).mean())),
                      "earn_report_in_63": g["earn_status"].apply(lambda x: float((x == 2).mean()))})
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    print(f"Earnings data: {EWcov}. QC delisting events for {len(DL)} securities. Intraday data are not used in M-001.")
    MEAS["coverage"] = dict(rows=len(R), names=int(R["col"].nunique()), emerging=int(em.sum()), earnings=EWcov)


def k_reports(Rall, cal):
    """K2 to K4: what each correction changed, with the v1.0 measurement next to the v1.1 one"""
    R11 = Rall[Rall["in_v11"].to_numpy(bool)]
    banner("K2  OVERNIGHT AND INTRADAY ATTRIBUTION (v1.0: overnight net of the market only, intraday = everything else)")
    a = MEAS.get("attribution", {})
    print(f"v1.1 split: overnight and intraday both net of market AND sector, same loadings as the total; overnight factors from "
          f"the same U_broad stocks that have an opening price that day. Daily rows with a split {a.get('rows_split', 0):,} of {a.get('rows_total', 0):,} relative returns "
          f"(the rest have no opening price: split unknown, kept out of both parts and reported as c_miss; on_63 and id_63 are "
          f"missing when fewer than 80% of a window's days have a split); largest |total - (overnight + intraday)| "
          f"{a.get('max_sum_error', float('nan')):.1e}. Mean |market factor over all stocks - over stocks with an open| "
          f"{a.get('set_gap', float('nan')):.2e} (daily sd of the factor {a.get('fM_sd', float('nan')):.4f}).")
    rows = []
    for v in ("on_63", "id_63"):
        x10, x11 = R11[v + "_v10"].astype(float), R11[v].astype(float)
        ok = x10.notna() & x11.notna()
        if ok.sum() > 100:
            rows.append(dict(variable=v, rows=int(ok.sum()), corr_v10_v11=np.corrcoef(x10[ok], x11[ok])[0, 1],
                             mean_v10=x10[ok].mean(), mean_v11=x11[ok].mean(), mean_abs_diff_in_sd=(x10[ok] - x11[ok]).abs().mean() / x11[ok].std(),
                             v11_missing_share=float(x11.isna().mean())))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:+.3f}"))
    print("v1.0's on_63 + id_63 always equalled the total by construction, but its overnight part kept the sector's overnight move "
          "and its intraday part absorbed the sector's whole move and every multi-session gap; v1.1 assigns both consistently.")
    banner("K3  EARNINGS: missing coverage against no report")
    st = R11["earn_status"].to_numpy(float)
    e10 = R11["earn_63_v10"].to_numpy(float)
    print(f"v1.1 rows: no vendor coverage {np.mean(st == 0):.3f}, covered with no report in 63 sessions {np.mean(st == 1):.3f}, "
          f"a report window inside the 63 sessions {np.mean(st == 2):.3f}. v1.0 recorded earn_63 = 0 for "
          f"{np.mean((e10 == 0)):.3f} of rows; of those, {np.mean(st[e10 == 0] == 0) if (e10 == 0).any() else float('nan'):.3f} had no coverage "
          "at all (v1.1: missing, excluded from every earnings comparison).")
    banner("K4  STOPPED TRADING AND DOLLAR VOLUME")
    dv = MEAS.get("dollar_volume", {})
    print(f"Adjusted close x adjusted volume against raw close x raw volume (all name-days with both): median ratio "
          f"{dv.get('median_adj_over_raw', float('nan')):.3f}, 10th to 90th percentile {dv.get('q10', float('nan')):.3f} to "
          f"{dv.get('q90', float('nan')):.3f}; off by more than 5% on {dv.get('share_off_5pct', float('nan')):.3f} of name-days. "
          "v1.1 uses raw dollar volume for the population filter, size, abnormal activity, price impact, pressure weights and "
          "up/down volume.")
    o10, o11 = Rall["in_v10"].to_numpy(bool), Rall["in_v11"].to_numpy(bool)
    print(f"Study population: v1.0 {o10.sum():,} rows, v1.1 {o11.sum():,}; in v1.0 only {int((o10 & ~o11).sum()):,}, in v1.1 only "
          f"{int((o11 & ~o10).sum()):,}.")
    rows = []
    for h in (63, 189, 252):
        st_ = R11[f"stopped_{h}"].to_numpy(bool)
        ev_ = R11[f"stop_event_{h}"].to_numpy(bool)
        raw_ = R11[f"raw_{h}"].to_numpy(float)
        d10 = Rall.loc[o11, f"delisted_v10_{h}"].to_numpy(bool)
        c10 = Rall.loc[o11, f"complete_v10_{h}"].to_numpy(bool)
        art = st_ & ~d10 & c10                               # v1.0 called these complete paths (a fill-forward flat price)
        rows.append(dict(horizon=h, stopped=st_.mean(), with_QC_delisting_event=ev_.mean(), bars_just_end=(st_ & ~ev_).mean(),
                         v10_complete_but_stopped=art.mean(),
                         raw_to_last_trade_median=np.nanmedian(raw_[st_]) if st_.any() else np.nan,
                         share_last_trade_below_minus50pct=np.mean(raw_[st_] < np.log(0.5)) if st_.any() else np.nan,
                         share_last_trade_up=np.mean(raw_[st_] > 0) if st_.any() else np.nan,
                         mean_abs_rel_change=np.nanmean(np.abs(Rall.loc[o11, f"rel_v10_{h}"].to_numpy(float)[art] - R11[f"rel_{h}"].to_numpy(float)[art])) if art.any() else np.nan))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print("v10_complete_but_stopped: rows v1.0 treated as complete although the stock had stopped trading (its fill-forward "
          "price stayed flat while the market and sector factors moved on, which created a relative return that never "
          "happened). v1.1 never assumes a price after the last real trade.")


def bounds_table(R, C):
    """complete-case results with bounds for stopped names, and the last-trade variant"""
    em = C["emerging"].astype(bool)
    rows = []
    for h in (189, 252):
        st = R[f"stopped_{h}"].to_numpy(bool) & em
        # last-trade variant: classify the stopped rows on their values to the last trade
        keep = R[f"complete_{h}"].copy()
        R[f"complete_{h}"] = R[f"complete_{h}"].to_numpy(bool) | R[f"stopped_{h}"].to_numpy(bool)
        try:
            Cl = classify(R)
        finally:
            R[f"complete_{h}"] = keep
        for key in ("trend", "fail", "severe", "abs_trend"):
            y = C[f"{key}_{h}"]
            okc = em & np.isfinite(y)
            n_c, e_c, n_s = okc.sum(), np.nansum(y[okc]), st.sum()
            yl = Cl[f"{key}_{h}"]
            rows.append(dict(outcome=f"{key}_{h}", complete_rows=int(n_c), stopped_rows=int(n_s),
                             complete_case=e_c / max(n_c, 1), lower_bound=e_c / max(n_c + n_s, 1),
                             upper_bound=(e_c + n_s) / max(n_c + n_s, 1), last_trade_variant=np.nanmean(yl[em])))
    print("\nEmerging stocks: outcome rates without assuming any price after a stock stopped trading. lower/upper bound: every "
          "stopped stock counted as not / as having the outcome; last-trade variant: classified on its path to the last trade.")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))


def compare_v10(Rall):
    banner("V  ORIGINAL v1.0 MEASUREMENTS AGAINST CORRECTED v1.1 (the same T4 comparison, each on its own population, "
           "features and outcomes; the v1.0 column reproduces v1.0's T4 for these variables, peers excepted if any id was doubtful)")
    R10, R11 = view(Rall, "v10"), view(Rall, "v11")
    C10, C11 = classify(R10), classify(R11)
    rows = []
    for v in list(V10_VARS) + ["peer_breadth", "coh", "dcoh63", "EP63", "lead_gap", "E126"]:
        r = dict(variable=v)
        for lab, R_, C_ in (("v1.0", R10, C10), ("v1.1", R11, C11)):
            em = C_["emerging"].astype(bool)
            g = within_date_tercile(R_, v, em)
            if np.isfinite(g).sum() < 300:
                continue
            r[f"{lab} n"] = int(np.isfinite(g).sum())
            for h in (189, 252):
                ug, m, n_, bm = boot_means(R_["month"], g, C_[f"trend_{h}"], block=h // 21)
                if 0 in ug and 2 in ug:
                    r[f"{lab} H-L trend{h}"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)
        rows.append(r)
    print(pd.DataFrame(rows).set_index("variable").to_string())
    nd = MEAS.get("identity", {}).get("doubtful", 0)
    if nd:
        print(f"NOTE: {nd} doubtful id(s) were removed from the peer pools, so the v1.0 column's peer variables (EP63, EU63, coh, "
              "dcoh63, peer_breadth, lead_gap, peers_prior) are computed with v1.1's peers and do not exactly reproduce v1.0.")
    print("Peer variables change only through the population (and, if any id was doubtful, through peer pools); "
          "on_63 / id_63 through the attribution; earn_63 through coverage; size, abvol, amihud, press, updvol through raw "
          "dollar volume; every row through the outcome correction for stopped stocks.")
    return C11


def measurements(t_total):
    banner("MEASUREMENTS")
    for lab, s, m in MEAS.get("stages", []):
        print(f"   {lab:40s} {s:9,.1f} s   {m:8,.0f} MB")
    print(f"   total {t_total:,.0f} s; peak memory {rss_mb():,.0f} MB")
    for k in ("names", "data_gaps", "coverage", "identity", "attribution", "dollar_volume"):
        if k in MEAS:
            print(f"{k}: {MEAS[k]}")


def _safe(label, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception:
        print(f"{label} FAILED (reported; the other tables continue):\n" + traceback.format_exc())
        return None



def null_bars(A, S, cal, seed=SEED + 77):
    """NULL MARKET: the same stocks, sessions, trading days, stops, populations, sectors and the real market and sector
    factors, each stock with its own typical loadings and residual volatility, but the stock-specific part of every
    return replaced by independent noise (no momentum, no peer relationships, no composition or liquidity effect), and
    each stock's real volumes shuffled across its own trading days. Whatever the tests find here is what the method finds
    in a market where none of the hypothesised relationships exists."""
    rng = np.random.default_rng(seed)
    T, N = A["C"].shape
    REAL = A["REAL"]
    relc, rp = S["relc"], S["relpos"]
    sig = np.full(N, 0.02, np.float32)
    bb = np.ones(N, np.float32)
    cc = np.zeros(N, np.float32)
    with np.errstate(all="ignore"):
        sg = np.nanmedian(np.asarray(S["sig"], float) / np.sqrt(np.maximum(np.asarray(S["gap"], float), 1)), axis=0)
        sig[relc] = np.where(np.isfinite(sg) & (sg > 0), sg, 0.02)
        bm = np.nanmedian(np.asarray(S["beta"], float), axis=0)
        bb[relc] = np.where(np.isfinite(bm), bm, 1.0)
        cm = np.nanmedian(np.asarray(S["cload"], float), axis=0)
        cc[relc] = np.where(np.isfinite(cm), cm, 0.0)
    fM = np.nan_to_num(S["fM"]).astype(np.float32)
    fMo = np.nan_to_num(S["fM_on"]).astype(np.float32)
    secf = S["FSEC"][np.arange(T)[:, None], S["SEC"].astype(int)].astype(np.float32)
    eps = (rng.standard_normal((T, N)).astype(np.float32) * sig)
    r = bb * fM[:, None] + cc * secf + eps
    eta = rng.standard_normal((T, N)).astype(np.float32) * (0.3 * sig)
    on = bb * fMo[:, None] + 0.5 * cc * secf + 0.35 * eps + eta
    del eta, secf
    first = np.argmax(REAL, axis=0)
    c0 = A["C"][first, np.arange(N)].astype(np.float32)
    c0 = np.where(np.isfinite(c0) & (c0 > 0), c0, 20.0)
    lp = np.cumsum(r, axis=0)
    lp -= lp[first, np.arange(N)][None, :]
    C = (c0[None, :] * np.exp(lp)).astype(np.float32)
    del lp
    O = (C * np.exp(-(r - on))).astype(np.float32)
    del r, on
    w = np.abs(rng.standard_normal((T, N)).astype(np.float32)) * (0.3 * sig)
    H = (np.maximum(O, C) * np.exp(w)).astype(np.float32)
    L = (np.minimum(O, C) * np.exp(-w)).astype(np.float32)
    del w, eps
    V = np.full((T, N), np.nan, np.float32)
    VR = A["VR"] if "VR" in A else A["V"]
    for j in range(N):
        ix = np.nonzero(REAL[:, j])[0]
        if len(ix):
            V[ix, j] = VR[rng.permutation(ix), j]
    for X in (C, O, H, L):                        # fill-forward copies on the days the real stock did not trade
        X[~REAL] = np.nan
        X[:] = pd.DataFrame(X).ffill().to_numpy()
        X[np.cumsum(REAL, axis=0) == 0] = np.nan
    V[~REAL & np.isfinite(C)] = 0.0
    return dict(C=C, O=O, H=H, L=L, V=V, CR=C, VR=V, REAL=REAL.copy())


def run_null(name, U, A, hold, cal, EW, EL, DL, doubt):
    """the same records and tests on the null market, silently; returns its FIND. @@BT@@hold@@BT@@ carries the real states, which
    are released as soon as the null bars are built (so real and null states never sit in memory together)."""
    print(f"\nNULL MARKET {name}: building (same stocks, dates, populations and factors; stock-specific returns are noise; "
          "volumes shuffled within each stock). The tests below run silently; their results are printed beside the real ones.")
    t0 = _time.time()
    S = hold.pop("S")
    A0 = null_bars(A, S, cal)
    keep = dict(DLROW=S["DLROW"], DLMAT=S["DLMAT"])
    del S
    B_CUR.pop("S", None)
    B_CUR.pop("A", None)
    try:
        _gc.collect()
    except Exception:
        pass
    FIND.clear()
    QUIET[0] = True
    tag = _BAN[0]
    _BAN[0] = tag + " NULL"
    try:
        S0 = states(U, A0, cal, doubt=doubt)
        S0["EW_ok"], S0["EL"] = bool((EW >= 0).any()), EL
        S0.update(keep)
        for k_, s_ in (("sig_ff", "sig"), ("beta_ff", "beta"), ("cload_ff", "cload")):
            S0[k_] = pd.DataFrame(S0[s_]).ffill().to_numpy().astype(np.float32)
        R0all = observation_record(S0, A0, U, cal, EW, doubt=doubt)
        R0 = view(R0all, "v11")
        del R0all
        C0 = classify(R0)
        E0 = {3.0: episodes(S0, A0, cal, 3.0)}
        _safe("T4 null", t_conditional, R0, C0)
        r2 = _safe("D2 null", d_onsets, R0, C0, E0, cal)
        on0 = r2[1] if r2 else onset_table(R0, C0)
        _safe("D3 null", d_leaders, R0, C0, on0, cal)
        _safe("D4 null", d_transmission, R0, C0, S0, cal)
        _safe("D5 null", d_cohesion, R0, C0, cal)
        _safe("D6 null", d_composition, R0, C0, cal)
        _safe("D7 null", d_leadlag, R0, C0, cal)
        _safe("D8 null", findings_frame, name + " NULL")
    finally:
        QUIET[0] = False
        _BAN[0] = tag
    F0 = dict(FIND)
    print(f"NULL MARKET {name}: done in {_time.time() - t0:.0f}s (peak memory {rss_mb():,.0f} MB)")
    return F0


def real_vs_null(name, F, F0):
    banner(f"REAL AGAINST NULL MARKET {name}: the same tests on a market built with no stock-specific relationships")
    rows = []
    for tab in sorted({c[1] for c in CHANCE if c[0] == name}):
        r_ = [c for c in CHANCE if c[0] == name and c[1] == tab]
        n_ = [c for c in CHANCE if c[0] == name + " NULL" and c[1] == tab]
        if r_:
            rows.append(dict(table=tab, real=f"{sum(c[2] for c in r_)} of {sum(c[3] for c in r_)}",
                             null=(f"{sum(c[2] for c in n_)} of {sum(c[3] for c in n_)}" if n_ else "not run")))
    print("Intervals excluding 0, per table (a table whose real count is not clearly above its null count carries no evidence "
          "as a whole; single cells can still be chance in either):")
    print(pd.DataFrame(rows).to_string(index=False))
    L1, L0 = dict((a, b) for a, b in F.get("frame_lines", [])), dict((a, b) for a, b in F0.get("frame_lines", []))
    multi = defaultdict(list)
    for a, b in F.get("frame_lines", []):
        multi[a].append(b)
    multi0 = defaultdict(list)
    for a, b in F0.get("frame_lines", []):
        multi0[a].append(b)
    print("\nFindings frame, real then null:")
    for a in multi:
        for i, b in enumerate(multi[a]):
            print(f"   {a:46s} REAL  {b}")
            b0 = multi0.get(a, [])
            print(f"   {'':46s} NULL  {b0[i] if i < len(b0) else '(not produced)'}")


B_CUR = {}
M1D11 = globals().get("M1D11") or {}          # bars, delisting events and earnings per period, reused in this notebook


def run_period(name, cal_f, k_off):
    global DATA_START, DATA_END, OBS_FROM, OBS_TO, SUBP, SUBP_LABELS, OBS_KEEP, B_CUR
    cfg = PERIODS[name]
    DATA_START, DATA_END = datetime.fromisoformat(cfg["data"][0]), datetime.fromisoformat(cfg["data"][1])
    OBS_FROM, OBS_TO = cfg["obs"]
    SUBP = cfg["sub"]
    SUBP_LABELS = [s[0] for s in SUBP]
    OBS_KEEP = (pd.Timestamp(DATA_START) - pd.Timedelta(days=21), pd.Timestamp(DATA_END))
    FIND.clear()
    MEAS.clear()
    banner(f"PERIOD {name}: data {cfg['data'][0]} to {cfg['data'][1]}, weekly observation dates {OBS_FROM} to {OBS_TO}")
    t_p = _time.time()
    with stage(f"CALENDAR AND POPULATIONS {name}  snapshots, U_broad, U_rel, CYP U_trade"):
        cal = cal_f[(cal_f >= pd.Timestamp(DATA_START)) & (cal_f <= pd.Timestamp(DATA_END))]
        U = universes(cal_f, cal, k_off)
    with stage(f"BARS {name}  adjusted and raw daily bars, delisting events, earnings dates"):
        D0 = M1D11.get(name) or {}
        dkey = (str(DATA_START), str(DATA_END), tuple(U["sids"]))
        if D0.get("key") == dkey:
            A, DL, EW, EL, EWcov = D0["A"], D0["DL"], D0["EW"], D0["EL"], D0["EWcov"]
            MEAS["data_gaps"] = D0["gaps"]
            print("   bars, delisting events and earnings dates reused from this notebook session")
        else:
            A = all_bars(U, cal)
            DL, note = load_delistings(U["syms"], U["sids"], DATA_START, DATA_END)
            MEAS["data_gaps"]["delisting_events"] = f"{len(DL)} securities ({note})"
            EW, EL, EWcov = load_earnings(U, cal)
            M1D11[name] = dict(key=dkey, A=A, DL=DL, EW=EW, EL=EL, EWcov=EWcov, gaps=MEAS["data_gaps"])
            globals()["M1D11"] = M1D11
    with stage(f"K1 IDENTITY {name}"):
        doubt = id_audit(U, A, cal)
    with stage(f"STATES {name}  factors, loadings, energy layers, peers and cohesion, market state, liquidity, phases"):
        S = states(U, A, cal, doubt=doubt)
        S["EW_ok"] = bool((EW >= 0).any())
        S["EL"] = EL
        dlrow = np.full(len(U["sids"]), 10 ** 6)
        dlmat = np.full((len(U["sids"]), 4), 10 ** 6)           # up to four delisting events per id (an id can be reused)
        for sid, ds in DL.items():
            j = U["col"].get(sid)
            if j is not None and len(ds):
                rows_ = [int(np.searchsorted(cal.values, np.datetime64(d_), side="right")) - 1 for d_ in ds[:4]]
                dlrow[j] = rows_[0]
                dlmat[j, :len(rows_)] = rows_
        S["DLROW"], S["DLMAT"] = dlrow, dlmat
        S["sig_ff"] = pd.DataFrame(S["sig"]).ffill().to_numpy().astype(np.float32)
        S["beta_ff"] = pd.DataFrame(S["beta"]).ffill().to_numpy().astype(np.float32)
        S["cload_ff"] = pd.DataFrame(S["cload"]).ffill().to_numpy().astype(np.float32)
    with stage(f"RECORDS {name}  weekly observation record (both populations) and the retrospective episode record"):
        Rall = observation_record(S, A, U, cal, EW, doubt=doubt)
        EPS = {}
        for th in EP_THETA:
            t0 = _time.time()
            EPS[th] = episodes(S, A, cal, th)
            print(f"   episodes theta {th}: {len(EPS[th]):,} upswings, {int(EPS[th]['trend'].sum()) if len(EPS[th]) else 0:,} trend "
                  f"episodes ({_time.time() - t0:.0f}s)")
    B_CUR = dict(cal=cal, U=U, A=A, S=S, EW=EW, R=None, EPS=EPS, DL=DL)
    globals()["B_CUR"] = B_CUR
    out = dict(period=name, cal=cal, EPS=EPS)
    with stage(f"CORRECTIONS {name}  K2 to K4 and the v1.0 comparison"):
        _safe("K2-K4", k_reports, Rall, cal)
        C11 = _safe("V", compare_v10, Rall)
    R = view(Rall, "v11")
    C = classify(R)
    B_CUR["R"], B_CUR["C"] = R, C
    _BAN[0] = name
    with stage(f"FINDINGS {name}  T1 to T11 on the corrected measurements"):
        _safe("T1", t_coverage, R, C, EWcov, DL, U)
        _safe("bounds", bounds_table, R, C)
        _safe("T2", t_episodes, EPS, cal)
        out["T3"] = _safe("T3", t_event_time, EPS, S, A, EW, cal)
        res4 = _safe("T4", t_conditional, R, C)
        out["T5"] = _safe("T5", t_matched, R, C) or {}
        out["T6"] = _safe("T6", t_interactions, R, C)
        out["T7"] = _safe("T7", t_propagation, R, S, cal)
        _safe("T8", t_decoupling, R, C)
        _safe("T9", t_sensitivity, R)
        _safe("T10", t_representative, R, C)
        if res4 is not None:
            out["T4"], out["T4s"] = res4
            _safe("T11", t_findings, res4[1], out["T5"])
    _BAN[0] = name
    with stage(f"DYNAMICS {name}  D1 to D8"):
        _safe("D1", d_absrel, R, C, cal)
        r2 = _safe("D2", d_onsets, R, C, EPS, cal)
        on = r2[1] if r2 else onset_table(R, C)
        _safe("D3", d_leaders, R, C, on, cal)
        _safe("D4", d_transmission, R, C, S, cal)
        _safe("D5", d_cohesion, R, C, cal)
        _safe("D6", d_composition, R, C, cal)
        _safe("D7", d_leadlag, R, C, cal)
        _safe("D8", findings_frame, name)
    F_real = dict(FIND)
    out["FIND0"] = {}
    if NULL_RUN:
        with stage(f"NULL MARKET {name}"):
            hold = dict(S=S)
            del S
            out["FIND0"] = _safe("NULL", run_null, name, U, A, hold, cal, EW, EL, DL, doubt) or {}
            _safe("REAL vs NULL", real_vs_null, name, F_real, out["FIND0"])
            print("(the null pass released this period's states: show_stock needs NULL_RUN = False)")
    FIND.clear()
    FIND.update(F_real)
    measurements(_time.time() - t_p)
    out.update(R=R, C=C, FIND=dict(FIND), MEAS=dict(MEAS), U=U, Rall_v10_cols=[c for c in Rall.columns if c.endswith("_v10") or "_v10_" in c])
    out["R10"] = view(Rall, "v10") if name == "1999-2003" else None
    del Rall
    return out


def _cell(x):
    if isinstance(x, tuple) and len(x) == 3:
        return fmt_ci(*x)
    return "" if x is None else str(x)


def cross_period(M):
    banner("STABILITY ACROSS ENVIRONMENTS: the same measurements in each period, real market and NULL market (a relationship "
           "counts as stable only if it has the same sign and an interval excluding 0 in both real periods, and the null "
           "market does not show the same)")
    ps = [p for p in RUN_PERIODS if p in M and M[p]]
    if not ps:
        return

    def verdict(cells):
        fin = [c for c in cells if np.isfinite(c[0])]
        sig = [(d > 0) if (lo > 0 or hi < 0) else None for d, lo, hi in fin]
        s_ = [x for x in sig if x is not None]
        if not fin:
            return "not measured"
        if len(fin) < len(cells):
            return "measured in one period only" + (" (interval excludes 0 there)" if s_ else "")
        if len(s_) == len(cells) and len(set(s_)) == 1:
            return "stable"
        if len(set(s_)) > 1:
            return "REVERSES"
        if s_:
            return "one environment only"
        return "not found"

    nan3 = (np.nan,) * 3

    def measures(F):
        out = []
        for h in (63, 189):
            for k, lab in (("real", "A own E63 -> peers' later energy"), ("diff", "A real minus placebo peers"),
                           ("reverse", "A peers' past E63 -> stock's later energy")):
                out.append((f"{lab} ({h}s)", F.get("transmission", {}).get("main", {}).get(h, {}).get(k, nan3), False))
        for t_ in ("decoupling: independent leader", "converging: strong group (broad participation or crowding)",
                   "converging: weak group (common risk)", "decoupling: behind its group"):
            T = F.get("cohesion")
            c = T.at[t_, "_all"] if (T is not None and t_ in T.index and "_all" in T.columns and isinstance(T.at[t_, "_all"], tuple)) else nan3
            out.append((f"B {t_[:45]}: P(trend189) - stable", c, True))
        for x in ("c_earn", "c_jump", "c_on", "c_id"):
            for key, lab in ((("fwdE_189", x), "later own energy"), (("abs", x), "absolute 189 return")):
                out.append((f"C {x} -> {lab}", F.get("composition", {}).get(key, nan3), False))
        LL = F.get("leadlag")
        for pair in [f"{a} / {b}" for a, b in LL_PAIRS]:
            for k, lab in (("_f", "x leads y"), ("_b", "y leads x")):
                r = LL[(LL["pair"] == pair) & (LL["sample"] == "all")] if LL is not None and len(LL) else []
                out.append((f"D {pair}: {lab}", r.iloc[0][k] if len(r) else nan3, False))
        return out
    rows = []
    real = {p: measures(M[p]["FIND"]) for p in ps}
    null = {p: measures(M[p].get("FIND0") or {}) for p in ps}
    for i, (lab, _, pct) in enumerate(real[ps[0]]):
        cr = [real[p][i][1] for p in ps]
        cn = [null[p][i][1] for p in ps]
        f = (lambda c: fmt_ci(*c, pct=True) if np.isfinite(c[0]) else "") if pct else (lambda c: fmt_ci(*c) if np.isfinite(c[0]) else "")
        r = dict(measure=lab, **{p: f(c) for p, c in zip(ps, cr)}, verdict=verdict(cr))
        if any(M[p].get("FIND0") for p in ps):
            r.update({f"NULL {p}": f(c) for p, c in zip(ps, cn)})
            r["null verdict"] = verdict(cn)
            sr = [np.sign(c[0]) for c in cr if np.isfinite(c[0]) and (c[1] > 0 or c[2] < 0)]
            sn = [np.sign(c[0]) for c in cn if np.isfinite(c[0]) and (c[1] > 0 or c[2] < 0)]
            if r["verdict"] in ("stable", "one environment only") and sn and set(sn) & set(sr):
                r["verdict"] += ", ALSO IN NULL (method artefact)"
        rows.append(r)
    for v in MECH:
        cells = []
        for p in ps:
            T5 = M[p].get("T5", {})
            cells.append((T5[189].at[v, "_d"], T5[189].at[v, "_lo"], T5[189].at[v, "_hi"]) if 189 in T5 and v in T5[189].index else nan3)
        rows.append(dict(measure=f"T5 matched trend-fail difference (189s): {v}", **{p: _cell(c) for p, c in zip(ps, cells)},
                         verdict=verdict(cells)))
    T = pd.DataFrame(rows).fillna("")
    print(T.to_string(index=False))
    print("\nOnsets: first separation of 9-month continuation from failure (weeks from the actionable onset), by period (NULL in "
          "brackets):")
    sep = {}
    for p in ps:
        on = M[p]["FIND"].get("onsets", {}).get("act_189") or {}
        on0 = (M[p].get("FIND0") or {}).get("onsets", {}).get("act_189") or {}
        sep[p] = {v: ("" if d["first_sep"] is None else f"{d['first_sep']:+d}w") +
                  (f" ({'' if on0.get(v, {}).get('first_sep') is None else '%+dw' % on0[v]['first_sep']})" if on0 else "")
                  for v, d in on.items()}
    print(pd.DataFrame(sep).to_string())
    print("\nLeaders, followers, independent movers: P(9-month relative trend) and peers' later energy, by period:")
    for p in ps:
        for lab, F in (("real", M[p]["FIND"]), ("NULL", M[p].get("FIND0") or {})):
            T3 = F.get("leaders", {}).get("table")
            if T3 is not None and len(T3):
                print(f"  {p} {lab}: " + "; ".join(f"{c.split(' (')[0]} {T3.at[c, 'P_trend189']:.3f} (n {int(T3.at[c, 'onsets'])}), "
                                                   f"peers {T3.at[c, 'peers fwdE63']}" for c in T3.index))
    M["stability"] = T


def main():
    global M1
    print(f"{VERSION}\nperiods {RUN_PERIODS}; horizons {OUT_H}; emerging q {EMERGING_Q}; trend q {TREND_Q} with relative drawdown <= "
          f"{TREND_DD} of the gain; study population: U_broad, price >= {MIN_PRICE}, raw dollar volume >= {MIN_DV:,.0f}, "
          f"{MIN_HIST} sessions of history, a real trade within {STALE_MAX} sessions")
    t_main = _time.time()
    cal_f, spy = calendar()
    k_off = warmup_offset(cal_f)
    M1 = {}
    for name in RUN_PERIODS:
        try:
            M1[name] = run_period(name, cal_f, k_off)
        except StopRun as e_:
            print(f"PERIOD {name} STOPPED: {e_}")
        except Exception:
            print(f"PERIOD {name} FAILED (reported; other periods continue):\n" + traceback.format_exc())
        if name != RUN_PERIODS[-1]:
            for k_ in ("S", "A"):
                B_CUR.pop(k_, None) if isinstance(B_CUR, dict) else None
            M1D11.pop(name, None)                       # the period's bars too (a re-run reloads them)
            try:
                _gc.collect()
            except Exception:
                pass
            print(f"   memory released after {name} (peak so far {rss_mb():,.0f} MB)")
    _safe("STABILITY", cross_period, M1)
    print(f"\nTotal {_time.time() - t_main:,.0f} s. Everything stays in this notebook as M1[period] (R: observation record, C: "
          "outcome classes, EPS: episodes, FIND: dynamics results, FIND0: the null market's; R10 the v1.0 view for 1999-2003). " +
          ("show_stock is available only with NULL_RUN = False (the null pass releases the states). " if NULL_RUN else
           "The last period's states are in B_CUR: show_stock(\"TICKER or full id\", \"YYYY-MM-DD\"). ") +
          "Nothing was written anywhere.")
    return M1


M1 = {}
if IN_QC:
    try:
        M1 = main()
    except StopRun as e_:
        print("M-001 STOPPED: " + str(e_))
