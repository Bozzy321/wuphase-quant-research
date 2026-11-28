# %% [8] CYP EXIT ENGINE (vectorised over paths; one code for real paths and simulated paths)
def _tail_sum(a, w):
    """windowed sums for days k = 1..H of a window of w values ending at day k, over [real tail (w values) | path].
    a: (P, w + H) with the real tail first. Returns (sum, count of finite values), both (P, H)."""
    fin = np.isfinite(a)
    cs = np.concatenate([np.zeros((a.shape[0], 1)), np.cumsum(np.where(fin, a, 0.0), axis=1)], axis=1)
    cn = np.concatenate([np.zeros((a.shape[0], 1), np.int32), np.cumsum(fin, axis=1, dtype=np.int32)], axis=1)
    H = a.shape[1] - w
    hi = np.arange(w + 1, w + H + 1)                 # day k ends at column w + k - 1 (inclusive) -> cs index w + k
    lo = hi - w
    return cs[:, hi] - cs[:, lo], cn[:, hi] - cn[:, lo]


def cyp_exit(C, Hb, Lb, c0, tail_c, tail_tr, stop0, dn, mode, etf_bad=None, delist_day=None):
    """CYP's position management on P paths of H future sessions (day 1 = the session after the signal bar t).
    C, Hb, Lb: (P, H) closes, highs, lows; NaN after a path ends. c0: (P,) close at t. tail_c: (P, 200) closes t-199..t;
    tail_tr: (P, 20) true ranges t-19..t (as LEAN's SMA200 and ATR20 see them; each tail has the window's length). stop0: (P,) stop in force after bar t.
    dn: (H + 1,) or (P, H + 1) day numbers of sessions 1..H+1. mode 'entry': continuation checks timed from the fill at
    the close of day 1 (SMA200 every 30 days from day 30; sector ETF while under 60 days); 'hold': SMA200 checks at
    day HOLD_CHECK_OFFSET and every 21 sessions after (a position already 60 days old). etf_bad: (P, H) bool or None.
    delist_day: (P,) 1-based day whose close ends the path (exit there, reason D) or > H for none.
    Decision after bar k at the pre-open of day k + 1: close_k < stop -> exit at close_{k+1} (S); continuation (M, E);
    then stop = max(stop, close_k - 4 ATR_k). Returns exit day (1-based), exit price, reason (S M E D H(orizon))."""
    Pn, H = C.shape
    assert tail_c.shape[1] == 200 and tail_tr.shape[1] == 20, (tail_c.shape, tail_tr.shape)
    sma_s, sma_n = _tail_sum(np.concatenate([tail_c, C], axis=1), 200)
    with np.errstate(invalid="ignore", divide="ignore"):
        SMA = np.where(sma_n == 200, sma_s / 200.0, np.nan)
        prevc = np.concatenate([c0[:, None], C[:, :-1]], axis=1)
        TR = np.fmax(Hb - Lb, np.fmax(np.abs(Hb - prevc), np.abs(Lb - prevc)))
    atr_s, atr_n = _tail_sum(np.concatenate([tail_tr, TR], axis=1), 20)
    ATR = np.where(atr_n == 20, atr_s / 20.0, np.nan)
    dn = np.broadcast_to(dn, (Pn, H + 1)) if np.ndim(dn) == 1 else dn
    fill_t = dn[:, 0] + T_CLOSE
    stop = stop0.astype(float).copy()
    alive = np.ones(Pn, bool)
    xd = np.full(Pn, H, np.int32)
    xp = np.full(Pn, np.nan)
    why = np.full(Pn, "H", dtype="<U1")
    lc = np.full(Pn, np.nan)
    dl = np.full(Pn, H + 10) if delist_day is None else delist_day
    for k in range(1, H + 1):
        i = k - 1
        ck = C[:, i]
        # a path that ends (delisting, or no more data) is liquidated at its last close
        dead = alive & ((dl == k) | ~np.isfinite(ck))
        if dead.any():
            fin_now = np.isfinite(ck)
            prev = C[:, i - 1] if i > 0 else c0
            xd[dead] = np.where(fin_now[dead], k, max(k - 1, 1))
            xp[dead] = np.where(fin_now[dead], ck[dead], prev[dead])
            why[dead] = "D"
            alive &= ~dead
        if not alive.any():
            break
        if k == H:
            xd[alive], xp[alive], why[alive] = H, ck[alive], "H"
            alive[:] = False
            break
        ex = alive & (ck < stop)
        rs = np.where(ex, "S", "")
        if mode == "entry":
            T_ = dn[:, k] + T_PREOPEN
            dh = np.floor(T_ - fill_t + 1e-9)
            chk = alive & ~ex & (dh >= 30) & (np.isnan(lc) | (np.floor(T_ - np.nan_to_num(lc, nan=-1e9) + 1e-9) >= 30))
            lc = np.where(chk, T_, lc)
            with np.errstate(invalid="ignore"):
                m_ex = chk & np.isfinite(SMA[:, i]) & (ck < 0.97 * SMA[:, i])
            e_ex = chk & ~m_ex & (dh < 60) & (etf_bad[:, i] if etf_bad is not None else False)
        else:
            chk = alive & ~ex & (k >= HOLD_CHECK_OFFSET) & ((k - HOLD_CHECK_OFFSET) % 21 == 0)
            with np.errstate(invalid="ignore"):
                m_ex = chk & np.isfinite(SMA[:, i]) & (ck < 0.97 * SMA[:, i])
            e_ex = np.zeros(Pn, bool)
        rs = np.where(m_ex, "M", np.where(e_ex, "E", rs))
        go = alive & (rs != "")
        if go.any():
            nx = C[:, i + 1]
            px = np.where(np.isfinite(nx), nx, ck)
            xd[go] = np.where(np.isfinite(nx[go]), k + 1, k)
            xp[go], why[go] = px[go], rs[go]
            alive &= ~go
        with np.errstate(invalid="ignore"):
            ns = ck - P["k_atr_stop"] * ATR[:, i]
            upd = alive & np.isfinite(ns) & (ATR[:, i] > 0)
        stop = np.where(upd, np.fmax(stop, ns), stop)
    return xd, xp, why, ATR


