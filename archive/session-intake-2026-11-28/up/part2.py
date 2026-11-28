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


# %% [8] OBSERVATION RECORD: what was known at each date (B, C, D), and what happened afterwards (A)
# Label of every variable: O observed, D derived mathematically from observations, M model-dependent estimate, X proxy
VARS = {
    # starting conditions (matching covariates)
    "E63": ("D", "63-session own relative energy (market and sector removed, robust standardised sum / sqrt 63)"),
    "vol": ("M", "log annualised residual volatility (robust Kalman)"),
    "size": ("O", "log 20-session average dollar volume (v1.1: raw close x raw volume)"),
    "beta": ("M", "market loading (robust Kalman, predictive)"),
    "dist_high": ("O", "log close / 252-session highest close"),
    # composition of the recent relative gain
    "conc5_63": ("D", "share of the 63-session positive relative return earned on its 5 largest days"),
    "on_63": ("D", "overnight relative return over 63 sessions / (sigma sqrt 63) (v1.1: market and sector removed, same loadings)"),
    "id_63": ("D", "intraday relative return (v1.1: total minus overnight day by day; on_63 + id_63 = the total over days with "
                   "an opening price; days without one are in c_miss; missing below 80% coverage)"),
    "earn_63": ("D", "relative return on earnings-window days over 63 sessions / (sigma sqrt 63) (v1.1: missing without coverage)"),
    "upfrac_63": ("D", "share of the 63 sessions with a positive relative return"),
    "run_63": ("D", "mean length of runs of positive relative returns (63 sessions)"),
    "ac1_126": ("D", "lag-1 autocorrelation of relative returns (126 sessions)"),
    "vr5_252": ("D", "variance ratio of 5-session relative returns (252 sessions)"),
    "clust_126": ("D", "volatility clustering: correlation of |relative return| with the previous day's (126)"),
    "dd_126": ("D", "largest relative pullback in 126 sessions, in units of sigma sqrt 21"),
    "newhigh_126": ("D", "share of the 126 sessions closing at a new relative high"),
    "since_high": ("D", "sessions since the 126-session relative high / 126"),
    "accel": ("D", "relative drift of the last 21 sessions minus the 42 before, in sigma per session"),
    "updvol_63": ("O", "log mean dollar volume on positive relative days / on negative relative days (63)"),
    # energy layers and relationships
    "E21": ("D", "21-session own relative energy"), "E126": ("D", "126-session own relative energy"),
    "E252": ("D", "252-session own relative energy"),
    "EP63": ("M", "63-session peer-layer energy (mean standardised move of the 10 peers)"),
    "EU63": ("M", "63-session idiosyncratic energy (own move after the peer layer)"),
    "tMS": ("M", "drift filter t-statistic of the own relative move (local level, discount 0.99)"),
    "coh": ("M", "peer cohesion: mean shrunk correlation with the 10 peers (126 sessions)"),
    "dcoh63": ("M", "change in peer cohesion over 63 sessions (negative: decoupling)"),
    "peer_breadth": ("D", "share of the 10 peers with positive 63-session own energy"),
    "lead_gap": ("D", "own 63-session energy minus the peers' mean (positive: the stock leads its group)"),
    "peers_prior": ("D", "peers' mean 21-session energy 21 sessions ago (did the group move first?)"),
    "dn_asym": ("D", "market loading on market-down days minus on up days (252 sessions)"),
    # liquidity and pressure (proxies, never verified flows)
    "abvol": ("X", "log 20 / 120-session dollar volume (abnormal activity; never a verified inflow)"),
    "amihud": ("X", "log Amihud price impact, 20 sessions (raw dollar volume)"),
    "press": ("X", "close-location value weighted by dollar volume, 21 sessions (pressure proxy, not a flow)"),
    "jumps63": ("D", "number of 4-sigma relative moves in 63 sessions"),
}
MECH = [v for v in VARS if v not in ("E63", "vol", "size", "beta", "dist_high")]
VARS_EXTRA = {   # v1.1 dynamics variables (not in the v1.0 tables)
    "peerE21": ("D", "peers' mean 21-session own relative energy (peers in force at the date)"),
    "peerE63": ("D", "peers' mean 63-session own relative energy"),
    "E63_lag21": ("D", "own 63-session energy 21 sessions earlier"),
    "peerE63_lag21": ("D", "the same peers' mean 63-session energy 21 sessions earlier"),
    "c_earn": ("D", "relative return on earnings-window days (63 sessions, sigma sqrt 63; only with coverage)"),
    "c_jump": ("D", "relative return on non-earnings 4-sigma days"),
    "c_on": ("D", "overnight relative return on the other days"),
    "c_id": ("D", "intraday relative return on the other days"),
    "c_miss": ("D", "relative return on days without an opening price (split unknown)"),
}
V10_VARS = ("on_63", "id_63", "earn_63", "size", "abvol", "amihud", "press", "updvol_63")
CORE = ["conc5_63", "on_63", "earn_63", "newhigh_126", "dd_126", "accel", "updvol_63", "E126", "EP63", "EU63", "coh",
        "dcoh63", "peer_breadth", "lead_gap", "abvol", "press"]


