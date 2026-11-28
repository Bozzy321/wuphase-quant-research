# %% [11] PART B JOINT PATH ENGINE: synchronised 21-session blocks of matured history chosen by the market state
def path_inputs(S, A):
    """global arrays the generator draws from (rel columns): standardised shocks e* = z/sigma - drift (the drift filter's
    prediction, so the source's own drift is removed), bar shapes log(H/C)/sigma and log(L/C)/sigma on traded bars"""
    with np.errstate(all="ignore"):
        es = (S["z"] / S["sig"]) - S["mu_pred_MS"]
        C = A["C"][:, S["relc"]].astype(float)
        R = A["REAL"][:, S["relc"]]
        hs = np.where(R, np.log(A["H"][:, S["relc"]] / C), np.nan) / S["sig"]
        ls = np.where(R, np.log(A["L"][:, S["relc"]] / C), np.nan) / S["sig"]
    hs = np.where(np.isfinite(hs) & (hs >= 0), np.minimum(hs, 8.0), np.nan)
    ls = np.where(np.isfinite(ls) & (ls <= 0), np.maximum(ls, -8.0), np.nan)
    S["ES"] = es.astype(np.float32)
    S["HS"], S["LS"] = hs.astype(np.float32), ls.astype(np.float32)
    t_lim = int(np.argmax(np.asarray(S["years"]) == PILOT_YEAR)) - 1      # medians from sessions before the pilot year only
    S["HS_med"], S["LS_med"] = float(np.nanmedian(hs[:t_lim])), float(np.nanmedian(ls[:t_lim]))
    S["sig_ff"] = pd.DataFrame(S["sig"]).ffill().to_numpy()
    S["beta_ff"] = pd.DataFrame(S["beta"]).ffill().to_numpy()
    S["cload_ff"] = pd.DataFrame(S["cload"]).ffill().to_numpy()
    S["blockok"] = (pd.DataFrame(np.isfinite(es).astype(float)).rolling(BLOCK).sum().shift(-BLOCK).to_numpy() >= 18)
    # blockok[s, j]: at least 18 of the shocks s+1..s+21 exist for column j


def kernel(S, t, n_scen, rng):
    """origins s (s + MATURE <= t) and the chained block origins of each scenario. First block: kernel on the distance
    between the market state at s and at t; next block: kernel between the state at the end of the previous block
    (s + 21) and s'. Gaussian kernel, bandwidth = median distance from the current state (fixed rule); states scaled by
    their point-in-time standard deviation at t."""
    lev, sd = S["m_level"], S["m_sd"][t]
    t0 = int(S["t_state_from"])
    orig = np.arange(t0, t - MATURE + 1)
    ok = np.isfinite(lev[orig]).all(1) & np.isfinite(lev[orig + BLOCK]).all(1)
    orig = orig[ok]
    if not np.isfinite(sd).all() or not np.isfinite(lev[t]).all():
        sd = np.nanstd(lev[orig], axis=0)
    sd = np.where(sd > 1e-9, sd, 1.0)
    Z = lev[orig] / sd
    d0 = np.sqrt((((Z - lev[t] / sd)) ** 2).sum(1))
    bw = max(float(np.median(d0)), 1e-6)
    w0 = np.exp(-0.5 * (d0 / bw) ** 2)
    w0 /= w0.sum()
    Zn = lev[orig + BLOCK] / sd
    D2 = np.maximum((Zn ** 2).sum(1)[:, None] + (Z ** 2).sum(1)[None, :] - 2.0 * Zn @ Z.T, 0.0)
    W = np.exp(-0.5 * D2 / bw ** 2)
    W /= W.sum(1, keepdims=True)
    CW = np.cumsum(W, axis=1)
    nb = H_MAX // BLOCK
    sidx = np.zeros((n_scen, nb), np.int64)
    sidx[:, 0] = np.minimum(np.searchsorted(np.cumsum(w0), rng.random(n_scen)), len(orig) - 1)
    for j in range(1, nb):
        u = rng.random(n_scen)
        prev = sidx[:, j - 1]
        sidx[:, j] = np.array([min(int(np.searchsorted(CW[p], uu)), len(orig) - 1) for p, uu in zip(prev, u)])
    so = orig[sidx]                                              # (n_scen, nb) block origins (session indices)
    Dt = (so[:, :, None] + 1 + np.arange(BLOCK)[None, None, :]).reshape(n_scen, nb * BLOCK)
    ess = 1.0 / float((w0 ** 2).sum())
    return so, Dt, ess, len(orig)