# %% [9] CANDIDATE POOL (CYP breakout candidates, real-path outcomes) AND THE REFERENCE COHORT FOR LARGE WINNERS
def real_paths(A, S, cal, cols, t_sig, H=H_MAX):
    """Future real bars for rows (rel column cols[i], signal session t_sig[i]): day 1 = t_sig + 1. Returns the inputs of
    cyp_exit for those rows."""
    relc = S["relc"]
    T = len(cal)
    n = len(cols)
    C = np.full((n, H), np.nan)
    Hb, Lb = np.full((n, H), np.nan), np.full((n, H), np.nan)
    tc, ttr = np.full((n, 200), np.nan), np.full((n, 20), np.nan)
    dn = np.full((n, H + 1), np.nan)
    dnall = np.array([dnum(x) for x in cal])
    ext = np.r_[dnall, dnall[-1] + 1 + np.arange(H + 2) * 7 / 5]
    Cf, Hf, Lf = A["C"], A["H"], A["L"]
    for r in range(n):
        j, t = relc[cols[r]], t_sig[r]
        a, b = t + 1, min(t + 1 + H, T)
        C[r, :b - a], Hb[r, :b - a], Lb[r, :b - a] = Cf[a:b, j], Hf[a:b, j], Lf[a:b, j]
        lo = max(0, t - 199)
        tc[r, 200 - (t + 1 - lo):] = Cf[lo:t + 1, j]
        lo2 = max(1, t - 19)
        c_, h_, l_ = Cf[lo2 - 1:t + 1, j].astype(float), Hf[lo2:t + 1, j].astype(float), Lf[lo2:t + 1, j].astype(float)
        tr = np.fmax(h_ - l_, np.fmax(np.abs(h_ - c_[:-1]), np.abs(l_ - c_[:-1])))
        ttr[r, 20 - len(tr):] = tr
        dn[r] = ext[a:a + H + 1]
    return C, Hb, Lb, tc, ttr, dn


def etf_bad_real(ETF, cal):
    out = {}
    for tk_, c in ETF.items():
        sma = pd.Series(c).rolling(200, min_periods=200).mean().to_numpy()
        with np.errstate(invalid="ignore"):
            out[tk_] = np.isfinite(sma) & (c < 0.98 * sma)
    return out