def _cum(x):
    return np.nancumsum(x, axis=0)


def obs_features(S, A, EW, t, cols):
    """state of the rel columns @@BT@@cols@@BT@@ at session t from data up to and including t (dict of arrays)"""
    relc = S["relc"]
    J = relc[cols]
    n = len(cols)
    sig = S["sig_ff"][t, cols]
    f = {}
    with np.errstate(all="ignore"):
        f["E63"] = energy(S, "MS", 63, t, cols)
        for h in (21, 126, 252):
            f[f"E{h}"] = energy(S, "MS", h, t, cols)
        f["EP63"], f["EU63"] = energy(S, "P", 63, t, cols), energy(S, "U", 63, t, cols)
        f["tMS"] = S["tMS"][t, cols]
        f["vol"] = np.log(sig * np.sqrt(252))
        c = A["C"][max(0, t - 251):t + 1, J].astype(float)
        f["dist_high"] = np.log(c[-1] / np.nanmax(c, axis=0))
        v = np.where(A["REAL"][max(0, t - 19):t + 1, J], A["C"][max(0, t - 19):t + 1, J] * A["V"][max(0, t - 19):t + 1, J], np.nan)
        f["size_v10"] = np.log(np.nanmean(v, axis=0))
        f["size"] = np.log(np.nanmean(S["dv_raw"][max(0, t - 19):t + 1, cols].astype(float), axis=0))
        f["beta"] = S["beta_ff"][t, cols]
        z = S["z"].astype(float)
        Z63 = z[t - 62:t + 1, cols]
        Zf = np.nan_to_num(Z63)
        pos = np.where(Zf > 0, Zf, 0.0)
        top5 = -np.sort(-pos, axis=0)[:5].sum(0)
        f["conc5_63"] = np.where(pos.sum(0) > 0, top5 / np.maximum(pos.sum(0), 1e-12), np.nan)
        sc = sig * np.sqrt(63)
        zon10 = np.nan_to_num(S["z_on_v10"][t - 62:t + 1, cols].astype(float))
        f["on_63_v10"] = zon10.sum(0) / sc
        f["id_63_v10"] = (Zf.sum(0) - zon10.sum(0)) / sc
        # v1.1 K2: overnight and intraday with the same market and sector attribution; they sum to the total exactly
        zon = S["z_on"][t - 62:t + 1, cols].astype(float)
        zid = S["z_id"][t - 62:t + 1, cols].astype(float)
        spl = np.isfinite(zon) & np.isfinite(Z63)
        f["on_cov"] = np.where(np.isfinite(Z63).sum(0) > 0, spl.sum(0) / np.maximum(np.isfinite(Z63).sum(0), 1), np.nan)
        okc = f["on_cov"] >= 0.8
        f["on_63"] = np.where(okc, np.where(spl, zon, 0).sum(0) / sc, np.nan)
        f["id_63"] = np.where(okc, np.where(spl, zid, 0).sum(0) / sc, np.nan)
        we = EW[t - 62:t + 1, J]
        ew = (we >= 0) & (we <= t)                          # only earnings windows that had ended by the close of t
        f["earn_63_v10"] = np.where(ew.any(0), (Zf * ew).sum(0) / sc, 0.0) if S.get("EW_ok") else np.full(n, np.nan)
        # v1.1 K3: coverage = a vendor listing for the name within COV_SESSIONS before t (point in time)
        el = S["EL"][t, J].astype(int) if "EL" in S else np.full(n, -1)
        covered = (el >= 0) & (t - el <= COV_SESSIONS) & bool(S.get("EW_ok"))
        f["earn_status"] = np.where(~covered, 0, np.where(ew.any(0), 2, 1)).astype(float)
        f["earn_63"] = np.where(covered, (Zf * ew).sum(0) / sc, np.nan)
        # v1.1 composition of the 63-session relative return: each day in exactly one bucket
        jm = S["jump"][t - 62:t + 1, cols] & np.isfinite(Z63)
        e_day = ew & covered[None, :] & np.isfinite(Z63)
        j_day = jm & ~e_day
        s_day = spl & ~e_day & ~j_day
        m_day = np.isfinite(Z63) & ~e_day & ~j_day & ~s_day
        f["c_earn"] = np.where(covered, np.where(e_day, Zf, 0).sum(0) / sc, np.nan)
        f["c_jump"] = np.where(j_day, Zf, 0).sum(0) / sc
        f["c_on"] = np.where(s_day, np.nan_to_num(zon), 0).sum(0) / sc
        f["c_id"] = np.where(s_day, np.nan_to_num(zid), 0).sum(0) / sc
        f["c_miss"] = np.where(m_day, Zf, 0).sum(0) / sc
        f["c_total"] = Zf.sum(0) / sc
        fin = np.isfinite(Z63)
        f["upfrac_63"] = np.where(fin.sum(0) >= 40, (Z63 > 0).sum(0) / np.maximum(fin.sum(0), 1), np.nan)
        up = (Zf > 0).astype(int)
        starts = np.vstack([up[:1], (up[1:] == 1) & (up[:-1] == 0)]).sum(0)
        f["run_63"] = np.where(starts > 0, up.sum(0) / np.maximum(starts, 1), 0.0)
        Z126 = np.nan_to_num(z[t - 125:t + 1, cols])
        a, b = Z126[1:], Z126[:-1]
        am, bm = a - a.mean(0), b - b.mean(0)
        f["ac1_126"] = (am * bm).sum(0) / np.sqrt((am * am).sum(0) * (bm * bm).sum(0))
        aa, ab_ = np.abs(a) - np.abs(a).mean(0), np.abs(b) - np.abs(b).mean(0)
        f["clust_126"] = (aa * ab_).sum(0) / np.sqrt((aa * aa).sum(0) * (ab_ * ab_).sum(0))
        X = np.cumsum(Z126, axis=0)
        runmax = np.maximum.accumulate(X, axis=0)
        f["dd_126"] = (runmax - X).max(0) / (sig * np.sqrt(21))
        f["newhigh_126"] = (X >= runmax - 1e-12).mean(0)
        f["since_high"] = (125 - np.argmax(X, axis=0)) / 126.0
        f["accel"] = (Z126[-21:].mean(0) - Z126[-63:-21].mean(0)) / sig
        Z252 = np.nan_to_num(z[t - 251:t + 1, cols])
        s5 = pd.DataFrame(Z252).rolling(5).sum().to_numpy()[4:]
        f["vr5_252"] = np.nanvar(s5, axis=0) / (5 * np.var(Z252, axis=0))
        vv = np.where(A["REAL"][t - 62:t + 1, J], A["V"][t - 62:t + 1, J].astype(float), np.nan)
        upv = np.nanmean(np.where(Z63 > 0, vv, np.nan), axis=0)
        dnv = np.nanmean(np.where(Z63 < 0, vv, np.nan), axis=0)
        f["updvol_63_v10"] = np.log(upv / dnv)
        dd_ = S["dv_raw"][t - 62:t + 1, cols].astype(float)      # v1.1: dollar volume (a split inside the window cannot move it)
        f["updvol_63"] = np.log(np.nanmean(np.where(Z63 > 0, dd_, np.nan), axis=0) / np.nanmean(np.where(Z63 < 0, dd_, np.nan), axis=0))
        coh = S["COH"]
        f["coh"] = coh[t, cols].astype(float)
        f["dcoh63"] = coh[t, cols].astype(float) - coh[t - 63, cols].astype(float)
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        e63_all = energy(S, "MS", 63, t, np.arange(len(relc)))
        e21_prev = energy(S, "MS", 21, t - 21, np.arange(len(relc)))
        e21_all = energy(S, "MS", 21, t, np.arange(len(relc)))
        e63_prev = energy(S, "MS", 63, t - 21, np.arange(len(relc)))
        f["E63_lag21"] = e63_prev[cols]
        if k >= 0:
            pe = S["PEER_SETS"][k][cols]                       # peers in force at t (decided at the last weekly update)
            okp = pe >= 0
            pv = np.where(okp, e63_all[np.maximum(pe, 0)], np.nan)
            f["peer_breadth"] = np.where(okp.sum(1) >= 5, np.nansum(pv > 0, axis=1) / np.maximum(np.isfinite(pv).sum(1), 1), np.nan)
            f["lead_gap"] = f["E63"] - np.nanmean(pv, axis=1)
            pp = np.where(okp, e21_prev[np.maximum(pe, 0)], np.nan)
            f["peers_prior"] = np.nanmean(pp, axis=1)
            enough = np.isfinite(pv).sum(1) >= 5
            f["peerE63"] = np.where(enough, np.nanmean(pv, axis=1), np.nan)
            f["peerE21"] = np.where(enough, np.nanmean(np.where(okp, e21_all[np.maximum(pe, 0)], np.nan), axis=1), np.nan)
            f["peerE63_lag21"] = np.where(enough, np.nanmean(np.where(okp, e63_prev[np.maximum(pe, 0)], np.nan), axis=1), np.nan)
        else:
            f["peer_breadth"] = f["lead_gap"] = f["peers_prior"] = np.full(n, np.nan)
            f["peerE63"] = f["peerE21"] = f["peerE63_lag21"] = np.full(n, np.nan)
        lr = S["lr"][t - 251:t + 1, J].astype(float)
        fm = S["fM"][t - 251:t + 1]
        dn, upm = (fm < 0) & np.isfinite(fm), (fm > 0) & np.isfinite(fm)
        lrn = np.nan_to_num(lr)
        bd = (lrn[dn] * fm[dn][:, None]).sum(0) / max((fm[dn] ** 2).sum(), 1e-12)
        bu = (lrn[upm] * fm[upm][:, None]).sum(0) / max((fm[upm] ** 2).sum(), 1e-12)
        f["dn_asym"] = bd - bu
        f["abvol"], f["amihud"] = S["dv_ratio_l"][t, cols].astype(float), S["amihud_l"][t, cols].astype(float)
        f["press"], f["jumps63"] = S["pressure"][t, cols].astype(float), S["jumps63"][t, cols].astype(float)
        f["abvol_v10"], f["amihud_v10"] = S["dv_ratio_l_v10"][t, cols].astype(float), S["amihud_l_v10"][t, cols].astype(float)
        f["press_v10"] = S["pressure_v10"][t, cols].astype(float)
        lr63 = S["lr"][t - 62:t + 1, J].astype(float)
        f["vol63_raw"] = np.nanstd(lr63, axis=0) * np.sqrt(252)          # total (not residual) volatility, for absolute ranks
    return f


