# %% [7] STATES (Build 1 Part A layer, reused): factors, loadings, energy layers, peers, drift, market state, liquidity,
# phases; extended for M-001: every U_broad name gets states, peers come from U_rel, peer cohesion, overnight split.
# v1.1 (K2): overnight market AND sector factors from the same stocks and the same loadings as the total, so overnight +
# intraday = total relative return; (K4) liquidity from raw dollar volume; (K1) doubtful ids never enter peer pools.
K = dict(kf_delta=0.995, kf_huber=3.0, kf_var_hl=63, clip=4.0, drift_delta=0.99, dlm_delta=0.98, dlm_var_beta=0.99,
         dlm_grid=(0.995, 0.98, 0.95, 0.90, 0.80), dma_alpha=0.999, speedup_ratio=1.5, dlm_warm=60)
MKT_OBS = ("r_ew21", "volew_l", "abv200", "nhnl252", "disp_l", "corr_l", "jump21", "dv_tr")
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


def states(U, A, cal, doubt=()):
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
    TRD = np.zeros((T, N), bool)
    TRD[valid_rk] = UF["TRD"][rk[valid_rk]]
    PRC = np.full((T, N), np.nan, np.float32)
    PRC[valid_rk] = UF["PRC"][rk[valid_rk]]
    S.update(SEC=SEC, REL=REL, TRD=TRD, OBS=OBS, PRC=PRC)
    # ---- returns on traded bars with the gap rule (b0-B): a gap's return goes to the next traded session
    AC = np.where(A["REAL"], A["C"], np.nan).astype(np.float64)
    AO = np.where(A["REAL"], A["O"], np.nan).astype(np.float64)
    lr = np.full((T, N), np.nan)
    lr_on = np.full((T, N), np.nan)
    gap = np.zeros((T, N), np.int32)
    last = np.full(N, -1)
    for t in range(T):
        jj = np.nonzero(np.isfinite(AC[t]) & (last >= 0))[0]
        lr[t, jj] = np.log(AC[t, jj] / AC[last[jj], jj])
        with np.errstate(all="ignore"):
            lr_on[t, jj] = np.log(AO[t, jj] / AC[last[jj], jj])
        gap[t, jj] = t - last[jj]
        last[np.isfinite(AC[t])] = t
    # ---- factors: equal-weight U_obs mean of consecutive-session log returns; sector equal-weight minus f_M
    mem = OBS & (gap == 1) & np.isfinite(lr)
    cnt = mem.sum(1)
    fM = np.where(cnt >= 30, np.where(mem, lr, 0).sum(1) / np.maximum(cnt, 1), np.nan)
    memo = mem & np.isfinite(lr_on)
    fM_on = np.where(memo.sum(1) >= 30, np.where(memo, lr_on, 0).sum(1) / np.maximum(memo.sum(1), 1), np.nan)
    with np.errstate(all="ignore"):
        fM_memo = np.where(memo.sum(1) >= 30, np.where(memo, lr, 0).sum(1) / np.maximum(memo.sum(1), 1), np.nan)
    codes = sorted(int(c) for c in np.unique(SEC) if c > 0)
    FSEC = np.zeros((T, max(codes) + 1 if codes else 1))
    FS = np.zeros((T, N))
    FS_on = np.zeros((T, N))                     # v1.1: leave-one-out sector overnight factor (minus the market's)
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
        mso = memo & (SEC == c)
        no_ = mso.sum(1)
        smo = np.where(mso, lr_on, 0).sum(1)
        owno = mso.astype(float)
        with np.errstate(all="ignore"):
            looo = (smo[:, None] - np.where(mso, lr_on, 0)) / (no_[:, None] - owno)
        oko = (SEC == c) & ((no_[:, None] - owno) >= 3)
        FS_on = np.where(ok, np.where(oko, looo - fM_on[:, None], np.nan), FS_on)   # NaN: total sector factor exists, overnight not
        del loo, looo
    FS = np.nan_to_num(FS)
    FSEC = np.nan_to_num(FSEC)
    S.update(fM=fM, fM_on=fM_on, FSEC=FSEC, lr=lr.astype(np.float32), codes=codes)
    with np.errstate(all="ignore"):
        MEAS["attribution"] = dict(set_gap=float(np.nanmean(np.abs(fM - fM_memo))), fM_sd=float(np.nanstd(fM)),
                                   share_no_open=float(1 - memo.sum() / max(mem.sum(), 1)))
    print(f"   factors: f_M on {int(np.isfinite(fM).sum())} sessions (median {int(np.median(cnt[cnt > 0]))} names), "
          f"{len(codes)} sectors {codes}")
    # ---- columns that get full states: U_rel ever, either chain's U_trade
    relc = np.nonzero(OBS.any(0) | REL.any(0) | TRD.any(0))[0]   # every broad name gets states (M-001)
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
    z_on = np.full((T, Nr), np.nan, np.float32)            # v1.1 overnight relative return (same loadings, market + sector)
    age = np.zeros(Nr, np.int32)
    lrr = lr[:, relc]
    lro = lr_on[:, relc]
    FSo = FS_on[:, relc]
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
        # overnight: last traded close -> today's open = the untraded sessions in between (whole days) + today's night
        tm1 = max(t - 1, 0)
        fm_on_g = (cfM[tm1] - cfM[np.maximum(t - g, 0)]) + fM_on[t]
        fs_on_g = (cFS[tm1, act] - cFS[np.maximum(t - g, 0), act]) + FSo[t, act]
        with np.errstate(all="ignore"):
            z_on[t, act] = lro[t, act] - th[act, 1] * fm_on_g - th[act, 2] * fs_on_g
        sig[t, act] = np.sqrt(Vv[act] * g)
        th[act], Pm[act], Vv[act] = kf_step(th[act], Pm[act], Vv[act], x, r[act], K["kf_delta"], lam_v)
        age[act] += 1
    del lro, FSo, FS_on
    with np.errstate(all="ignore"):
        z_on_v10 = np.where(gr == 1, lr_on[:, relc] - bL * fM_on[:, None], np.nan)     # v1.0 (market only), for comparison
    young = np.zeros((T, Nr), bool)
    cnt_obs = np.cumsum(np.isfinite(z), axis=0)
    young = cnt_obs < 40                                       # burn-in: loadings not yet informative
    z[young], sig[young] = np.nan, np.nan
    with np.errstate(all="ignore"):
        s_raw = z / sig
        s_ms = np.clip(s_raw, -K["clip"], K["clip"])           # robust standardised own return (4-sigma clip)
        jump = np.abs(s_raw) > K["clip"]
    z_on[young] = np.nan
    z_on_v10[young] = np.nan
    z_on[~np.isfinite(z)] = np.nan
    z_id = (z - z_on).astype(np.float32)                    # v1.1 intraday = total - overnight (exact by construction)
    with np.errstate(all="ignore"):
        fin_ = np.isfinite(z) & np.isfinite(z_on)
        err = np.abs(z.astype(np.float64) - (z_on.astype(np.float64) + z_id.astype(np.float64)))[fin_]
        MEAS["attribution"].update(rows_split=int(fin_.sum()), rows_total=int(np.isfinite(z).sum()),
                                   max_sum_error=float(err.max()) if len(err) else float("nan"))
    S.update(z=z, sig=sig, beta=bL, cload=cL, s_ms=s_ms.astype(np.float32), jump=jump, z_on=z_on.astype(np.float32),
             z_id=z_id, z_on_v10=z_on_v10.astype(np.float32), gap=gr)
    del z_on_v10
    print(f"   loadings: {Nr:,} names; median beta {np.nanmedian(bL[-300:]):.2f}; jump share {np.nanmean(jump[np.isfinite(s_raw)]):.4f}")
    # ---- peers (weekly) and the peer layer f_P; lambda by EWMA regression; idiosyncratic layer u
    wk_last = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    fP = np.full((T, Nr), np.nan, np.float32)
    peer_of = np.full((Nr, PEER_N), -1, np.int32)
    lam_w = 0.5 ** (1 / PEER_HL)
    wts = lam_w ** np.arange(PEER_WIN - 1, -1, -1)
    REL_r = REL[:, relc].copy()
    dpos = [int(pos[j]) for j in doubt if pos[j] >= 0]
    if dpos:
        REL_r[:, dpos] = False                                    # v1.1 K1: a doubtful id is never anyone's peer
    peer_log = []
    COH_W, PEER_W = [], []                                        # weekly peer cohesion and peer sets (point in time)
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
                okw = fin[t - PEER_WIN + 1:t + 1].sum(0) >= 80
                pool = np.nonzero(REL_r[t] & okw)[0]              # candidate peers: the relationship universe
                okw2 = okw.copy()
                okw2[dpos] = False
                rows = np.nonzero(okw2)[0]                        # every name with enough history gets peers
                if len(pool) > PEER_N + 1 and len(rows):
                    sw = np.sqrt(wts)[:, None]
                    Xr = sm0[t - PEER_WIN + 1:t + 1, rows] * sw
                    Xp = sm0[t - PEER_WIN + 1:t + 1, pool] * sw
                    num = Xr.T @ Xp
                    ssr = np.sqrt(np.maximum((Xr * Xr).sum(0), 1e-12))
                    ssp = np.sqrt(np.maximum((Xp * Xp).sum(0), 1e-12))
                    nc = fin[t - PEER_WIN + 1:t + 1, rows].astype(float).T @ fin[t - PEER_WIN + 1:t + 1, pool].astype(float)
                    rho = num / np.outer(ssr, ssp) * (nc / (nc + 30.0))
                    rho[nc < 60] = -np.inf
                    rho[rows[:, None] == pool[None, :]] = -np.inf       # never one's own peer
                    top = np.argsort(-rho, axis=1)[:, :PEER_N]
                    rt = np.take_along_axis(rho, top, 1)
                    new = np.full((Nr, PEER_N), -1, np.int32)
                    new[rows] = np.where(np.isfinite(rt), pool[top], -1)
                    peer_of = new
                    coh_now = np.full(Nr, np.nan)
                    coh_now[rows] = np.where(np.isfinite(rt), rt, np.nan).mean(1)
                    COH_W.append((t, coh_now.astype(np.float32)))
                    PEER_W.append((t, peer_of.copy()))
                    peer_log.append((t, len(pool), float(np.nanmean(coh_now))))
    S["fP"] = fP
    S["peer_of_last"] = peer_of
    # cohesion and the peer set in force at each session: the last weekly update on or before it
    COH = np.full((T, Nr), np.nan, np.float32)
    wt = np.array([w[0] for w in COH_W], int)
    for k, (tw, cv_) in enumerate(COH_W):
        t_end = wt[k + 1] if k + 1 < len(wt) else T
        COH[tw:t_end] = cv_
    S["COH"], S["PEER_T"], S["PEER_SETS"] = COH, wt, [w[1] for w in PEER_W]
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
        print(f"   peers: {len(peer_log)} weekly updates; candidate pool (U_rel) {int(np.mean([p[1] for p in peer_log]))} names; "
              f"mean cohesion (shrunk correlation with the 10 peers) {np.mean([p[2] for p in peer_log]):.3f}; mean lambda "
              f"{np.nanmean(lam_rec[-250:]):.2f}")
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
        DVraw = A["CR"].astype(np.float64) * A["VR"] if "CR" in A else Cff * A["V"]
        dv = np.where(tr_ok, DVraw, np.nan)                     # v1.1: raw close x raw volume
        dvs = np.nansum(dv, axis=1)
        M["dv_tr"] = np.log(pd.Series(dvs).rolling(20, min_periods=15).mean() / pd.Series(dvs).rolling(120, min_periods=90).mean()).to_numpy()
    del hh, ll, X, v63, s2, zz, DVraw, dv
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
        # v1.1 K4: dollar volume = raw close x raw volume on real trading days (adjusted close x volume understates
        # early history by the later split and dividend factors); a split cannot move a dollar-volume ratio
        if "CR" in A:
            dvr = np.where(Rr, A["CR"][:, relc].astype(np.float64) * A["VR"][:, relc], np.nan)
        else:
            dvr = np.where(Rr, Cr * Vr, np.nan)
        dvr[~(dvr > 0)] = np.nan
        S["dv_raw"] = dvr.astype(np.float32)
        ami = np.where(Rr & (dvr > 0), np.abs(lr[:, relc]) / (dvr / 1e6), np.nan)
        S["amihud_l"] = np.log(pd.DataFrame(ami).rolling(20, min_periods=15).mean().to_numpy()).astype(np.float32)
        S["dv_ratio_l"] = np.log(pd.DataFrame(dvr).rolling(20, min_periods=15).mean().to_numpy() /
                                 pd.DataFrame(dvr).rolling(120, min_periods=90).mean().to_numpy()).astype(np.float32)
        clv = np.where(Rr & (Hr > Lr), ((Cr - Lr) - (Hr - Cr)) / (Hr - Lr), np.nan)
        wv = np.where(np.isfinite(clv) & np.isfinite(dvr), dvr, 0.0)
        S["pressure"] = (pd.DataFrame(np.nan_to_num(clv) * wv).rolling(21, min_periods=15).sum().to_numpy() /
                         pd.DataFrame(wv).rolling(21, min_periods=15).sum().to_numpy()).astype(np.float32)
        del wv, ami
        # v1.0 definitions (adjusted close x adjusted volume), kept for the comparison
        dva = np.where(Rr, Cr * Vr, np.nan)
        ami = np.where(Rr & (dva > 0), np.abs(lr[:, relc]) / (dva / 1e6), np.nan)
        S["amihud_l_v10"] = np.log(pd.DataFrame(ami).rolling(20, min_periods=15).mean().to_numpy()).astype(np.float32)
        S["dv_ratio_l_v10"] = np.log(pd.DataFrame(dva).rolling(20, min_periods=15).mean().to_numpy() /
                                     pd.DataFrame(dva).rolling(120, min_periods=90).mean().to_numpy()).astype(np.float32)
        S["pressure_v10"] = (pd.DataFrame(np.nan_to_num(clv) * np.nan_to_num(Vr)).rolling(21, min_periods=15).sum().to_numpy() /
                             pd.DataFrame(np.where(np.isfinite(clv), Vr, 0)).rolling(21, min_periods=15).sum().to_numpy()).astype(np.float32)
        r_ = (dva / dvr)[np.isfinite(dva / dvr)]
        MEAS["dollar_volume"] = dict(median_adj_over_raw=float(np.median(r_)) if len(r_) else float("nan"),
                                     share_off_5pct=float(np.mean(np.abs(np.log(r_)) > 0.05)) if len(r_) else float("nan"),
                                     q10=float(np.quantile(r_, 0.1)) if len(r_) else float("nan"),
                                     q90=float(np.quantile(r_, 0.9)) if len(r_) else float("nan"))
        del dva, ami, clv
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




# %% [7b] MARKET STATE FILTER (OBS-001 _dlm_pass, unchanged)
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

