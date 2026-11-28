# %% [16] MARKET STATE FILTER (OBS-001 build 6, _dlm_pass, unchanged; the fixed-discount member is used here)
def _dlm_pass(Y, delta, t_end):
    """Discount local linear trend (level, slope) with an unknown, slowly varying observation variance (West and
    Harrison), one discount for every observable. Innovations beyond K['clip'] standard deviations are clipped for
    the update and recorded as events. Missing values: prediction only. Filtered forward, never smoothed."""
    n, M_ = Y.shape
    m0, m1 = np.full(M_, np.nan), np.zeros(M_)
    C00, C01, C11 = np.zeros(M_), np.zeros(M_), np.zeros(M_)
    S, nS = np.zeros(M_), np.zeros(M_)
    out = {k: np.full((n, M_), np.nan) for k in ("f", "Q", "e", "z", "level", "slope", "sd")}
    out["event"] = np.zeros((n, M_), bool)
    beta, clip = K["dlm_var_beta"], K["clip"]
    for t in range(t_end + 1):
        y = Y[t]
        fin = np.isfinite(y)
        new = fin & ~np.isfinite(m0)
        if new.any():
            a_ = np.abs(y[new])
            m0[new], m1[new] = y[new], 0.0
            C00[new], C01[new], C11[new] = (a_ * 0.5 + 1e-6) ** 2, 0.0, (a_ * 0.05 + 1e-7) ** 2
            S[new], nS[new] = (a_ * 0.05 + 1e-6) ** 2, 1.0
        live = np.isfinite(m0)
        a0, a1 = m0 + m1, m1.copy()
        R00 = (C00 + 2 * C01 + C11) / delta
        R01 = (C01 + C11) / delta
        R11 = C11 / delta
        upd = fin & live & ~new
        Q = R00 + S
        e = y - a0
        with np.errstate(all="ignore"):
            z = e / np.sqrt(Q)
        out["f"][t] = np.where(live & ~new, a0, np.nan)
        out["Q"][t] = np.where(live & ~new, Q, np.nan)
        out["e"][t] = np.where(upd, e, np.nan)
        out["z"][t] = np.where(upd, z, np.nan)
        out["event"][t] = upd & (np.abs(z) > clip)
        u = np.nonzero(upd)[0]
        if len(u):
            sq = np.sqrt(Q[u])
            ec = np.clip(e[u], -clip * sq, clip * sq)
            nS[u] = beta * nS[u] + 1
            Snew = np.maximum(S[u] + (S[u] / nS[u]) * (ec * ec / Q[u] - 1), 1e-16)
            A0, A1 = R00[u] / Q[u], R01[u] / Q[u]
            r = Snew / S[u]
            m0[u] = a0[u] + A0 * ec
            m1[u] = a1[u] + A1 * ec
            C00[u] = r * (R00[u] - A0 * A0 * Q[u])
            C01[u] = r * (R01[u] - A0 * A1 * Q[u])
            C11[u] = r * (R11[u] - A1 * A1 * Q[u])
            S[u] = Snew
        rest = live & ~upd & ~new
        m0[rest], m1[rest] = a0[rest], a1[rest]
        C00[rest], C01[rest], C11[rest] = R00[rest], R01[rest], R11[rest]
        out["level"][t], out["slope"][t] = m0, m1
        out["sd"][t] = np.sqrt(np.maximum(C00, 0))
    return out


def dlm_run(Y, adaptive=False):
    """market state: the filtered level of each observable (fixed discount K['dlm_delta'] = 0.98; OBS-001's adaptive
    average over speeds is not used in the pilot)"""
    return _dlm_pass(Y, K["dlm_delta"], len(Y) - 1)


# %% [17] MAIN
def measurements(t_total):
    banner("MEASUREMENTS (what build 1 costs and covers; read before any expansion)")
    print("Stages (seconds, peak memory MB):")
    for lab, s, m in MEAS.get("stages", []):
        print(f"   {lab:40s} {s:9,.1f} s   {m:8,.0f} MB")
    print(f"   total {t_total:,.0f} s; peak memory {rss_mb():,.0f} MB")
    for k in ("names", "data_gaps", "exit_engine_check", "engine", "tail", "storage", "table_nonfinite", "equivalence",
              "decisions"):
        if k in MEAS:
            print(f"{k}: {MEAS[k]}")