def donors_for(S, t, cols, s, need, used_global):
    """donor columns at origin s for the target columns `need` (indices into cols): same sector, in U_rel at s, block
    data present, nearest on (beta, sector loading, log sigma, 63-session own energy) standardised across the pool; a
    donor is used at most once per block. Returns {target index: donor column or -1}."""
    relc = S["relc"]
    out = {}

    def fv(tt, cc):
        with np.errstate(all="ignore"):
            return np.column_stack([S["beta_ff"][tt, cc], S["cload_ff"][tt, cc], np.log(S["sig_ff"][tt, cc]),
                                    energy(S, "MS", 63, tt, cc)])
    cache = S.setdefault("_donor_pool", {})
    if s not in cache:
        pool = np.nonzero(S["blockok"][s] & S["REL"][s, relc])[0]
        if len(pool):
            Fp = fv(s, pool)
            mu, sd = np.nanmean(Fp, 0), np.nanstd(Fp, 0) + 1e-9
            cache[s] = (pool, np.nan_to_num((Fp - mu) / sd), mu, sd, S["SEC"][s, relc[pool]])
        else:
            cache[s] = None
    if cache[s] is None:
        return {i: -1 for i in need}
    pool, Fp, mu, sd, secp = cache[s]
    used = set()
    for i in need:
        c = cols[i]
        ft = np.nan_to_num((fv(t, np.array([c]))[0] - mu) / sd)
        sec = S["SEC"][t, relc[c]]
        cand = np.nonzero(secp == sec)[0] if sec > 0 else np.arange(len(pool))
        cand = np.array([k for k in cand if pool[k] not in used and pool[k] != c], np.int64)
        if not len(cand):
            cand = np.array([k for k in range(len(pool)) if pool[k] not in used and pool[k] != c], np.int64)
        if not len(cand):
            out[i] = -1
            continue
        k = cand[int(np.argmin(((Fp[cand] - ft) ** 2).sum(1)))]
        used.add(pool[k])
        out[i] = int(pool[k])
    return out


