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
    """state of the rel columns `cols` at session t from data up to and including t (dict of arrays)"""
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