def outcomes_v10(S, A, cal, t, cols):
    """v1.0 outcomes, unchanged, kept for the comparison: the path is read from fill-forward closes (so a name whose
    data ends without a QC delisting event keeps a flat price while the factors move on), and a name that stopped
    trading counts as complete at its last price."""
    relc = S["relc"]
    J = relc[cols]
    T = len(cal)
    H = max(OUT_H)
    hi = min(t + H, T - 1)
    L = np.log(A["C"][t:hi + 1, J].astype(float))
    fin = np.isfinite(L)
    last = np.where(fin.any(0), fin.shape[0] - 1 - np.argmax(fin[::-1], axis=0), 0)
    dl = S.get("DLROW")
    if dl is not None:                                  # a QC delisting event inside the window ends the path there
        ev = dl[J]
        evk = np.where((ev > t) & (ev <= hi), ev - t, 10 ** 6)
        last = np.minimum(last, evk)
        L = np.where(np.arange(L.shape[0])[:, None] <= last[None, :], L, np.nan)
    Lf = pd.DataFrame(L).ffill().to_numpy()
    cfm = np.cumsum(np.nan_to_num(S["fM"]))
    cfs = np.cumsum(S["FSEC"], axis=0)
    sec = S["SEC"][t, J].astype(int)
    b, c = np.nan_to_num(S["beta_ff"][t, cols], nan=1.0), np.nan_to_num(S["cload_ff"][t, cols])
    rr = np.minimum(np.arange(hi - t + 1)[:, None], last[None, :])      # factor paths stop when the name stops trading
    fmp = cfm[t + rr] - cfm[t]
    fsp = cfs[t + rr, sec[None, :]] - cfs[t, sec][None, :]
    rel = (Lf - Lf[0]) - b * fmp - c * fsp
    raw = Lf - Lf[0]
    out = {}
    for h in OUT_H:
        k = min(h, hi - t)
        seg_rel, seg_raw = rel[:k + 1], raw[:k + 1]
        rm = np.maximum.accumulate(seg_rel, axis=0)
        rpm = np.maximum.accumulate(seg_raw, axis=0)
        ended = last < k                                       # the name stopped trading inside the window
        complete = (t + h <= T - 1) | ended
        out[h] = dict(rel=seg_rel[-1], raw=seg_raw[-1], reldd=(rm - seg_rel).max(0), mfe=seg_rel.max(0), mae=seg_rel.min(0),
                      rawdd=1 - np.exp(-(rpm - seg_raw).max(0)), delisted=ended, complete=complete)
    return out