def simulate(S, A, cal, ETF, t, cols, is_entry, is_hold, theta, Mdl, rates, n_scen, rng, keep_e1=False):
    """Joint scenarios for the names `cols` (rel columns) on decision date t. Returns per-name entry and holding
    statistics, the K shared 63-session returns, and approximation counts."""
    relc = S["relc"]
    so, Dt, ess, n_orig = kernel(S, t, n_scen, rng)
    nb = so.shape[1]
    Hh = nb * BLOCK
    n = len(cols)
    # sources: own history where the block exists, else a donor (lends shocks and bar shapes only)
    SRC = np.tile(cols[:, None, None], (1, n_scen, nb)).astype(np.int64)
    n_donor, n_none = 0, 0
    for s in np.unique(so):
        own = S["blockok"][s, cols]
        need = [i for i in range(n) if not own[i]]
        if not need:
            continue
        dmap = donors_for(S, t, cols, s, need, None)
        m = (so == s)
        for i, d in dmap.items():
            SRC[i][m] = d
            n_donor += int(m.sum())
            n_none += int(m.sum()) if d < 0 else 0
    draw_of = np.arange(n_scen) % DRAWS
    X = features(S, A, t, cols)
    dd = np.zeros((DRAWS, n, 3))
    if Mdl is not None:
        for q, k in enumerate(("d1", "d2", "d3")):
            if k in Mdl["draws"]:
                for b in range(DRAWS):
                    dd[b, :, q] = _pred(Mdl["draws"][k][b], X, False)
    dd = np.clip(np.nan_to_num(dd), -0.2, 0.2)
    seg = np.where(np.arange(Hh) < 21, 0, np.where(np.arange(Hh) < 63, 1, 2))
    sig = S["sig_ff"][t, cols]
    bta, cld = np.nan_to_num(S["beta_ff"][t, cols], nan=1.0), np.nan_to_num(S["cload_ff"][t, cols])
    sec = S["SEC"][t, relc[cols]]
    c0 = A["C"][t, relc[cols]].astype(float)
    atr0 = S["IND"]["ATR"][t, cols]
    FM = np.nan_to_num(S["fM"][Dt])
    # ETF paths (shared): historical ETF returns on the same dates, from today's real close
    Tn = len(cal)
    ebad = {}
    for tk_, c in ETF.items():
        with np.errstate(all="ignore"):
            er = np.nan_to_num(np.log(c[Dt] / c[Dt - 1]))
        sc_ = c[t] * np.exp(np.cumsum(er, axis=1))
        tail = np.tile(c[max(0, t - 199):t + 1], (n_scen, 1))
        if tail.shape[1] < 200:
            tail = np.concatenate([np.full((n_scen, 200 - tail.shape[1]), np.nan), tail], axis=1)
        s_, n_ = _tail_sum(np.concatenate([tail, sc_], axis=1), 200)
        with np.errstate(invalid="ignore"):
            ebad[tk_] = (n_ == 200) & (sc_ < 0.98 * s_ / 200.0)
    dnall = np.array([dnum(x) for x in cal])
    ext = np.r_[dnall, dnall[-1] + 1 + np.arange(Hh + 2) * 7 / 5]
    dn = ext[t + 1:t + 2 + Hh]
    res = []
    for i in range(n):
        if not (np.isfinite(sig[i]) and np.isfinite(c0[i]) and np.isfinite(atr0[i]) and atr0[i] > 0):
            res.append(None)
            continue
        src = np.repeat(SRC[i], BLOCK, axis=1)                    # (n_scen, Hh)
        ok = src >= 0
        srcc = np.maximum(src, 0)
        E = np.where(ok, S["ES"][Dt, srcc], 0.0)
        E = np.nan_to_num(E)
        HS = np.where(ok, S["HS"][Dt, srcc], np.nan)
        LS = np.where(ok, S["LS"][Dt, srcc], np.nan)
        HS = np.where(np.isfinite(HS), HS, S["HS_med"])
        LS = np.where(np.isfinite(LS), LS, S["LS_med"])
        FS = S["FSEC"][Dt, sec[i]] if sec[i] < S["FSEC"].shape[1] else np.zeros_like(FM)
        drift = dd[draw_of][:, i, :][:, seg]                     # (n_scen, Hh)
        r = bta[i] * FM + cld[i] * FS + sig[i] * (E + drift)
        C = c0[i] * np.exp(np.cumsum(r, axis=1))
        Hb = C * np.exp(sig[i] * HS)
        Lb = C * np.exp(sig[i] * LS)
        j = relc[cols[i]]
        tail_c = A["C"][max(0, t - 199):t + 1, j].astype(float)
        tail_c = np.r_[np.full(200 - len(tail_c), np.nan), tail_c]
        lo2 = max(1, t - 19)
        cc_ = A["C"][lo2 - 1:t + 1, j].astype(float)
        hh_, ll_ = A["H"][lo2:t + 1, j].astype(float), A["L"][lo2:t + 1, j].astype(float)
        trr = np.fmax(hh_ - ll_, np.fmax(np.abs(hh_ - cc_[:-1]), np.abs(ll_ - cc_[:-1])))
        tail_tr = np.r_[np.full(20 - len(trr), np.nan), trr]
        # delisting hazard on the simulated state (distress: raw price under 5 dollars or 70% below the 252-session high)
        mx0 = np.nanmax(A["C"][max(0, t - 251):t + 1, j].astype(float))
        runmax = np.maximum(mx0, np.maximum.accumulate(C, axis=1))
        distress = (C * S["RATIO"][t, cols[i]] < 5.0) | (C < 0.3 * runmax)
        hz = np.where(distress, rates["distress"], rates["normal"])
        hit = rng.random(C.shape) < hz
        dl = np.where(hit.any(1), hit.argmax(1) + 1, Hh + 10)
        etf = SECTOR_TO_ETF.get(int(sec[i]))
        eb = ebad[etf] if etf in ebad else None
        out = dict(col=int(cols[i]), n_delist=int((dl <= Hh).sum()), donor_share=float((SRC[i] != cols[i]).mean()))
        k63 = np.minimum(dl, 63) - 1
        out["X63"] = np.log(C[np.arange(n_scen), k63] / c0[i])
        if keep_e1:
            out["X21"] = np.log(C[np.arange(n_scen), np.minimum(dl, 21) - 1] / c0[i])
            prevc = np.concatenate([np.full((n_scen, 1), c0[i]), C[:, :20]], axis=1)
            trs = np.fmax(Hb[:, :21] - Lb[:, :21], np.fmax(np.abs(Hb[:, :21] - prevc[:, :21]), np.abs(Lb[:, :21] - prevc[:, :21])))
            out["tr21"] = trs.mean(1) / atr0[i]
        P1 = np.full(n_scen, c0[i])
        if is_entry[i]:
            xd, xp, why, _ = cyp_exit(C, Hb, Lb, P1, np.tile(tail_c, (n_scen, 1)), np.tile(tail_tr, (n_scen, 1)),
                                      C[:, 0] - 4.0 * atr0[i], dn, "entry", eb, dl)
            ep = C[:, 0]
            ret = xp / ep - 1 - COST * (1 + xp / ep)
            R = (xp - ep) / (4.0 * atr0[i]) - COST * (ep + xp) / (4.0 * atr0[i])
            fp = np.array([ret[draw_of == b].mean() > 0 for b in range(DRAWS)]).mean()
            lw = (R >= theta) if np.isfinite(theta) else np.full(n_scen, np.nan)
            pay = np.maximum(R - theta, 0.0) if np.isfinite(theta) else np.full(n_scen, np.nan)
            out["E"] = np.array([ret.mean(), (ret ** 2).mean(), np.quantile(ret, 0.05), np.quantile(ret, 0.5),
                                 np.quantile(ret, 0.95), ((why == "S") & (xd <= 21)).mean(), ((why == "S") & (xd <= 63)).mean(),
                                 np.mean(lw), np.std(lw) / np.sqrt(n_scen), np.mean(pay), np.std(pay) / np.sqrt(n_scen), fp, R.mean()])
            out["E_why"] = pd.Series(why).value_counts().to_dict()
            out["E_R"] = R if keep_e1 else None
        if is_hold[i]:
            G = len(HOLD_GRID)
            CC, HH, LL = np.tile(C, (G, 1)), np.tile(Hb, (G, 1)), np.tile(Lb, (G, 1))
            st0 = np.repeat(np.array([c0[i] - g * atr0[i] for g in HOLD_GRID]), n_scen)
            xd, xp, why, _ = cyp_exit(CC, HH, LL, np.full(G * n_scen, c0[i]), np.tile(tail_c, (G * n_scen, 1)),
                                      np.tile(tail_tr, (G * n_scen, 1)), st0, dn, "hold", None, np.tile(dl, G))
            ret = (xp / CC[:, 0] - 1).reshape(G, n_scen)
            hst = []
            for g in range(G):
                fp = np.array([ret[g][draw_of == b].mean() > 0 for b in range(DRAWS)]).mean()
                hst.append([ret[g].mean(), (ret[g] ** 2).mean(), fp, np.quantile(ret[g], 0.05)])
            out["H"] = np.array(hst)
            out["H_ref"] = (c0[i], atr0[i])
        res.append(out)
    return res, dict(ess=ess, n_orig=n_orig, donor_blocks=n_donor, no_source_blocks=n_none, unique_origins=int(len(np.unique(so))),
                     paths=n * n_scen * Hh)