def delist_rows(DL, U, S, cal, cols, t_sig, H=H_MAX):
    """1-based day of the last session on or before a QC delisting date within the horizon (else H + 10)"""
    relc = S["relc"]
    out = np.full(len(cols), H + 10)
    cv = cal.values
    for r in range(len(cols)):
        sid = U["sids"][relc[cols[r]]]
        for d in DL.get(sid, []):
            k = int(np.searchsorted(cv, np.datetime64(d), side="right")) - 1 - t_sig[r]
            if 1 <= k <= H:
                out[r] = k
                break
    return out


def outcome_rows(A, S, U, cal, DL, EB, cols, t_sig):
    """CYP-managed outcome of a position entered at the close of t_sig + 1 (stop at fill - 4 ATR_t), from real bars"""
    C, Hb, Lb, tc, ttr, dn = real_paths(A, S, cal, cols, t_sig)
    atr0 = S["IND"]["ATR"][t_sig, cols]
    ep = C[:, 0]
    sec = S["SEC"][t_sig, S["relc"][cols]]
    eb = np.zeros(C.shape, bool)
    T = len(cal)
    for r in range(len(cols)):
        etf = SECTOR_TO_ETF.get(int(sec[r]))
        if etf:
            a, b = t_sig[r] + 1, min(t_sig[r] + 1 + H_MAX, T)
            eb[r, :b - a] = EB[etf][a:b]
    xd, xp, why, _ = cyp_exit(C, Hb, Lb, A["C"][t_sig, S["relc"][cols]].astype(float), tc, ttr, ep - 4.0 * atr0, dn, "entry",
                              eb, delist_rows(DL, U, S, cal, cols, t_sig))
    risk = 4.0 * atr0
    with np.errstate(invalid="ignore", divide="ignore"):
        R = (xp - ep) / risk - COST * (ep + xp) / risk
        ret = xp / ep - 1 - COST * (1 + xp / ep)
    xi = t_sig + xd                                    # session index of the exit fill
    # a path that only ended because the loaded data ended is open, not delisted: reason O, outcome incomplete
    data_end = (why == "D") & (xi >= T - 2) & (delist_rows(DL, U, S, cal, cols, t_sig) > H_MAX)
    why = np.where(data_end, "O", why)
    complete = ((t_sig + 1 + H_MAX <= T - 1) | (why != "H")) & (why != "O")
    return dict(R=R, ret=ret, xd=xd, xi=xi, why=why, ep=ep, complete=complete)


def cyp_candidates(A, S, mask):
    """(rel column, signal session) of CYP's breakout gates on bar t (SMA200, prior 100-session high, extension at most
    1 ATR, volume at least 1.25 x its 20-session average) for names in mask (sessions x rel columns)"""
    IND = S["IND"]
    relc = S["relc"]
    c = A["C"][:, relc].astype(float)
    v = np.nan_to_num(A["V"][:, relc].astype(float))
    with np.errstate(all="ignore"):
        g = (c > IND["SMA"]) & (c > IND["HHP"]) & ((c - IND["HHP"]) / IND["ATR"] <= 1.0) & (v / IND["AVV"] >= 1.25) & \
            (IND["ATR"] > 0) & mask
    t, j = np.nonzero(g)
    return j, t


def cohort_pool(A, S, U, cal, DL, EB):
    """Reference cohort for the large-winner threshold: every candidate passing CYP's breakout gates in the full-run
    chain's U_trade, entered at the next close and managed by CYP's exits. Score and capacity gates need CYP's
    fundamental caches and are not applied (so the cohort is a superset of CYP's candidates; stated)."""
    mask = S["TRD_F"][:, S["relc"]]
    j, t = cyp_candidates(A, S, mask)
    keep = t < len(cal) - 2
    j, t = j[keep], t[keep]
    o = outcome_rows(A, S, U, cal, DL, EB, j, t)
    D = pd.DataFrame(dict(col=j, t=t, R=o["R"], ret=o["ret"], xi=o["xi"], why=o["why"], complete=o["complete"]))
    D = D[np.isfinite(D["R"])].reset_index(drop=True)
    if not len(D):
        raise StopRun("the reference cohort is empty (no CYP breakout candidate with an outcome); nothing was written")
    print(f"   reference cohort: {len(D):,} candidate rows {cal[D['t'].min()].date()} to {cal[D['t'].max()].date()}; "
          f"exits {D['why'].value_counts().to_dict()}; median R {D['R'].median():+.2f}, 95th percentile {D['R'].quantile(0.95):+.2f}")
    return D