def fwd_energy(S, cols, t, h, nm="MS"):
    """standardised layer sum over sessions t+1..t+h / sqrt(h) (an outcome: future information); NaN if fewer than 80%
    of those sessions have a value or the window passes the data end"""
    cs, cn = S["CS_" + nm], S["CN_" + nm]
    if t + h > cs.shape[0] - 1:
        return np.full(len(cols), np.nan)
    n_ = cn[t + h, cols] - cn[t, cols]
    return np.where(n_ >= 0.8 * h, (cs[t + h, cols] - cs[t, cols]) / np.sqrt(h), np.nan)


def outcomes(S, A, cal, t, cols):
    """v1.1 (K4) realised paths after t (sessions t+1..t+h): relative return with the loadings fixed at t, raw return,
    relative drawdown, best and worst relative excursion, raw drawdown. The path is read from real trades only and ends
    at the last real trade in the window (or a QC delisting event); after that nothing is known, so an outcome is
    complete only if the name traded to the end of the horizon. 'stopped' rows keep their values to the last trade (the
    last-trade variant) and are reported separately with bounds; 'stop_event' = the stop matches a QC delisting event.
    Also: own and peer forward energies (peers in force at t) over 63 and 189 sessions."""
    relc = S["relc"]
    J = relc[cols]
    T = len(cal)
    H = max(OUT_H)
    hi = min(t + H, T - 1)
    hi2 = min(t + H + STALE_MAX, T - 1)                 # look a little past the window: a one-day gap at t + 252 is no stop
    RE = A["REAL"][t:hi2 + 1, J].copy()
    RE[0] = True
    evk = np.full(len(cols), 10 ** 6)
    dm = S.get("DLMAT")
    if dm is not None:                                  # the first QC delisting event on or after t ends the path there
        ev = dm[J]
        ev = np.where(ev >= t, ev, 10 ** 6).min(1)
        evk = np.where(ev <= hi2, ev - t, 10 ** 6)
        RE &= (np.arange(RE.shape[0])[:, None] <= evk[None, :])
    last = RE.shape[0] - 1 - np.argmax(RE[::-1], axis=0)   # last real trade in [t, hi2] (0 at least: the date itself)
    L = np.where(RE[:hi - t + 1], np.log(A["C"][t:hi + 1, J].astype(float)), np.nan)
    L[0] = np.log(A["C"][t, J].astype(float))           # the price at the date (a real trade within STALE_MAX sessions)
    # sessions since the last real trade, at each offset (a halt: the price at t + k would be stale)
    idx_ = np.where(RE[:hi - t + 1], np.arange(hi - t + 1)[:, None], -10 ** 6)
    stale = np.arange(hi - t + 1)[:, None] - np.maximum.accumulate(idx_, axis=0)
    Lf = pd.DataFrame(L).ffill().to_numpy()
    cfm = np.cumsum(np.nan_to_num(S["fM"]))
    cfs = np.cumsum(S["FSEC"], axis=0)
    sec = S["SEC"][t, J].astype(int)
    b, c = np.nan_to_num(S["beta_ff"][t, cols], nan=1.0), np.nan_to_num(S["cload_ff"][t, cols])
    rr = np.minimum(np.arange(hi - t + 1)[:, None], last[None, :])      # factor paths stop when the name stops trading
    fmp = cfm[t + rr] - cfm[t]
    fsp = cfs[t + rr, sec[None, :]] - cfs[t, sec][None, :]
    rel = (Lf - Lf[0]) - b * fmp - c * fsp
    raw = Lf - Lf[0]
    out = {}
    for h in OUT_H:
        k = min(h, hi - t)
        seg_rel, seg_raw = rel[:k + 1], raw[:k + 1]
        rm = np.maximum.accumulate(seg_rel, axis=0)
        rpm = np.maximum.accumulate(seg_raw, axis=0)
        inside = t + h <= T - 1
        stopped = (last < k) & inside                          # no real trade from before t + k to past the window end
        fresh = stale[k] <= STALE_MAX                          # a real trade within STALE_MAX sessions on or before t + k
        out[h] = dict(rel=seg_rel[-1], raw=seg_raw[-1], reldd=(rm - seg_rel).max(0), mfe=seg_rel.max(0), mae=seg_rel.min(0),
                      rawdd=1 - np.exp(-(rpm - seg_raw).max(0)), stopped=stopped, stop_event=stopped & (evk <= k),
                      complete=inside & ~stopped & fresh, delisted=stopped)
    pk = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
    for h in (63, 189):
        out[h]["fwdE"] = fwd_energy(S, cols, t, h)
        if pk >= 0:
            pe = S["PEER_SETS"][pk][cols]
            fa = fwd_energy(S, np.arange(len(relc)), t, h)
            pv = np.where(pe >= 0, fa[np.maximum(pe, 0)], np.nan)
            out[h]["peer_fwdE"] = np.where(np.isfinite(pv).sum(1) >= 5, np.nanmean(pv, axis=1), np.nan)
        else:
            out[h]["peer_fwdE"] = np.full(len(cols), np.nan)
    return out


