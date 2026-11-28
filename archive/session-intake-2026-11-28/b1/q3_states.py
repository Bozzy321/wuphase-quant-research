# %% [7] PART A STATES: factors, loadings, the three relative energy layers, peers, drift, market state, liquidity, phases
K = dict(kf_delta=0.995, kf_huber=3.0, kf_var_hl=63, clip=4.0, drift_delta=0.99, dlm_delta=0.98, dlm_var_beta=0.99,
         dlm_grid=(0.995, 0.98, 0.95, 0.90, 0.80), dma_alpha=0.999, speedup_ratio=1.5, dlm_warm=60)
MKT_OBS = ("r_ew21", "volew_l", "abv200", "nhnl252", "disp_l", "corr_l", "jump21", "dv_tr")
FEATURES = ("EMS5", "EMS21", "EMS63", "EMS126", "EMS189", "EMS252", "EP21", "EP63", "EU21", "EU63", "tMS", "tP", "tU",
            "beta", "sector_loading", "log_sigma", "dist_hh_atr", "dist_sma_atr", "log_phase_age", "ph_base",
            "ph_breakout", "ph_run", "ph_pullback", "ph_broken", "amihud_l", "dv_ratio_l", "pressure_proxy", "jumps63",
            "m_volew", "m_abv200", "m_ret21", "m_disp", "log_atr_pct")


def kf_step(th, Pm, Vv, x, r, delta, lam_v):
    """b0-B S1: one robust Kalman update of r = a + b f_M + c f_S per name (vectorised)"""
    Pp = Pm / delta
    Px = np.einsum("nij,nj->ni", Pp, x)
    s = np.einsum("ni,ni->n", x, Px)
    e = r - np.einsum("ni,ni->n", x, th)
    z = e / np.sqrt(s + Vv)
    w = np.where(np.abs(z) > K["kf_huber"], K["kf_huber"] / np.maximum(np.abs(z), 1e-12), 1.0)
    Kg = Px / (s + Vv / (w * w))[:, None]
    th2 = th + Kg * e[:, None]
    P2 = Pp - Kg[:, :, None] * Px[:, None, :]
    P2 = 0.5 * (P2 + np.transpose(P2, (0, 2, 1)))
    sv = np.sqrt(Vv)
    ec = np.clip(e, -K["clip"] * sv, K["clip"] * sv)
    return th2, P2, np.maximum(lam_v * Vv + (1 - lam_v) * ec * ec, 1e-10)


def ewm_mean(x, hl, minp=20):
    return pd.DataFrame(x).ewm(halflife=hl, min_periods=minp, ignore_na=True).mean().to_numpy()