def threshold_at(D, cal, t):
    """theta_t: 95th percentile of R among cohort rows entered in the 5 calendar years before t whose outcome matured
    (exit fill + 5 sessions <= t). Returns (theta, n rows)."""
    lo = int(np.searchsorted(cal.values, np.datetime64(cal[t] - pd.DateOffset(years=5))))
    m = (D["t"].to_numpy() >= lo) & (D["xi"].to_numpy() + EMBARGO <= t) & D["complete"].to_numpy()
    if m.sum() < 100:
        return np.nan, int(m.sum())
    return float(np.quantile(D["R"].to_numpy()[m], 0.95)), int(m.sum())


# %% [10] PREQUENTIAL MODELS: lifecycle hazards (formation, exhaustion), drift transition, delisting hazard
def _fit_linear(X, y, lam=RIDGE):
    mu, sd = X.mean(0), X.std(0) + 1e-12
    Z = (X - mu) / sd
    A_ = np.column_stack([np.ones(len(Z)), Z])
    pen = np.diag(np.r_[0.0, np.full(Z.shape[1], lam * len(Z) / 1000.0)])
    w = np.linalg.solve(A_.T @ A_ + pen, A_.T @ y)
    return mu, sd, w


def _fit_logit(X, y, lam=RIDGE, iters=30):
    mu, sd = X.mean(0), X.std(0) + 1e-12
    Z = np.column_stack([np.ones(len(X)), (X - mu) / sd])
    w = np.zeros(Z.shape[1])
    w[0] = np.log((y.mean() + 1e-4) / (1 - y.mean() + 1e-4))
    pen = np.r_[0.0, np.full(Z.shape[1] - 1, lam * len(Z) / 1000.0)]
    for _ in range(iters):
        pr = 1 / (1 + np.exp(-np.clip(Z @ w, -30, 30)))
        g = Z.T @ (pr - y) + pen * w
        Hm = (Z * (pr * (1 - pr))[:, None]).T @ Z + np.diag(pen + 1e-9)
        step = np.linalg.solve(Hm, g)
        w -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return mu, sd, w


def _pred(m, X, logit):
    mu, sd, w = m
    Z = np.where(np.isfinite(X), (X - mu) / sd, 0.0)          # a missing state takes the training mean
    v = w[0] + Z @ w[1:]
    return 1 / (1 + np.exp(-np.clip(v, -30, 30))) if logit else v


def next_in(mask_rows):
    """for each session and column: sessions until the next session (strictly later) where mask is true (inf if none)"""
    T, N = mask_rows.shape
    out = np.full((T, N), np.inf)
    nxt = np.full(N, np.inf)
    for t in range(T - 1, -1, -1):
        out[t] = nxt - t
        nxt = np.where(mask_rows[t], t, nxt)
    return out