# %% [12] DAILY ROWS FOR THE PILOT YEAR, E1 FORECAST EVALUATION, TAIL STABILITY
def pilot_dates(cal):
    yrs = cal.year
    first = int(np.argmax(yrs == PILOT_YEAR))
    last = int(np.nonzero(yrs == PILOT_YEAR)[0][-1])
    return list(range(first - 1, last + 1))                     # the last 2002 session is the first signal bar


def run_rows(S, A, U, cal, ETF, EB, DL, COH, MODELS):
    dates = pilot_dates(cal)
    rng = np.random.default_rng(SEED + 1)
    relc = S["relc"]
    TRDp = S["TRD_P"][:, relc]
    candj, candt = cyp_candidates(A, S, TRDp)
    cand_by_t = defaultdict(list)
    for j, t in zip(candj, candt):
        cand_by_t[int(t)].append(int(j))
    E_rows, H_rows, K_rows, E1 = [], [], [], []
    live = []                                                    # (col, signal t, exit fill session) of entry rows
    last_sim = {}                                                # col -> (session, close, phase) of its last scenario row
    stats = defaultdict(float)
    t_all = _time.time()
    for n_d, t in enumerate(dates):
        Mdl = model_at(MODELS, t)
        rates = delisting_rates(DL, U, S, A, cal, t)
        theta, n_coh = threshold_at(COH, cal, t)
        cyp_c = sorted(set(cand_by_t.get(t, [])))
        # early candidates: U_trade, BASE or PULLBACK, above SMA200, not breaking out; top EARLY_TOP by formation hazard
        ph = S["phase"][t]
        c_ = A["C"][t, relc].astype(float)
        with np.errstate(invalid="ignore"):
            el = np.nonzero(TRDp[t] & np.isin(ph, (PH["BASE"], PH["PULLBACK"])) & (c_ > S["IND"]["SMA"][t]) &
                            (c_ <= S["IND"]["HHP"][t]))[0]
        early = []
        if len(el) and Mdl is not None and "form21" in Mdl["haz"]:
            pz = _pred(Mdl["haz"]["form21"], features(S, A, t, el), True)
            order = np.argsort(-pz)[:EARLY_TOP]
            early = [int(el[k]) for k in order if int(el[k]) not in cyp_c]
            stats["early_pool"] += len(el)
        # possibly held: an entry row (CYP or early) of the pilot period whose CYP-managed real outcome has not exited by
        # the next close. Scenario rows for every possibly-held name (the shared-risk term needs them) and holding rows
        # for those whose oldest live entry is at least HOLD_MIN_SESSIONS old (WuPhase exits need 60 days); both are
        # refreshed when the last row is REFRESH_SESSIONS old, the price moved more than REFRESH_ATR ATR, or the phase changed.
        held = {}
        for c, ts, xi in live:
            if ts + 1 <= t and xi > t:
                held[c] = min(held.get(c, ts), ts)
        due = []
        for c in held:
            ls_ = last_sim.get(c)
            cl, at_, pz_ = float(A["C"][t, relc[c]]), S["IND"]["ATR"][t, c], int(S["phase"][t, c])
            if ls_ is None or t - ls_[0] >= REFRESH_SESSIONS or pz_ != ls_[2] or \
                    (np.isfinite(at_) and at_ > 0 and abs(cl - ls_[1]) > REFRESH_ATR * at_):
                due.append(c)
        aged = {c for c, ts in held.items() if t - (ts + 1) >= HOLD_MIN_SESSIONS}
        names = sorted(set(cyp_c) | set(early) | set(held))       # every possibly-held name gets today's scenario vector
        stats["possibly_held"] += len(held)
        stats["held_refreshed"] += len(due)
        if not names:
            continue
        cols = np.array(names, np.int64)
        is_e = np.isin(cols, cyp_c + early)
        is_h = np.isin(cols, sorted(aged & (set(due) | set(cyp_c) | set(early))))
        t1 = _time.time()
        res, ap = simulate(S, A, cal, ETF, t, cols, is_e, is_h, theta, Mdl, rates, N_SCEN, rng, keep_e1=True)
        stats["sim_seconds"] += _time.time() - t1
        stats["paths"] += ap["paths"]
        stats["donor_blocks"] += ap["donor_blocks"]
        stats["no_source_blocks"] += ap["no_source_blocks"]
        stats["blocks"] += len(cols) * N_SCEN * (H_MAX // BLOCK)
        stats["ess"] += ap["ess"]
        stats["days"] += 1
        new_e = []
        for k, r in enumerate(res):
            if r is None:
                stats["rows_without_inputs"] += 1
                continue
            sid = U["sids"][relc[r["col"]]]
            K_rows.append((t, sid, r["X63"][:K_SHARED]))
            if "H" in r or "E" in r:
                last_sim[r["col"]] = (t, float(A["C"][t, relc[r["col"]]]), int(S["phase"][t, r["col"]]))
            if "E" in r:
                ek = 1 if r["col"] in early else 0
                E_rows.append((t, sid, ek, r["E"]))
                E1.append(dict(t=t, col=r["col"], early=ek, theta=theta, n_coh=n_coh, mu=r["E"][0], q05=r["E"][2],
                               q95=r["E"][4], ps21=r["E"][5], ps63=r["E"][6], lw=r["E"][7], lw_se=r["E"][8], lwpay=r["E"][9],
                               fpos=r["E"][11], muR=r["E"][12], X21=r["X21"], tr21=r["tr21"], n_delist=r["n_delist"],
                               donor=r["donor_share"]))
                new_e.append(r["col"])
            if "H" in r:
                H_rows.append((t, sid, r["H_ref"], r["H"]))
        if new_e:
            o = outcome_rows(A, S, U, cal, DL, EB, np.array(new_e), np.full(len(new_e), t))
            for c, xi in zip(new_e, o["xi"]):
                live.append((c, t, int(xi)))
        if n_d % 21 == 0:
            el_ = _time.time() - t_all
            print(f"   {cal[t].date()}: {len(cyp_c)} CYP candidates, {len(early)} early, {len(held)} possibly held "
                  f"({len(due)} refreshed, {len(aged)} aged); "
                  f"rows so far E {len(E_rows):,} H {len(H_rows):,}; {el_:.0f}s ({el_ / (n_d + 1) * (len(dates) - n_d - 1):.0f}s left)")
    MEAS["engine"] = dict(decision_days=int(stats["days"]), sim_seconds=round(stats["sim_seconds"], 1),
                          stock_scenario_days=int(stats["paths"]),
                          throughput_per_s=int(stats["paths"] / max(stats["sim_seconds"], 1e-9)),
                          donor_block_share=stats["donor_blocks"] / max(stats["blocks"], 1),
                          no_source_block_share=stats["no_source_blocks"] / max(stats["blocks"], 1),
                          mean_kernel_ess=stats["ess"] / max(stats["days"], 1), rows_without_inputs=int(stats["rows_without_inputs"]),
                          entry_rows=len(E_rows), holding_rows=len(H_rows), scenario_rows=len(K_rows),
                          mean_possibly_held=stats["possibly_held"] / max(len(dates), 1),
                          mean_held_refreshed=stats["held_refreshed"] / max(len(dates), 1),
                          mean_early_pool=stats["early_pool"] / max(len(dates), 1))
    print("Engine: " + ", ".join(f"{k} {v:,.3f}" if isinstance(v, float) else f"{k} {v:,}" for k, v in MEAS["engine"].items()))
    return dict(dates=dates, E=E_rows, H=H_rows, K=K_rows, E1=E1)


def evaluate_e1(RW, S, A, U, cal, DL, EB, TR, MODELS):
    """E1 forecast evidence for the pilot year, kept separate from any portfolio result."""
    banner("E1 FORECAST EVALUATION (research evidence only; not portfolio evidence)")
    D = pd.DataFrame([{k: v for k, v in e.items() if k not in ("X21", "tr21")} for e in RW["E1"]])
    if not len(D):
        print("No entry rows.")
        return {}
    o = outcome_rows(A, S, U, cal, DL, EB, D["col"].to_numpy(), D["t"].to_numpy())
    D["R"], D["ret"], D["why"], D["xd"], D["complete"] = o["R"], o["ret"], o["why"], o["xd"], o["complete"]
    D = D[np.isfinite(D["ret"])]
    out = {}
    for lab, sub in (("all entry rows", D), ("CYP candidates", D[D["early"] == 0]), ("early candidates", D[D["early"] == 1])):
        if len(sub) < 10:
            continue
        ic = sub["mu"].rank().corr(sub["ret"].rank())
        lw_ok = sub[np.isfinite(sub["lw"]) & np.isfinite(sub["theta"])]
        hit = (lw_ok["R"] >= lw_ok["theta"]).astype(float)
        brier = float(((lw_ok["lw"] - hit) ** 2).mean()) if len(lw_ok) else np.nan
        brier0 = float(((0.05 - hit) ** 2).mean()) if len(lw_ok) else np.nan
        cov05 = float((sub["ret"] < sub["q05"]).mean())
        cov95 = float((sub["ret"] > sub["q95"]).mean())
        s21 = ((sub["why"] == "S") & (sub["xd"] <= 21)).astype(float)
        s63 = ((sub["why"] == "S") & (sub["xd"] <= 63)).astype(float)
        out[lab] = dict(rows=len(sub), mean_forecast_ret=sub["mu"].mean(), mean_realised_ret=sub["ret"].mean(),
                        rank_corr_mu_ret=ic, realised_large_winner_rate=float(hit.mean()) if len(hit) else np.nan,
                        mean_forecast_LW=float(lw_ok["lw"].mean()) if len(lw_ok) else np.nan, brier_LW=brier,
                        brier_LW_constant_005=brier0, below_q05=cov05, above_q95=cov95,
                        brier_stop21=float(((sub["ps21"] - s21) ** 2).mean()), brier_stop21_base=float(((s21.mean() - s21) ** 2).mean()),
                        brier_stop63=float(((sub["ps63"] - s63) ** 2).mean()), brier_stop63_base=float(((s63.mean() - s63) ** 2).mean()),
                        incomplete_outcomes=int((~sub["complete"]).sum()))
    print("Entry rows of the pilot year against their realised CYP-managed outcomes (real bars, same exit code):")
    print(pd.DataFrame(out).T.to_string(float_format=lambda v: f"{v:.4f}"))
    print("brier_*_base uses the realised rate of the same rows (an in-sample constant: a hard benchmark); brier_LW_constant_005"
          " uses 5%, the cohort rate that defines the threshold. below_q05 and above_q95 should be near 0.05.")
    D["quintile"] = pd.qcut(D["mu"].rank(method="first"), 5, labels=False) + 1
    D["hit"] = (D["R"] >= D["theta"]).astype(float)
    print("\nForecast mean return quintiles (1 lowest) against realised outcomes:")
    print(D.groupby("quintile").agg(rows=("ret", "size"), forecast_ret=("mu", "mean"), realised_ret=("ret", "mean"),
                                    forecast_LW=("lw", "mean"), realised_LW=("hit", "mean"))
          .to_string(float_format=lambda v: f"{v:+.4f}"))
    # joint coverage of the day's basket of entry-row names: synchronised scenarios against an independent generator
    jc = []
    rng = np.random.default_rng(SEED + 7)
    for t, g in pd.DataFrame(RW["E1"]).groupby("t"):
        if len(g) < 3 or t + 21 >= len(cal):
            continue
        X = np.vstack(g["X21"].to_list())
        real = []
        for c in g["col"]:
            j = S["relc"][c]
            a, b = float(A["C"][t, j]), float(A["C"][t + 21, j])
            real.append(np.log(b / a) if np.isfinite(a) and np.isfinite(b) else np.nan)
        real = np.array(real)
        if not np.isfinite(real).all():
            continue
        sync = X.mean(0)
        ind = np.array([x[rng.permutation(len(x))] for x in X]).mean(0)
        jc.append((t, real.mean() < np.quantile(sync, 0.05), real.mean() < np.quantile(ind, 0.05),
                   real.mean() > np.quantile(sync, 0.95), real.mean() > np.quantile(ind, 0.95)))
    if jc:
        J = np.array([x[1:] for x in jc], float)
        out["joint"] = dict(days=len(jc), sync_below_q05=J[:, 0].mean(), indep_below_q05=J[:, 1].mean(),
                            sync_above_q95=J[:, 2].mean(), indep_above_q95=J[:, 3].mean())
        print(f"\nJoint coverage, equal-weight basket of each day's entry-row names (at least 3), 21-session log return, "
              f"{len(jc)} days (overlapping windows, so far fewer independent observations):\n   below the 5% quantile: "
              f"synchronised scenarios {J[:, 0].mean():.3f}, independent generator {J[:, 1].mean():.3f}; above the 95% "
              f"quantile: synchronised {J[:, 2].mean():.3f}, independent {J[:, 3].mean():.3f} (target 0.05 each)")
    # ATR coverage: realised mean true range over the next 21 sessions inside the simulated 5-95% band
    inb, tot = 0, 0
    for e in RW["E1"]:
        t, j = e["t"], S["relc"][e["col"]]
        if t + 22 >= len(cal):
            continue
        h_, l_, c_ = (A[k][t + 1:t + 22, j].astype(float) for k in ("H", "L", "C"))
        pc = A["C"][t:t + 21, j].astype(float)
        tr = np.fmax(h_ - l_, np.fmax(np.abs(h_ - pc), np.abs(l_ - pc)))
        a0 = S["IND"]["ATR"][t, e["col"]]
        if not (np.isfinite(tr).all() and a0 > 0):
            continue
        v = tr.mean() / a0
        tot += 1
        inb += int(np.quantile(e["tr21"], 0.05) <= v <= np.quantile(e["tr21"], 0.95))
    out["atr_band_coverage"] = inb / max(tot, 1)
    print(f"ATR coverage: realised mean true range of the next 21 sessions inside the simulated 5-95% band on "
          f"{inb / max(tot, 1):.3f} of {tot} rows (target 0.90)")
    # hazards and drift on the pilot-year model rows (prequential: each row scored by the model of its month)
    hz_rows = []
    yrs = cal.year
    sel = np.nonzero(yrs[TR["t"]] == PILOT_YEAR)[0]
    for k in list(HZ) + list(DR):
        y = TR["Y"][k][sel]
        pr, base = np.full(len(sel), np.nan), np.full(len(sel), np.nan)
        for q, r in enumerate(sel):
            M = model_at(MODELS, TR["t"][r])
            if M is None:
                continue
            if k in HZ and k in M["haz"]:
                pr[q] = _pred(M["haz"][k], TR["X"][r:r + 1], True)[0]
                base[q] = M["base"][k]
            elif k in DR and k in M["drift"]:
                pr[q] = _pred(M["drift"][k], TR["X"][r:r + 1], False)[0]
                base[q] = M["base"][k]
        ok = np.isfinite(y) & np.isfinite(pr)
        if ok.sum() < 30:
            hz_rows.append(dict(model=k, rows=int(ok.sum())))
            continue
        if k in HZ:
            hz_rows.append(dict(model=k, rows=int(ok.sum()), realised_rate=y[ok].mean(), mean_forecast=pr[ok].mean(),
                                brier=((pr[ok] - y[ok]) ** 2).mean(), brier_L0_base=((base[ok] - y[ok]) ** 2).mean(),
                                rank_corr=pd.Series(pr[ok]).rank().corr(pd.Series(y[ok]).rank())))
        else:
            hz_rows.append(dict(model=k, rows=int(ok.sum()), realised_rate=y[ok].mean(), mean_forecast=pr[ok].mean(),
                                brier=((pr[ok] - y[ok]) ** 2).mean(), brier_L0_base=((base[ok] - y[ok]) ** 2).mean(),
                                rank_corr=pd.Series(pr[ok]).rank().corr(pd.Series(y[ok]).rank())))
    print("\nLifecycle hazards and the drift model on pilot-year model rows (U_rel names every 5th session; labels may be"
          " incomplete for the last weeks). brier = mean squared error; L0 = the training base rate or mean. For the drift"
          " rows (d1, d2, d3) the target is the mean standardised own return of the window:")
    print(pd.DataFrame(hz_rows).to_string(index=False, float_format=lambda v: f"{v:+.4f}"))
    out["hazards"] = hz_rows
    out["rows"] = D
    return out


def tail_stability(S, A, cal, ETF, RW, COH, MODELS, DL, U):
    banner("TAIL STABILITY  independent replicate scenario sets on sample entry rows (N = 200 x 5, 500, 1,000)")
    E = RW["E1"]
    if not E:
        return {}
    rng = np.random.default_rng(SEED + 3)
    pick = sorted(rng.choice(len(E), min(TAIL_ROWS, len(E)), replace=False))
    rows = []
    t0 = _time.time()
    for q in pick:
        e = E[q]
        t, c = e["t"], e["col"]
        Mdl = model_at(MODELS, t)
        rates = delisting_rates(DL, U, S, A, cal, t)
        theta = e["theta"]
        rep = []
        for n_, seed in [(200, k) for k in range(5)] + [(500, 11), (1000, 12)]:
            res, _ = simulate(S, A, cal, ETF, t, np.array([c]), np.array([True]), np.array([False]), theta, Mdl, rates, n_,
                              np.random.default_rng(SEED + 100 * q + seed))
            r = res[0]
            rep.append((n_, r["E"][7], r["E"][9], r["E"][2], r["E"][0]) if r is not None else (n_, np.nan, np.nan, np.nan, np.nan))
        R = np.array(rep, float)
        r200 = R[:5]
        lw_sd, pay_sd, q05_sd = np.nanstd(r200[:, 1]), np.nanstd(r200[:, 2]), np.nanstd(r200[:, 3])
        lw_m = np.nanmean(r200[:, 1])
        tol_lw = max(TAIL_TOL["lw"], TAIL_TOL["lw_rel"] * lw_m)
        rows.append(dict(date=cal[t].date(), name=U["tk"][S["relc"][c]], LW_200_mean=lw_m, LW_200_sd=lw_sd, LW_500=R[5, 1],
                         LW_1000=R[6, 1], LWpay_200_sd=pay_sd, q05_200_sd=q05_sd, q05_1000=R[6, 3], mu_200_sd=np.nanstd(r200[:, 4]),
                         within_tol=bool(lw_sd <= tol_lw and q05_sd <= TAIL_TOL["q05"])))
    T_ = pd.DataFrame(rows)
    print(T_.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    share = float(T_["within_tol"].mean())
    print(f"Rows within the pre-set tolerance (sd of LW across five N=200 sets <= max(0.02, 0.25 x LW) and sd of q05 <= "
          f"0.02): {share:.2f}. {_time.time() - t0:.0f}s. The decision layer does not use LW or q05; mu and m2 drive MPV.")
    MEAS["tail"] = dict(rows=len(T_), within_tolerance=share, mean_lw_sd=float(T_["LW_200_sd"].mean()),
                        mean_mu_sd=float(T_["mu_200_sd"].mean()))
    return T_