def states(U, A, cal):
    T, N = A["C"].shape
    S = {}
    UF = U["UF"]
    rk = U["rk_state"]
    valid_rk = rk >= 0
    OBS = np.zeros((T, N), bool)
    OBS[valid_rk] = UF["OBS"][rk[valid_rk]]
    SEC = np.zeros((T, N), np.int16)
    SEC[valid_rk] = UF["SEC"][rk[valid_rk]]
    SEC = pd.DataFrame(np.where(SEC > 0, SEC, np.nan)).ffill().fillna(0).to_numpy().astype(np.int16)
    REL = np.zeros((T, N), bool)
    REL[valid_rk] = UF["REL"][rk[valid_rk]]
    rkp = U["rk_dec_p"]
    TRD_P = np.zeros((T, N), bool)
    TRD_P[rkp >= 0] = U["UP"]["TRD"][rkp[rkp >= 0]]
    rkf = U["rk_dec_full"]
    TRD_F = np.zeros((T, N), bool)
    TRD_F[rkf >= 0] = UF["TRD"][rkf[rkf >= 0]]
    S.update(SEC=SEC, REL=REL, TRD_P=TRD_P, TRD_F=TRD_F, OBS=OBS)
    # ---- returns on traded bars with the gap rule (b0-B): a gap's return goes to the next traded session
    AC = np.where(A["REAL"], A["C"], np.nan).astype(np.float64)
    lr = np.full((T, N), np.nan)
    gap = np.zeros((T, N), np.int32)
    last = np.full(N, -1)
    for t in range(T):
        jj = np.nonzero(np.isfinite(AC[t]) & (last >= 0))[0]
        lr[t, jj] = np.log(AC[t, jj] / AC[last[jj], jj])
        gap[t, jj] = t - last[jj]
        last[np.isfinite(AC[t])] = t
    # ---- factors: equal-weight U_obs mean of consecutive-session log returns; sector equal-weight minus f_M
    mem = OBS & (gap == 1) & np.isfinite(lr)
    cnt = mem.sum(1)
    fM = np.where(cnt >= 30, np.where(mem, lr, 0).sum(1) / np.maximum(cnt, 1), np.nan)
    codes = sorted(int(c) for c in np.unique(SEC) if c > 0)
    FSEC = np.zeros((T, max(codes) + 1 if codes else 1))
    FS = np.zeros((T, N))
    for c in codes:
        ms = mem & (SEC == c)
        n_ = ms.sum(1)
        sm = np.where(ms, lr, 0).sum(1)
        FSEC[:, c] = np.where(n_ >= 3, sm / np.maximum(n_, 1) - fM, 0.0)
        own = ms.astype(float)
        with np.errstate(all="ignore"):
            loo = (sm[:, None] - np.where(ms, lr, 0)) / (n_[:, None] - own)
        ok = (SEC == c) & ((n_[:, None] - own) >= 3)
        FS = np.where(ok, loo - fM[:, None], FS)
    FS = np.nan_to_num(FS)
    FSEC = np.nan_to_num(FSEC)
    S.update(fM=fM, FSEC=FSEC, lr=lr.astype(np.float32), codes=codes)
    print(f"   factors: f_M on {int(np.isfinite(fM).sum())} sessions (median {int(np.median(cnt[cnt > 0]))} names), "
          f"{len(codes)} sectors {codes}")
    # ---- columns that get full states: U_rel ever, either chain's U_trade
    relc = np.nonzero(REL.any(0) | TRD_P.any(0) | TRD_F.any(0))[0]
    S["relc"] = relc
    Nr = len(relc)
    pos = np.full(N, -1)
    pos[relc] = np.arange(Nr)
    S["relpos"] = pos
    # ---- S1 robust single-speed Kalman loadings (predictive), own return z^MS (intercept kept), sigma, jump split
    lam_v = 0.5 ** (1 / K["kf_var_hl"])
    th = np.tile([0.0, 1.0, 0.0], (Nr, 1))
    Pm = np.tile(np.diag([1e-6, 0.5, 0.5]), (Nr, 1, 1))
    Vv = np.full(Nr, 4e-4)
    cfM = np.cumsum(np.nan_to_num(fM))
    cFS = np.cumsum(FS[:, relc], axis=0)
    z, sig, bL, cL = (np.full((T, Nr), np.nan, np.float32) for _ in range(4))
    age = np.zeros(Nr, np.int32)
    lrr = lr[:, relc]
    gr = gap[:, relc]
    for t in range(T):
        r = lrr[t]
        act = np.nonzero(np.isfinite(r) & np.isfinite(fM[t]))[0]
        if not len(act):
            continue
        g = gr[t, act]
        fm_g = cfM[t] - cfM[np.maximum(t - g, 0)]
        fs_g = cFS[t, act] - cFS[np.maximum(t - g, 0), act]
        x = np.column_stack([np.ones(len(act)), fm_g, fs_g])
        bL[t, act], cL[t, act] = th[act, 1], th[act, 2]
        z[t, act] = r[act] - th[act, 1] * fm_g - th[act, 2] * fs_g
        sig[t, act] = np.sqrt(Vv[act] * g)
        th[act], Pm[act], Vv[act] = kf_step(th[act], Pm[act], Vv[act], x, r[act], K["kf_delta"], lam_v)
        age[act] += 1
    young = np.zeros((T, Nr), bool)
    cnt_obs = np.cumsum(np.isfinite(z), axis=0)
    young = cnt_obs < 40                                       # burn-in: loadings not yet informative
    z[young], sig[young] = np.nan, np.nan
    with np.errstate(all="ignore"):
        s_raw = z / sig
        s_ms = np.clip(s_raw, -K["clip"], K["clip"])           # robust standardised own return (4-sigma clip)
        jump = np.abs(s_raw) > K["clip"]
    S.update(z=z, sig=sig, beta=bL, cload=cL, s_ms=s_ms.astype(np.float32), jump=jump)
    print(f"   loadings: {Nr:,} names; median beta {np.nanmedian(bL[-300:]):.2f}; jump share {np.nanmean(jump[np.isfinite(s_raw)]):.4f}")
    # ---- peers (weekly) and the peer layer f_P; lambda by EWMA regression; idiosyncratic layer u
    wk_last = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    fP = np.full((T, Nr), np.nan, np.float32)
    peer_of = np.full((Nr, PEER_N), -1, np.int32)
    lam_w = 0.5 ** (1 / PEER_HL)
    wts = lam_w ** np.arange(PEER_WIN - 1, -1, -1)
    REL_r = REL[:, relc]
    peer_log = []
    next_wk = 0
    sm0 = np.nan_to_num(s_ms)
    fin = np.isfinite(s_ms)
    for t in range(T):
        if t > 0:
            ok = (peer_of >= 0)
            vals = np.where(ok, sm0[t][np.maximum(peer_of, 0)], 0.0)
            fn = np.where(ok, fin[t][np.maximum(peer_of, 0)], False)
            nn = fn.sum(1)
            fP[t] = np.where(nn >= 5, (vals * fn).sum(1) / np.maximum(nn, 1), np.nan)
        if next_wk < len(wk_last) and t == wk_last[next_wk]:
            next_wk += 1
            if t >= PEER_WIN:
                pool = np.nonzero(REL_r[t] & (fin[t - PEER_WIN + 1:t + 1].sum(0) >= 80))[0]
                if len(pool) > PEER_N + 1:
                    X = sm0[t - PEER_WIN + 1:t + 1, pool] * np.sqrt(wts)[:, None]
                    M = fin[t - PEER_WIN + 1:t + 1, pool].astype(float)
                    num = X.T @ X
                    ss = np.sqrt(np.maximum(np.diag(num), 1e-12))
                    nc = M.T @ M
                    rho = num / np.outer(ss, ss) * (nc / (nc + 30.0))
                    rho[nc < 60] = -np.inf
                    np.fill_diagonal(rho, -np.inf)
                    top = np.argsort(-rho, axis=1)[:, :PEER_N]
                    new = np.full((Nr, PEER_N), -1, np.int32)
                    new[pool] = pool[top]
                    bad = ~np.isfinite(np.take_along_axis(rho, top, 1))
                    new[pool] = np.where(bad, -1, new[pool])
                    # names outside the pool keep their previous peers until they return (counted as stale peers)
                    keep = np.setdiff1d(np.arange(Nr), pool)
                    new[keep] = peer_of[keep]
                    peer_of = new
                    peer_log.append((t, len(pool), float(np.nanmean(np.take_along_axis(rho, top, 1)[np.isfinite(np.take_along_axis(rho, top, 1))]))))
    S["fP"] = fP
    S["peer_of_last"] = peer_of
    # lambda: EWMA regression of s_ms on f_P, used one session later (predictive)
    a = 0.5 ** (1 / 63)
    cxy, cxx = 0.0 * np.zeros(Nr), np.zeros(Nr)
    lam = np.zeros(Nr)
    u = np.full((T, Nr), np.nan, np.float32)
    lam_rec = np.full((T, Nr), np.nan, np.float32)
    for t in range(T):
        x_, y_ = fP[t], s_ms[t]
        ok = np.isfinite(x_) & np.isfinite(y_)
        u[t, ok] = y_[ok] - lam[ok] * x_[ok]
        lam_rec[t, ok] = lam[ok]
        cxy[ok] = a * cxy[ok] + (1 - a) * x_[ok] * y_[ok]
        cxx[ok] = a * cxx[ok] + (1 - a) * x_[ok] * x_[ok]
        lam[ok] = np.where(cxx[ok] > 1e-6, np.clip(cxy[ok] / np.maximum(cxx[ok], 1e-6), -1.0, 3.0), 0.0)
    S.update(u=u, lam=lam_rec)
    if peer_log:
        print(f"   peers: {len(peer_log)} weekly updates; pool {int(np.mean([p[1] for p in peer_log]))} names; mean shrunk "
              f"correlation of the 10 peers {np.mean([p[2] for p in peer_log]):.3f}; mean lambda {np.nanmean(lam_rec[-250:]):.2f}")
    # ---- energies: cumulative sums of each layer standardised by its own EWMA scale; drift filters (local level 0.99)
    with np.errstate(all="ignore"):
        sdP = np.sqrt(ewm_mean(np.asarray(fP, float) ** 2, 63))
        sdU = np.sqrt(ewm_mean(np.asarray(u, float) ** 2, 63))
    layers = dict(MS=np.asarray(s_ms, float), P=np.asarray(fP, float) / np.where(sdP > 1e-6, sdP, np.nan),
                  U=np.asarray(u, float) / np.where(sdU > 1e-6, sdU, np.nan))
    for nm, x in layers.items():
        S["CS_" + nm] = np.cumsum(np.nan_to_num(x), axis=0)
        S["CN_" + nm] = np.cumsum(np.isfinite(x), axis=0).astype(np.int32)
        mu_, C_ = np.zeros(Nr), np.full(Nr, 0.05)
        tst = np.full((T, Nr), np.nan, np.float32)
        mpred = np.full((T, Nr), np.nan, np.float32)
        for t in range(T):
            ok = np.isfinite(x[t])
            mpred[t, ok] = mu_[ok]
            R_ = C_[ok] / K["drift_delta"]
            Q_ = R_ + 1.0
            mu_[ok] = mu_[ok] + (R_ / Q_) * (np.clip(x[t, ok], -K["clip"], K["clip"]) - mu_[ok])
            C_[ok] = R_ / Q_
            tst[t, ok] = mu_[ok] / np.sqrt(C_[ok])
        S["t" + nm] = tst
        if nm == "MS":
            S["mu_pred_MS"] = mpred
    # ---- market observables from U_obs stocks and their local linear trend state (OBS-001, adaptive)
    Cff = A["C"].astype(np.float64)
    with np.errstate(all="ignore"):
        sma200 = pd.DataFrame(Cff).rolling(200, min_periods=180).mean().to_numpy()
        hh = pd.DataFrame(A["H"]).rolling(252, min_periods=200).max().shift(1).to_numpy()
        ll = pd.DataFrame(A["L"]).rolling(252, min_periods=200).min().shift(1).to_numpy()
        tr_ok = OBS & A["REAL"]
        ab = tr_ok & np.isfinite(sma200)
        M = {}
        M["r_ew21"] = pd.Series(fM).rolling(21, min_periods=18).sum().to_numpy()
        M["volew_l"] = np.log(np.sqrt(252 * ewm_mean(fM ** 2, 21)[:, 0]))
        M["abv200"] = np.where(ab.sum(1) >= 50, (ab & (Cff > sma200)).sum(1) / np.maximum(ab.sum(1), 1), np.nan)
        hk = tr_ok & np.isfinite(hh) & np.isfinite(ll)
        M["nhnl252"] = np.where(hk.sum(1) >= 50, ((hk & (Cff > hh)).sum(1) - (hk & (Cff < ll)).sum(1)) / np.maximum(hk.sum(1), 1), np.nan)
        X = np.where(mem, lr, np.nan)
        med = np.nanmedian(X, axis=1)
        M["disp_l"] = np.log(np.where(cnt >= 50, np.nanmedian(np.abs(X - med[:, None]), axis=1), np.nan))
        v63 = pd.DataFrame(X).rolling(63, min_periods=50).var().to_numpy()
        M["corr_l"] = np.log(pd.Series(fM).rolling(63, min_periods=50).var().to_numpy() / np.nanmean(v63, axis=1))
        s2 = ewm_mean(np.where(mem, lr, np.nan) ** 2, 63)
        zz = np.abs(X) / np.sqrt(np.vstack([np.full((1, N), np.nan), s2[:-1]]))
        js = np.where(cnt >= 50, (zz > 4).sum(1) / np.maximum(np.isfinite(zz).sum(1), 1), np.nan)
        M["jump21"] = pd.Series(js).rolling(21, min_periods=18).mean().to_numpy()
        dv = np.where(tr_ok, Cff * A["V"], np.nan)
        dvs = np.nansum(dv, axis=1)
        M["dv_tr"] = np.log(pd.Series(dvs).rolling(20, min_periods=15).mean() / pd.Series(dvs).rolling(120, min_periods=90).mean()).to_numpy()
    del hh, ll, X, v63, s2, zz
    Y = np.column_stack([M[k] for k in MKT_OBS])
    ADA = dlm_run(Y, adaptive=True)
    lev = ADA["level"]
    S["m_level"] = lev
    S["m_sd"] = np.sqrt(pd.DataFrame(lev).expanding(min_periods=250).var().to_numpy())     # point-in-time scale
    S["M"] = M
    print(f"   market state: {len(MKT_OBS)} observables, local linear trend (fixed discount 0.98); first session with all levels "
          f"{cal[int(np.argmax(np.isfinite(lev).all(1)))].date()}")
    # ---- liquidity and pressure proxy (rel columns)
    Cr, Hr, Lr, Vr = (A[k][:, relc].astype(np.float64) for k in ("C", "H", "L", "V"))
    Rr = A["REAL"][:, relc]
    with np.errstate(all="ignore"):
        dvr = np.where(Rr, Cr * Vr, np.nan)
        ami = np.where(Rr & (dvr > 0), np.abs(lr[:, relc]) / (dvr / 1e6), np.nan)
        S["amihud_l"] = np.log(pd.DataFrame(ami).rolling(20, min_periods=15).mean().to_numpy()).astype(np.float32)
        S["dv_ratio_l"] = np.log(pd.DataFrame(dvr).rolling(20, min_periods=15).mean().to_numpy() /
                                 pd.DataFrame(dvr).rolling(120, min_periods=90).mean().to_numpy()).astype(np.float32)
        clv = np.where(Rr & (Hr > Lr), ((Cr - Lr) - (Hr - Cr)) / (Hr - Lr), np.nan)
        S["pressure"] = (pd.DataFrame(np.nan_to_num(clv) * np.nan_to_num(Vr)).rolling(21, min_periods=15).sum().to_numpy() /
                         pd.DataFrame(np.where(np.isfinite(clv), Vr, 0)).rolling(21, min_periods=15).sum().to_numpy()).astype(np.float32)
        S["jumps63"] = pd.DataFrame(jump.astype(float)).rolling(63, min_periods=20).sum().to_numpy().astype(np.float32)
    # ---- CYP indicators on the fill-forwarded sequences (as LEAN feeds them) and lifecycle phases (b0-B S8)
    IND = indicators({k: A[k][:, relc].astype(np.float64) for k in ("C", "H", "L", "V")})
    S["IND"] = IND
    C_, s_, h_, a_ = Cr, IND["SMA"], IND["HHP"], IND["ATR"]
    ph = np.full((T, Nr), -1, np.int8)
    inph = np.zeros((T, Nr), np.int16)
    in_tr, thigh = np.zeros(Nr, bool), np.full(Nr, np.nan)
    cur, cp = np.full(Nr, -1), np.zeros(Nr)
    for t in range(T):
        c0, sm, hp, at = C_[t], s_[t], h_[t], a_[t]
        ok = np.isfinite(c0) & np.isfinite(sm) & np.isfinite(hp) & np.isfinite(at)
        p_ = np.full(Nr, -1)
        below = ok & (c0 <= sm)
        bo = ok & ~below & (c0 > hp)
        p_[below] = PH["BELOW"]
        in_tr[below] = False
        p_[bo] = PH["BREAKOUT"]
        thigh[bo] = np.where(in_tr[bo], np.fmax(thigh[bo], c0[bo]), c0[bo])
        in_tr[bo] = True
        rest = ok & ~below & ~bo
        tr_on = rest & in_tr
        thigh[tr_on] = np.fmax(thigh[tr_on], c0[tr_on])
        broken = tr_on & (c0 < thigh - 4.0 * at)
        p_[broken] = PH["BROKEN"]
        in_tr[broken] = False
        runm = tr_on & ~broken & (c0 >= thigh - 1.0 * at)
        p_[runm] = PH["RUN"]
        p_[tr_on & ~broken & ~runm] = PH["PULLBACK"]
        p_[rest & ~tr_on] = PH["BASE"]
        cp = np.where((p_ == cur) & (p_ >= 0), cp + 1, 1)
        cur = p_
        ph[t] = p_
        inph[t] = np.where(p_ >= 0, np.minimum(cp, 30000), 0)
    S.update(phase=ph, inph=inph)
    share = {PH_NAME[k]: float((ph[-260:] == k).mean()) for k in range(6)}
    print("   phases (last year, share of name-sessions): " + ", ".join(f"{k} {v:.2f}" for k, v in share.items()))
    return S