def observation_record(S, A, U, cal, EW, doubt=()):
    """one row per (weekly observation date, name in either study population): states at the date and realised outcomes.
    in_v10: the v1.0 population (adjusted dollar volume, no staleness or identity check). in_v11: raw dollar volume,
    a real trade within STALE_MAX sessions, identity not doubtful. Both are kept so the corrections can be compared."""
    relc = S["relc"]
    T = len(cal)
    wk = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    lo, hi = pd.Timestamp(OBS_FROM), pd.Timestamp(OBS_TO)
    dates = [int(t) for t in wk if lo <= cal[t] <= hi and t >= 260]
    cnt_obs = np.cumsum(np.isfinite(S["z"]), axis=0)
    REALr = A["REAL"][:, relc]
    lastreal = pd.DataFrame(np.where(REALr, np.arange(T)[:, None], np.nan)).ffill().to_numpy()
    bad = np.zeros(len(relc), bool)
    bad[[int(S["relpos"][j]) for j in doubt if S["relpos"][j] >= 0]] = True
    rows = []
    t0 = _time.time()
    for n_d, t in enumerate(dates):
        J = relc
        with np.errstate(all="ignore"):
            dv20 = np.nanmean(np.where(A["REAL"][t - 19:t + 1, J], A["C"][t - 19:t + 1, J] * A["V"][t - 19:t + 1, J], np.nan), axis=0)
            dv20r = np.nanmean(S["dv_raw"][t - 19:t + 1].astype(float), axis=0)
        base = (S["OBS"][t, J] & (S["PRC"][t, J] >= MIN_PRICE) & (cnt_obs[t] >= MIN_HIST) & np.isfinite(S["sig_ff"][t]) &
                np.isfinite(A["C"][t, J]))
        ok10 = base & (dv20 >= MIN_DV)
        ok11 = base & (dv20r >= MIN_DV) & (t - lastreal[t] <= STALE_MAX) & ~bad
        cols = np.nonzero(ok10 | ok11)[0]
        if not len(cols):
            continue
        f = obs_features(S, A, EW, t, cols)
        o = outcomes(S, A, cal, t, cols)
        o10 = outcomes_v10(S, A, cal, t, cols)
        D = pd.DataFrame(f)
        D.insert(0, "col", cols)
        D.insert(0, "t", t)
        D["w"] = n_d
        D["in_v10"], D["in_v11"] = ok10[cols], ok11[cols]
        D["sector"] = S["SEC"][t, relc[cols]]
        D["in_rel"] = S["REL"][t, relc[cols]]
        D["in_trade"] = S["TRD"][t, relc[cols]]
        D["rel63_past"] = np.nansum(S["z"][t - 62:t + 1, cols].astype(float), axis=0)
        D["sig_t"] = S["sig_ff"][t, cols]
        for k_, j_ in (("mkt_vol", 1), ("mkt_breadth", 2), ("mkt_corr", 5)):
            D[k_] = S["m_level"][t, j_]
        for h, d in o.items():
            for k_, v_ in d.items():
                D[f"{k_}_{h}"] = v_
        for h, d in o10.items():
            if h == 21:
                continue
            for k_ in ("rel", "raw", "reldd", "rawdd", "complete", "delisted"):
                D[f"{k_}_v10_{h}"] = d[k_]
        rows.append(D)
        if n_d % 26 == 0:
            el = _time.time() - t0
            print(f"   {cal[t].date()}: {len(cols):,} names observed ({el:.0f}s, about {el / (n_d + 1) * (len(dates) - n_d - 1):.0f}s left)")
    R = pd.concat(rows, ignore_index=True)
    for c_ in R.columns:
        if R[c_].dtype == np.float64 and c_ not in ("t",):
            R[c_] = R[c_].astype(np.float32)
    R["date"] = cal[R["t"].to_numpy()]
    R["month"] = R["date"].dt.to_period("M").astype(str)
    yr = R["date"].dt.year.to_numpy()
    lab = np.full(len(R), None, object)
    for nm_, y0, y1 in SUBP:
        lab[(yr >= y0) & (yr <= y1)] = nm_
    R["period"] = lab
    lev, sd = S["m_level"], None
    for nm, k in (("m_vol", 1), ("m_breadth", 2), ("m_corr", 5)):
        x = pd.Series(lev[:, k])
        q1 = x.expanding(min_periods=250).quantile(1 / 3).to_numpy()
        q2 = x.expanding(min_periods=250).quantile(2 / 3).to_numpy()
        tt = R["t"].to_numpy()
        lab = np.where(lev[tt, k] <= q1[tt], "low", np.where(lev[tt, k] <= q2[tt], "mid", "high")).astype(object)
        lab[~(np.isfinite(q1[tt]) & np.isfinite(q2[tt]) & np.isfinite(lev[tt, k]))] = None   # not enough history yet
        R[nm] = lab
    print(f"Observation record: {len(R):,} rows on {R['t'].nunique()} weekly dates ({int(R['in_v11'].sum()):,} in the v1.1 population, "
          f"{int(R['in_v10'].sum()):,} in v1.0's); {R['col'].nunique():,} names; v1.1 complete 252-session outcomes "
          f"{R.loc[R['in_v11'], 'complete_252'].mean():.3f}; stopped trading within 252 sessions {R.loc[R['in_v11'], 'stopped_252'].mean():.4f}")
    return R