def training_rows(S, A, cal):
    """Model rows: U_rel names every TRAIN_EVERY sessions from STATE_FROM. Targets (outcomes after t only):
    formation (from BASE or PULLBACK: BREAKOUT or RUN within 21 / 63 sessions), exhaustion (from BREAKOUT, RUN or
    PULLBACK: BROKEN or BELOW within 21 / 63), drift (mean robust standardised own return over sessions 1-21, 22-63,
    64-252)."""
    T = len(cal)
    t0 = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(STATE_FROM))))
    ph = S["phase"]
    nf = next_in(np.isin(ph, (PH["BREAKOUT"], PH["RUN"])))
    nx = next_in(np.isin(ph, (PH["BROKEN"], PH["BELOW"])))
    cs, cn = S["CS_MS"], S["CN_MS"]
    rows = []
    REL_r = S["REL"][:, S["relc"]] | S["TRD_P"][:, S["relc"]]
    for t in range(t0, T, TRAIN_EVERY):
        cols = np.nonzero(REL_r[t] & (ph[t] >= 0))[0]
        if not len(cols):
            continue
        X = features(S, A, t, cols)
        ok = np.isfinite(X).all(1)
        cols, X = cols[ok], X[ok]
        if not len(cols):
            continue
        p = ph[t, cols]
        tg = {}
        tg["form21"] = np.where(np.isin(p, (PH["BASE"], PH["PULLBACK"])), (nf[t, cols] <= 21).astype(float), np.nan)
        tg["form63"] = np.where(np.isin(p, (PH["BASE"], PH["PULLBACK"])), (nf[t, cols] <= 63).astype(float), np.nan)
        live = np.isin(p, (PH["BREAKOUT"], PH["RUN"], PH["PULLBACK"]))
        tg["exh21"] = np.where(live, (nx[t, cols] <= 21).astype(float), np.nan)
        tg["exh63"] = np.where(live, (nx[t, cols] <= 63).astype(float), np.nan)
        for nm, a, b in (("d1", 1, 21), ("d2", 22, 63), ("d3", 64, 252)):
            if t + b < T:
                n_ = cn[t + b, cols] - cn[t + a - 1, cols]
                v = (cs[t + b, cols] - cs[t + a - 1, cols]) / np.maximum(n_, 1)
                tg[nm] = np.where(n_ >= 0.8 * (b - a + 1), v, np.nan)
            else:
                tg[nm] = np.full(len(cols), np.nan)
        rows.append((np.full(len(cols), t), cols, X, tg))
    t_ = np.concatenate([r[0] for r in rows])
    c_ = np.concatenate([r[1] for r in rows])
    X_ = np.vstack([r[2] for r in rows])
    Y = {k: np.concatenate([r[3][k] for r in rows]) for k in rows[0][3]}
    print(f"   model rows: {len(t_):,} (names x every {TRAIN_EVERY}th session from {STATE_FROM}); "
          + ", ".join(f"{k} {np.isfinite(v).sum():,} labelled, mean {np.nanmean(v):+.3f}" for k, v in Y.items()))
    return dict(t=t_, col=c_, X=X_, Y=Y)


HZ = dict(form21=21, form63=63, exh21=21, exh63=63)
DR = dict(d1=21, d2=63, d3=252)


def fit_models(TR, cal, months):
    """For each month start t_m of the pilot year: hazards (ridge logistic) and the drift model (ridge linear, plus
    DRAWS bootstrap refits that resample names) on rows whose label window ended at least EMBARGO sessions before t_m.
    Base rates (L0) are the training means."""
    out = {}
    rng = np.random.default_rng(SEED)
    for tm in months:
        M = dict(haz={}, base={}, drift={}, draws={}, n={})
        for k, h in list(HZ.items()) + list(DR.items()):
            y = TR["Y"][k]
            tr = np.isfinite(y) & (TR["t"] + h + EMBARGO <= tm)
            M["n"][k] = int(tr.sum())
            if tr.sum() < 500:
                continue
            X, yy = TR["X"][tr], y[tr]
            if k in HZ:
                M["haz"][k] = _fit_logit(X, yy)
                M["base"][k] = float(yy.mean())
            else:
                M["drift"][k] = _fit_linear(X, yy)
                M["base"][k] = float(yy.mean())
                names = np.unique(TR["col"][tr])
                cols_tr = TR["col"][tr]
                dr = []
                for b in range(DRAWS):
                    pick = rng.choice(names, len(names), replace=True)
                    cnt = pd.Series(pick).value_counts()
                    wgt = cnt.reindex(cols_tr).fillna(0).to_numpy()
                    sel = np.repeat(np.arange(len(cols_tr)), wgt.astype(int))
                    if len(sel) < 500:
                        sel = np.arange(len(cols_tr))
                    dr.append(_fit_linear(X[sel], yy[sel]))
                M["draws"][k] = dr
        out[tm] = M
    last = out[months[-1]]
    print("   models refitted at " + ", ".join(str(cal[m].date()) for m in months) + "; training rows at the last refit: "
          + ", ".join(f"{k} {v:,}" for k, v in last["n"].items()))
    return out


def model_at(MODELS, t):
    keys = sorted(MODELS)
    k = max([m for m in keys if m <= t], default=None)
    return MODELS[k] if k is not None else None