def energy(S, nm, h, t, cols):
    """sum of the last h standardised values of layer nm / sqrt(h); NaN if fewer than 80% of them exist"""
    if t - h < 0:
        return np.full(len(cols), np.nan)
    cs, cn = S["CS_" + nm], S["CN_" + nm]
    n_ = cn[t, cols] - cn[t - h, cols]
    v = (cs[t, cols] - cs[t - h, cols]) / np.sqrt(h)
    return np.where(n_ >= 0.8 * h, v, np.nan)


def features(S, A, t, cols):
    """state vector (FEATURES) of the rel columns `cols` at session t, using information up to and including t"""
    IND = S["IND"]
    c = A["C"][t, S["relc"][cols]].astype(float)
    atr, sma, hhp = IND["ATR"][t, cols], IND["SMA"][t, cols], IND["HHP"][t, cols]
    ph = S["phase"][t, cols]
    lev = S["m_level"][t]
    with np.errstate(all="ignore"):
        F = [energy(S, "MS", h, t, cols) for h in HORIZONS]
        F += [energy(S, "P", 21, t, cols), energy(S, "P", 63, t, cols), energy(S, "U", 21, t, cols), energy(S, "U", 63, t, cols)]
        F += [S["tMS"][t, cols], S["tP"][t, cols], S["tU"][t, cols], S["beta"][t, cols], S["cload"][t, cols],
              np.log(S["sig"][t, cols] * np.sqrt(252)), np.clip((c - hhp) / atr, -20, 5), np.clip((c - sma) / atr, -20, 20),
              np.log1p(S["inph"][t, cols].astype(float))]
        F += [(ph == PH[k]).astype(float) for k in ("BASE", "BREAKOUT", "RUN", "PULLBACK", "BROKEN")]
        F += [S["amihud_l"][t, cols], S["dv_ratio_l"][t, cols], S["pressure"][t, cols], S["jumps63"][t, cols]]
        F += [np.full(len(cols), lev[1]), np.full(len(cols), lev[2]), np.full(len(cols), lev[0]), np.full(len(cols), lev[4]),
              np.log(atr / c)]
    X = np.column_stack([np.asarray(f, float) for f in F])
    X[(ph < 0)] = np.nan                                       # no phase (indicators not ready): no state vector
    return X
