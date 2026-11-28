# %% [13] MAIN
def t_coverage(R, C, EWcov, DL, U):
    banner("T1  COVERAGE: populations, observation rows, outcomes, delisted names, earnings dates")
    em = C["emerging"].astype(bool)
    D = R.assign(emerging=em, trend189=C["trend_189"], fail189=C["fail_189"], year=R["date"].dt.year)
    g = D.groupby("year")
    T = pd.DataFrame({"weekly_dates": g["t"].nunique(), "rows": g.size(), "names": g["col"].nunique(),
                      "in_U_rel": g["in_rel"].mean(), "in_CYP_U_trade": g["in_trade"].mean(),
                      "emerging_rows": g["emerging"].sum(), "P_trend189_emerging": g.apply(lambda x: np.nanmean(x["trend189"][x["emerging"]])),
                      "P_fail189_emerging": g.apply(lambda x: np.nanmean(x["fail189"][x["emerging"]])),
                      "complete_252": g["complete_252"].mean(), "stopped_trading_252": g["delisted_252"].mean(),
                      "rows_with_earnings_in_63": g["earn_63"].apply(lambda x: float((x.notna() & (x != 0)).mean()))})
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    print(f"Earnings dates: {EWcov}. QC delisting events for {len(DL)} securities; names that stop trading inside an outcome "
          "window keep their last price (no assumed loss) and are flagged. Intraday data are not used in M-001 (daily first).")
    MEAS["coverage"] = dict(rows=len(R), names=int(R["col"].nunique()), emerging=int(em.sum()), earnings=EWcov)


def measurements(t_total):
    banner("MEASUREMENTS")
    for lab, s, m in MEAS.get("stages", []):
        print(f"   {lab:40s} {s:9,.1f} s   {m:8,.0f} MB")
    print(f"   total {t_total:,.0f} s; peak memory {rss_mb():,.0f} MB")
    for k in ("names", "data_gaps", "coverage"):
        if k in MEAS:
            print(f"{k}: {MEAS[k]}")


def _safe(label, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception:
        print(f"{label} FAILED (reported; the other tables continue):\n" + traceback.format_exc())
        return None


def main():
    global M1
    print(f"{VERSION}\nobservation dates {OBS_FROM} to {OBS_TO} (weekly); horizons {OUT_H}; emerging q {EMERGING_Q}; trend q "
          f"{TREND_Q} with relative drawdown <= {TREND_DD} of the gain; study population: U_broad, price >= {MIN_PRICE}, dollar "
          f"volume >= {MIN_DV:,.0f}, {MIN_HIST} sessions of history")
    t_main = _time.time()
    MEAS.clear()
    with stage("CALENDAR AND POPULATIONS  snapshots, U_broad, U_rel, CYP U_trade"):
        cal_f, spy = calendar()
        k_off = warmup_offset(cal_f)
        cal = cal_f[(cal_f >= pd.Timestamp(DATA_START)) & (cal_f <= pd.Timestamp(DATA_END))]
        U = universes(cal_f, cal, k_off)
    with stage("BARS  adjusted daily bars, delisting events, earnings dates"):
        D0 = globals().get("M1_DATA") or {}
        dkey = (str(DATA_START), str(DATA_END), tuple(U["sids"]))
        if D0.get("key") == dkey:
            A, DL, EW, EWcov = D0["A"], D0["DL"], D0["EW"], D0["EWcov"]
            MEAS["data_gaps"] = D0["gaps"]
            print("   bars, delisting events and earnings dates reused from this notebook session")
        else:
            A = all_bars(U, cal)
            DL, note = load_delistings(U["syms"], U["sids"], DATA_START, DATA_END)
            MEAS["data_gaps"]["delisting_events"] = f"{len(DL)} securities ({note})"
            EW, EWcov = load_earnings(U, cal)
            globals()["M1_DATA"] = dict(key=dkey, A=A, DL=DL, EW=EW, EWcov=EWcov, gaps=MEAS["data_gaps"])
    with stage("STATES  factors, loadings, energy layers, peers and cohesion, market state, liquidity, phases"):
        S = states(U, A, cal)
        S["EW_ok"] = bool((EW >= 0).any())
        dlrow = np.full(len(U["sids"]), 10 ** 6)
        for sid, ds in DL.items():
            j = U["col"].get(sid)
            if j is not None and len(ds):
                dlrow[j] = int(np.searchsorted(cal.values, np.datetime64(ds[0]), side="right")) - 1
        S["DLROW"] = dlrow
        S["sig_ff"] = pd.DataFrame(S["sig"]).ffill().to_numpy()
        S["beta_ff"] = pd.DataFrame(S["beta"]).ffill().to_numpy()
        S["cload_ff"] = pd.DataFrame(S["cload"]).ffill().to_numpy()
    with stage("RECORDS  weekly observation record and the retrospective episode record"):
        R = observation_record(S, A, U, cal, EW)
        EPS = {}
        for th in EP_THETA:
            t0 = _time.time()
            EPS[th] = episodes(S, A, cal, th)
            print(f"   episodes theta {th}: {len(EPS[th]):,} upswings, {int(EPS[th]['trend'].sum()) if len(EPS[th]) else 0:,} trend "
                  f"episodes ({_time.time() - t0:.0f}s)")
    M1 = dict(cal=cal, U=U, A=A, S=S, EW=EW, R=R, EPS=EPS, DL=DL)
    with stage("FINDINGS  tables and figures"):
        C = classify(R)
        M1["C"] = C
        _safe("T1", t_coverage, R, C, EWcov, DL, U)
        _safe("T2", t_episodes, EPS, cal)
        M1["T3"] = _safe("T3", t_event_time, EPS, S, A, EW, cal)
        res4 = _safe("T4", t_conditional, R, C)
        M1["T5"] = _safe("T5", t_matched, R, C) or {}
        M1["T6"] = _safe("T6", t_interactions, R, C)
        M1["T7"] = _safe("T7", t_propagation, R, S, cal)
        _safe("T8", t_decoupling, R, C)
        _safe("T9", t_sensitivity, R)
        _safe("T10", t_representative, R, C)
        if res4 is not None:
            M1["T4"] = res4[0]
            _safe("T11", t_findings, res4[1], M1["T5"])
    measurements(_time.time() - t_main)
    print("\nEverything stays in this notebook as M1 (R: observation record, EPS: episodes, S: states). Inspect any stock with "
          "show_stock(\"TICKER\", \"YYYY-MM-DD\"). Nothing was written anywhere.")
    return M1


M1 = {}
if IN_QC:
    try:
        M1 = main()
    except StopRun as e_:
        print("M-001 STOPPED: " + str(e_))