def main():
    print(f"{VERSION}\nconfig: N_SCEN {N_SCEN}, H {H_MAX}, block {BLOCK}, mature {MATURE}, K {K_SHARED}, draws {DRAWS}, cost "
          f"{COST}, early top {EARLY_TOP}, hold grid {HOLD_GRID}, seed {SEED}")
    t_main = _time.time()
    prev = globals().get("B1") or {}
    if REUSE_SESSION and prev.get("key") and prev.get("A") is not None and store_contains(prev["key"]):
        print(f"Reusing this notebook session's research results and the stored table {prev['key']} (set REUSE_SESSION = "
              "False to recompute).")
        runs, tag = run_lean(prev["key"], prev["fp"])
        R = report_lean(runs, tag, prev["cal"], prev["A"], prev["U"], prev.get("RW"))
        prev.update(runs=runs, R=R)
        measurements(_time.time() - t_main)
        return prev
    MEAS.clear()
    with stage("CALENDAR AND UNIVERSES  snapshots, U_obs, U_research, both CYP chains, U_rel"):
        cal_f, spy = calendar()
        k_off = warmup_offset(cal_f)
        cal = cal_f[(cal_f >= pd.Timestamp(DATA_START)) & (cal_f <= pd.Timestamp(DATA_END))]
        U = universes(cal_f, cal, k_off)
    with stage("BARS  adjusted daily bars of every name, sector ETFs, delisting events"):
        dkey = (VERSION, str(DATA_START), str(DATA_END), tuple(U["sids"]))
        D0 = globals().get("B1_DATA") or {}
        if REUSE_SESSION and D0.get("key") == dkey:
            A, ETF, EB, DL, note = D0["A"], D0["ETF"], D0["EB"], D0["DL"], D0["note"]
            MEAS["data_gaps"] = D0["gaps"]
            print("   bars, ETF closes and delisting events reused from this notebook session (same names and dates)")
        else:
            A = all_bars(U, cal)
            ETF = etf_closes(cal)
            EB = etf_bad_real(ETF, cal)
            DL, note = load_delistings(U["syms"], U["sids"], DATA_START, DATA_END)
            MEAS["data_gaps"]["delisting_events"] = f"{len(DL)} securities ({note})"
            globals()["B1_DATA"] = dict(key=dkey, A=A, ETF=ETF, EB=EB, DL=DL, note=note, gaps=MEAS["data_gaps"])
        print(f"   delisting events for {len(DL)} securities ({note})")
    with stage("PART A STATES"):
        S = states(U, A, cal)
        S["years"] = cal.year
        S["t_state_from"] = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(STATE_FROM))))
        distress_state(U, S, A, cal)
        path_inputs(S, A)
    with stage("MODELS  model rows, prequential hazards and drift model, reference cohort"):
        TR = training_rows(S, A, cal)
        dates = pilot_dates(cal)
        months = sorted({dates[0]} | {int(np.argmax((cal.year == PILOT_YEAR) & (cal.month == m))) for m in range(1, 13)})
        MODELS = fit_models(TR, cal, months)
        COH = cohort_pool(A, S, U, cal, DL, EB)
        if check_exit_engine(A, S, cal, EB, COH) == "FAIL":
            raise StopRun("the vectorised exit engine does not reproduce b0-C's replay of CYP's exits; nothing was written")
        th = [threshold_at(COH, cal, t) for t in (dates[0], dates[-1])]
        print(f"   large-winner threshold theta (95th percentile of cohort R, trailing 5 years, matured): "
              f"{th[0][0]:+.2f} R on {th[0][1]:,} rows at the first decision date, {th[1][0]:+.2f} R on {th[1][1]:,} at the last")
    with stage("PART B ROWS  joint scenarios and stock-level rows for every decision date of the pilot year"):
        RW = run_rows(S, A, U, cal, ETF, EB, DL, COH, MODELS)
    with stage("E1 FORECAST EVALUATION AND TAIL STABILITY"):
        E1, TS = {}, None
        try:
            E1 = evaluate_e1(RW, S, A, U, cal, DL, EB, TR, MODELS)
        except Exception:
            print("E1 EVALUATION FAILED (reported, the run continues):\n" + traceback.format_exc())
        try:
            TS = tail_stability(S, A, cal, ETF, RW, COH, MODELS, DL, U)
        except Exception:
            print("TAIL STABILITY FAILED (reported, the run continues):\n" + traceback.format_exc())
    with stage("TABLE  encode, round-trip check, ObjectStore"):
        txt, fp, arr, hdr = encode_table(RW, cal)
        h2, a2 = decode_table(txt)
        same = all(np.array_equal(a2[k], arr[k]) for k in arr) and h2["dates"] == hdr["dates"] and h2["sids"] == hdr["sids"]
        print(f"   round trip through the LEAN decoder: {'identical' if same else 'DIFFERENT'}")
        if not same:
            raise StopRun("the table does not survive its own decoder; nothing was written")
        key = save_table(txt, fp)
    globals()["B1"] = dict(cal=cal, U=U, A=A, S=S, TR=TR, MODELS=MODELS, COH=COH, RW=RW, E1=E1, TS=TS, key=key, fp=fp)
    runs, tag = run_lean(key, fp)
    R = report_lean(runs, tag, cal, A, U, RW)
    globals()["B1"].update(runs=runs, R=R)
    measurements(_time.time() - t_main)
    return globals()["B1"]


if IN_QC:
    try:
        OUT = main()
    except StopRun as e_:
        print("BUILD 1 PILOT STOPPED: " + str(e_))
        try:
            measurements(_time.time() - T_START)
        except Exception:
            pass