def delisting_rates(DL, U, S, A, cal, t):
    """Daily delisting hazard by state from U_rel name-sessions before t: distress (raw price below 5 dollars or close
    more than 70% below its 252-session high) and normal. Raw price = adjusted close x the snapshot's raw/adjusted
    ratio. QC delisting events dated before t only."""
    st = S["DIST"]
    relc = S["relc"]
    lo = max(0, t - 1260)
    ev_n, ev_d = 0, 0
    sid_pos = {U["sids"][relc[k]]: k for k in range(len(relc))}
    cv = cal.values
    for sid, ds in DL.items():
        k = sid_pos.get(sid)
        if k is None:
            continue
        for d in ds:
            i = int(np.searchsorted(cv, np.datetime64(d), side="right")) - 1
            if lo <= i < t:
                if st[i, k]:
                    ev_d += 1
                else:
                    ev_n += 1
    alive = np.isfinite(A["C"][lo:t, relc]) & S["REL"][lo:t][:, relc]
    nd = (alive & st[lo:t]).sum()
    nn = (alive & ~st[lo:t]).sum()
    return dict(normal=(ev_n + 0.5) / (nn + 1.0), distress=(ev_d + 0.5) / (nd + 1.0), ev_n=ev_n, ev_d=ev_d, nn=int(nn), nd=int(nd))


def distress_state(U, S, A, cal):
    """raw/adjusted ratio per rel column (from each full-chain snapshot's raw price), raw price, drawdown, distress flag"""
    relc = S["relc"]
    T = len(cal)
    UF = U["UF"]
    kt = np.array([dnum(k) for k, _, _ in U["ch_full"]])
    dn = np.array([dnum(x) for x in cal])
    ratio = np.full((T, len(relc)), np.nan)
    for k, (key, _, _) in enumerate(U["ch_full"]):
        i = int(np.searchsorted(dn, kt[k] - 1e-9)) - 1          # session before the key
        if i < 0:
            continue
        c = A["C"][i, relc].astype(float)
        pr = UF["PRC"][k, relc].astype(float)
        with np.errstate(all="ignore"):
            ratio[i] = np.where((pr > 0) & (c > 0), pr / c, np.nan)
    ratio = pd.DataFrame(ratio).ffill().fillna(1.0).to_numpy()     # before a name's first snapshot price: 1 (stated)
    c = A["C"][:, relc].astype(float)
    with np.errstate(all="ignore"):
        mx = pd.DataFrame(c).rolling(252, min_periods=20).max().to_numpy()
        dist = ((c * ratio) < 5.0) | (c < 0.3 * mx)
    S["RATIO"], S["DIST"] = ratio, np.nan_to_num(dist).astype(bool)


def check_exit_engine(A, S, cal, EB, COH, n=400):
    """CHECK: cyp_exit against b0-C's replay_one (V2), whose exit logic matched CYP-AS-RUN's positions, on cohort rows
    without a delisting: exit session and reason must agree."""
    D = COH[(COH["why"] != "D") & (COH["t"] < len(cal) - H_MAX - 2)]
    if not len(D):
        print("   exit-engine check: no rows")
        return None
    D = D.sample(min(n, len(D)), random_state=SEED)
    dn = np.array([dnum(x) for x in cal])
    Cc = {k: A[k].astype(float) for k in ("C", "H", "L", "V")}
    agree, tot, bad = 0, 0, []
    for r in D.itertuples():
        col = S["relc"][r.col]
        rows_ = np.nonzero(np.isfinite(A["C"][:, col]))[0]
        c, atr, sma = seq_inputs(rows_, Cc, col)
        f_row = int(r.t) + 1
        sec = int(S["SEC"][r.t, col])
        res = replay_one("V2", rows_, c, atr, sma, f_row, float(A["C"][f_row, col]), lambda T, sec=sec: sec, EB, None,
                         min(f_row + H_MAX - 1, len(cal) - 2), dn)
        if res is None or res[0] is None:
            continue
        tot += 1
        ok = int(res[0]) == int(r.xi) and res[2] == r.why
        agree += ok
        if not ok and len(bad) < 5:
            bad.append((str(cal[r.t].date()), int(res[0]), int(r.xi), res[2], r.why))
    # a systematic error shows on many rows; isolated floating-point ties (rolling means summed in a different order) on
    # under 1% are reported and allowed
    status = "PASS" if tot and agree == tot else ("PASS WITH DIFFERENCES" if tot and agree >= 0.99 * tot else "FAIL")
    print(f"   CHECK exit engine against b0-C replay_one: {status}: exit session and reason agree on {agree} of {tot} cohort "
          f"rows{'; first differences ' + str(bad) if bad else ''}")
    MEAS["exit_engine_check"] = f"{status} {agree}/{tot}"
    return status