def view(Rall, which="v11"):
    """the record as one population sees it: v11 = corrected measurements; v10 = v1.0's population, features and
    outcomes under their v1.0 names (for the side-by-side comparison)"""
    if which == "v11":
        return Rall[Rall["in_v11"].to_numpy(bool)].reset_index(drop=True)
    D = Rall[Rall["in_v10"].to_numpy(bool)].reset_index(drop=True).copy()
    for v in V10_VARS:
        D[v] = D[v + "_v10"]
    for h in (63, 189, 252):
        for k_ in ("rel", "raw", "reldd", "rawdd", "complete", "delisted"):
            D[f"{k_}_{h}"] = D[f"{k_}_v10_{h}"]
    return D


# %% [9] RETROSPECTIVE TREND-EPISODE RECORD (describes what happened; never an input to a state)
def episodes(S, A, cal, theta):
    """Swings of each stock's cumulative relative path X (sum of the robust-Kalman relative returns) with a reversal
    threshold of theta x sigma x sqrt(21) (sigma: the stock's own residual volatility at the extreme). An upswing runs from
    a confirmed trough to the peak before a confirmed reversal. Trend episode: at least EP_MIN_LEN sessions and a gain of at
    least two thresholds; otherwise a failed start. Phases inside a trend episode (21-session slope against the
    episode's average slope): acceleration (>1.5x), consolidation (|slope| < 0.25x), pullback (more than one 21-session
    sigma below the episode's running peak), advance (the rest); deterioration: the decline from the peak to confirmation."""
    z = np.nan_to_num(S["z"].astype(float))
    sig = S["sig_ff"]
    T, Nr = z.shape
    X = np.cumsum(z, axis=0)
    rows = []
    for j in range(Nr):
        valid = np.nonzero(np.isfinite(sig[:, j]) & np.isfinite(S["z"][:, j]))[0]
        if len(valid) < 300:
            continue
        a0 = valid[0]
        x, s = X[:, j], sig[:, j]
        mode, ext_i, ext_v = 0, a0, x[a0]
        trough_i = a0
        for t in range(a0 + 1, valid[-1] + 1):
            if not np.isfinite(s[t]):
                continue
            thr = theta * s[ext_i] * np.sqrt(21) if np.isfinite(s[ext_i]) else theta * s[t] * np.sqrt(21)
            if mode >= 0:                                   # in an upswing (or undecided): track the peak
                if x[t] > ext_v:
                    ext_i, ext_v = t, x[t]
                elif ext_v - x[t] >= thr:                   # reversal confirmed: the upswing trough_i -> ext_i is complete
                    if mode == 1:
                        rows.append((j, trough_i, ext_i, t, x[ext_i] - x[trough_i], thr))
                    mode, trough_i, ext_i, ext_v = -1, t, t, x[t]
            if mode == -1:                                  # in a downswing: track the trough
                if x[t] < ext_v:
                    ext_i, ext_v = t, x[t]
                elif x[t] - ext_v >= thr:
                    mode, trough_i = 1, ext_i
                    ext_i, ext_v = t, x[t]
            if mode == 0 and x[t] - x[a0] >= thr:
                mode, trough_i = 1, a0
        if mode == 1:                                       # an upswing still running when the data (or the name) ends
            rows.append((j, trough_i, ext_i, -1, x[ext_i] - x[trough_i], theta * s[ext_i] * np.sqrt(21)))
    E = pd.DataFrame(rows, columns=["col", "start", "peak", "confirm", "gain", "thr"])
    E["open"] = E["confirm"] < 0
    E.loc[E["open"], "confirm"] = E.loc[E["open"], "peak"]
    if not len(E):
        return E
    E["dur"] = E["peak"] - E["start"]
    E["trend"] = (E["dur"] >= EP_MIN_LEN) & (E["gain"] >= 2 * E["thr"])
    C = A["C"][:, S["relc"]].astype(float)
    acc, con, pb, adv, npb, mpb, rawr = ([] for _ in range(7))
    for r in E.itertuples():
        seg = X[r.start:r.peak + 1, r.col]
        L = len(seg)
        rawr.append(np.log(C[r.peak, r.col] / C[r.start, r.col]) if C[r.start, r.col] > 0 else np.nan)
        if L < 22:
            acc.append(np.nan); con.append(np.nan); pb.append(np.nan); adv.append(np.nan); npb.append(0); mpb.append(np.nan)
            continue
        avg = (seg[-1] - seg[0]) / (L - 1)
        sl = np.r_[np.full(21, np.nan), (seg[21:] - seg[:-21]) / 21]
        s21 = sig[r.start:r.peak + 1, r.col] * np.sqrt(21)
        dd = np.maximum.accumulate(seg) - seg
        is_pb = dd > s21
        is_acc = ~is_pb & (sl > 1.5 * avg)
        is_con = ~is_pb & ~is_acc & (np.abs(sl) < 0.25 * abs(avg))
        okk = np.isfinite(sl)
        acc.append(is_acc[okk].mean()); con.append(is_con[okk].mean()); pb.append(is_pb[okk].mean())
        adv.append(1 - acc[-1] - con[-1] - pb[-1])
        npb.append(int(((is_pb[1:]) & (~is_pb[:-1])).sum()))
        mpb.append(float((dd / s21).max()))
    E["raw"], E["acc"], E["cons"], E["pullback"], E["advance"] = rawr, acc, con, pb, adv
    E["n_pullbacks"], E["max_pullback_sig"] = npb, mpb
    E["deterioration"] = E["confirm"] - E["peak"]
    E["theta"] = theta
    return E
