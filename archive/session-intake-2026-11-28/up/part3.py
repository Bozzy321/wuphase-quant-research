# %% [10] OUTCOME CLASSES, UNCERTAINTY, COMPARISONS
def classify(R, q_em=EMERGING_Q, q_tr=TREND_Q):
    """within each observation date, on returns in units of each stock's own sigma (so the labels do not simply pick
    volatile stocks): emerging = top (1 - q_em) of the trailing 63-session relative return; for each horizon, trend =
    realised relative return in the top (1 - q_tr) with a relative drawdown of at most TREND_DD of the gain; fail =
    below the median. Ranks use complete outcomes only. Severe drawdown stays in raw price terms (a 30% loss)."""
    sc = R["sig_t"]                                         # every rank uses returns in units of the stock's own sigma
    e = R["rel63_past"] / (sc * np.sqrt(63))
    em = e >= e.groupby(R["t"]).transform(lambda x: x.quantile(q_em))
    out = {"emerging": em.to_numpy()}
    for h in (63, 189, 252):
        ok = R[f"complete_{h}"].to_numpy(bool)
        v = (R[f"rel_{h}"] / (sc * np.sqrt(h))).where(ok)
        gq = v.groupby(R["t"])
        hi = gq.transform(lambda x: x.quantile(q_tr))
        md = gq.transform("median")
        tr = (v >= hi) & (R[f"reldd_{h}"] <= TREND_DD * R[f"rel_{h}"].clip(lower=0))
        out[f"trend_{h}"] = np.where(ok, tr.to_numpy(), np.nan)
        out[f"fail_{h}"] = np.where(ok, (v < md).to_numpy(), np.nan)
        out[f"severe_{h}"] = np.where(ok, (R[f"rawdd_{h}"] >= SEVERE_DD).to_numpy(), np.nan)
        # v1.1: absolute (price) outcomes kept apart from relative ones. abs_trend = top (1 - q_tr) of the raw return in
        # units of the stock's own total volatility, a positive raw return, and a raw drawdown (log) of at most TREND_DD
        # of the raw gain; abs_up = the raw price rose
        va = (R[f"raw_{h}"] / (R["vol63_raw"] * np.sqrt(h / 252.0))).where(ok)
        ha = va.groupby(R["t"]).transform(lambda x: x.quantile(q_tr))
        ddl = -np.log(np.clip(1 - R[f"rawdd_{h}"].astype(float), 1e-9, None))
        at = (va >= ha) & (R[f"raw_{h}"] > 0) & (ddl <= TREND_DD * R[f"raw_{h}"].clip(lower=0))
        out[f"abs_trend_{h}"] = np.where(ok, at.to_numpy(), np.nan)
        out[f"abs_up_{h}"] = np.where(ok, (R[f"raw_{h}"] > 0).to_numpy(), np.nan)
    return out


def within_date_tercile(R, var, mask, by_vol=True):
    """L (0) / M (1) / H (2) of var within each date among rows in mask, and (by_vol) within each date's volatility
    tercile, so a variable that merely tracks volatility cannot create a difference. A variable where more than 30% of
    the rows share one value (mostly zero) is split into L = that value and H = above it instead."""
    x = R[var].where(mask)
    keys = [R["t"]]
    if by_vol:
        vt = R["vol"].where(mask).groupby(R["t"]).rank(pct=True)
        keys.append(np.where(vt.isna(), -1, np.minimum((vt * 3).astype(float).fillna(0).astype(int), 2)))
    xv = x.dropna()
    if len(xv) and xv.value_counts().iloc[0] > 0.3 * len(xv):
        mode_v = xv.value_counts().index[0]
        return np.where(x.isna(), np.nan, np.where(x <= mode_v, 0, 2))
    pr = x.groupby(keys).rank(pct=True)
    return np.where(pr.isna(), np.nan, np.where(pr <= 1 / 3, 0, np.where(pr <= 2 / 3, 1, 2)))


def boot_means(month, groups, y, B=BOOT, seed=SEED, block=1):
    """means of y per group; bootstrap by moving blocks of @@BT@@block@@BT@@ consecutive calendar months (set to at least the
    outcome horizon, so overlapping outcome windows are resampled together). Returns (groups, means, counts, replicate
    means); a replicate without rows for a group gives NaN, never 0."""
    ok = np.isfinite(y) & pd.notna(groups)
    mo, gr, yy = np.asarray(month)[ok], np.asarray(groups)[ok], np.asarray(y, float)[ok]
    if not len(yy):
        return np.array([]), np.array([]), np.array([]), np.zeros((B, 0))
    um, im = np.unique(mo, return_inverse=True)
    ug, ig = np.unique(gr, return_inverse=True)
    Sm = np.zeros((len(um), len(ug)))
    Nm = np.zeros((len(um), len(ug)))
    np.add.at(Sm, (im, ig), yy)
    np.add.at(Nm, (im, ig), 1)
    mean = Sm.sum(0) / np.maximum(Nm.sum(0), 1)
    rng = np.random.default_rng(seed)
    # calendar position of each month present, so blocks are consecutive months (circular over the sample)
    per = pd.PeriodIndex(um, freq="M")
    pos = (per.year * 12 + per.month).to_numpy()
    pos = pos - pos.min()
    span = int(pos.max()) + 1
    L = max(1, min(int(block), span))
    nb = int(np.ceil(span / L))
    W = np.zeros((B, len(um)))
    pidx = {p: k for k, p in enumerate(pos)}
    for b in range(B):
        for st in rng.integers(0, span, nb):
            for p in range(st, st + L):
                k = pidx.get(p % span)
                if k is not None:
                    W[b, k] += 1
    den = W @ Nm
    with np.errstate(invalid="ignore", divide="ignore"):
        bm = np.where(den > 0, (W @ Sm) / np.where(den > 0, den, 1), np.nan)
    return ug, mean, Nm.sum(0), bm


def diff_ci(ug, bm, mean, a, b):
    """mean[b] - mean[a] and its 90% month-bootstrap interval"""
    ia, ib = list(ug).index(a), list(ug).index(b)
    d = bm[:, ib] - bm[:, ia]
    return mean[ib] - mean[ia], np.nanquantile(d, 0.05), np.nanquantile(d, 0.95)


def fmt_ci(d, lo, hi, pct=False):
    if not np.isfinite(d):
        return ""
    f = (lambda v: f"{v * 100:+.1f}") if pct else (lambda v: f"{v:+.3f}")
    star = "*" if (lo > 0 or hi < 0) else " "
    return f"{f(d)} [{f(lo)},{f(hi)}]{star}"


def t_conditional(R, C):
    """T4: conditional 3, 9 and 12 month outcomes of emerging stocks by each mechanism (within-date terciles)"""
    banner("T4  CONDITIONAL OUTCOMES OF EMERGING STOCKS BY MECHANISM (terciles L / H within each date and volatility tercile; 90% "
           "intervals from blocks of consecutive months as long as the horizon; * interval excludes 0)")
    em = C["emerging"].astype(bool)
    rows, sign_rows = [], []
    for v in MECH:
        g = within_date_tercile(R, v, em)
        if np.isfinite(g).sum() < 300:
            continue
        r = dict(variable=v, kind=VARS[v][0], n=int(np.isfinite(g).sum()))
        for h in (63, 189, 252):
            ug, m, n_, bm = boot_means(R["month"], g, C[f"trend_{h}"], block=h // 21)
            if 0 in ug and 2 in ug:
                r[f"P(trend{h}) L"] = m[list(ug).index(0)]
                r[f"P(trend{h}) H"] = m[list(ug).index(2)]
                r[f"H-L trend{h} (pp)"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)
        for key, lab, pct in (("fail_252", "H-L fail252 (pp)", True), ("severe_252", "H-L severe dd252 (pp)", True)):
            ug, m, n_, bm = boot_means(R["month"], g, C[key], block=12)
            if 0 in ug and 2 in ug:
                r[lab] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=pct)
        ok = R["complete_252"].to_numpy(bool)
        ug, m, n_, bm = boot_means(R["month"], np.where(ok, g, np.nan), R["rel_252"].to_numpy(), block=12)
        if 0 in ug and 2 in ug:
            r["mean rel252 L"], r["mean rel252 H"] = m[list(ug).index(0)], m[list(ug).index(2)]
            r["H-L rel252"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2))
        if "abs_trend_189" in C:
            ug, m, n_, bm = boot_means(R["month"], g, C["abs_trend_189"], block=9)
            if 0 in ug and 2 in ug:
                r["H-L abs_trend189 (pp)"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)
        if "stopped_252" in R:
            st = R["stopped_252"].to_numpy(bool)
            r["stopped252 L/H"] = f"{np.mean(st[g == 0]):.3f}/{np.mean(st[g == 2]):.3f}" if (g == 0).any() and (g == 2).any() else ""
        rows.append(r)
        sr = dict(variable=v)
        for p in SUBP_LABELS:
            msk = (R["period"] == p).to_numpy()
            ug, m, n_, bm = boot_means(R["month"][msk], g[msk], C["trend_189"][msk], block=9)
            if 0 in ug and 2 in ug:
                d, lo, hi = diff_ci(ug, bm, m, 0, 2)
                sr[p] = fmt_ci(d, lo, hi, pct=True)
                sr[p + "_d"], sr[p + "_sig"] = d, (lo > 0 or hi < 0)
        sign_rows.append(sr)
    T = pd.DataFrame(rows).set_index("variable")
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    chance([c for c in T.to_numpy().ravel()])
    S_ = pd.DataFrame(sign_rows).set_index("variable")
    print("\nH-L difference in P(trend over 189 sessions) by period (percentage points):")
    print(S_[[c for c in SUBP_LABELS if c in S_.columns]].to_string())
    return T, S_


def matched_pairs(R, C, h):
    """each trend-h emerging row matched to the nearest fail-h emerging row on the same date (same sector when one is
    within the caliper), on the standardised starting conditions E63, vol, size, beta, dist_high (Euclidean, caliper 1.0)"""
    em = C["emerging"].astype(bool)
    tr, fl = C[f"trend_{h}"] == 1, C[f"fail_{h}"] == 1
    cov = ["E63", "vol", "size", "beta", "dist_high"]
    pairs = []
    for t, idx in R.index[em].groupby(R["t"][em]).items():
        sub = R.loc[idx, cov]
        mu, sd = sub.mean(), sub.std().replace(0, np.nan)
        Zs = ((sub - mu) / sd).to_numpy()
        ti = np.array([i for k, i in enumerate(idx) if tr[i]])
        fi = np.array([i for k, i in enumerate(idx) if fl[i]])
        if not len(ti) or not len(fi):
            continue
        pos = {i: k for k, i in enumerate(idx)}
        Zt, Zf = Zs[[pos[i] for i in ti]], Zs[[pos[i] for i in fi]]
        okt, okf = np.isfinite(Zt).all(1), np.isfinite(Zf).all(1)
        ti, Zt, fi, Zf = ti[okt], Zt[okt], fi[okf], Zf[okf]
        if not len(ti) or not len(fi):
            continue
        D = np.sqrt(((Zt[:, None, :] - Zf[None, :, :]) ** 2).sum(2))
        st, sf = R["sector"].to_numpy()[ti], R["sector"].to_numpy()[fi]
        same = st[:, None] == sf[None, :]
        Dsame = np.where(same, D, np.inf)
        for a in range(len(ti)):
            k = int(np.argmin(Dsame[a]))
            if Dsame[a, k] <= 1.0:
                pairs.append((ti[a], fi[k], 1))
                continue
            k = int(np.argmin(D[a]))
            if D[a, k] <= 1.0:
                pairs.append((ti[a], fi[k], 0))
    return pd.DataFrame(pairs, columns=["i_trend", "i_fail", "same_sector"]), cov


def t_matched(R, C):
    """T5: what differed between matched trend and fail stocks that looked alike at the same date"""
    banner("T5  MATCHED COMPARISON: emerging stocks alike at the same date (momentum, volatility, size, beta, distance from "
           "high, sector) that later trended against those that failed")
    em = C["emerging"].astype(bool)
    out = {}
    for h in (63, 189, 252):
        Pp, cov = matched_pairs(R, C, h)
        if len(Pp) < 50:
            print(f"h={h}: only {len(Pp)} pairs; skipped")
            continue
        sd_all = R.loc[em, MECH + cov].std()
        bal = {c: ((R.loc[Pp["i_trend"], c].to_numpy() - R.loc[Pp["i_fail"], c].to_numpy()).mean() / sd_all[c]) for c in cov}
        rows = []
        mo = R["month"].to_numpy()[Pp["i_trend"].to_numpy()]
        for v in MECH:
            d = (R.loc[Pp["i_trend"], v].to_numpy() - R.loc[Pp["i_fail"], v].to_numpy()) / sd_all[v]
            ug, m, n_, bm = boot_means(mo, np.zeros(len(d)), d, block=h // 21)
            if not len(m):
                continue
            row = dict(variable=v, kind=VARS[v][0], pairs=int(n_[0]), std_diff=fmt_ci(m[0], np.nanquantile(bm[:, 0], 0.05),
                                                                                    np.nanquantile(bm[:, 0], 0.95)))
            for p in SUBP_LABELS:
                msk = R["period"].to_numpy()[Pp["i_trend"].to_numpy()] == p
                row[p] = np.nanmean(d[msk]) if msk.sum() >= 20 else np.nan
            row["_d"], row["_lo"], row["_hi"] = m[0], np.nanquantile(bm[:, 0], 0.05), np.nanquantile(bm[:, 0], 0.95)
            rows.append(row)
        T = pd.DataFrame(rows).set_index("variable").sort_values("_d")
        print(f"\nHorizon {h} sessions: {len(Pp):,} pairs ({Pp['same_sector'].mean():.0%} same sector). Balance after matching "
              f"(standardised trend minus fail): " + ", ".join(f"{k} {v:+.2f}" for k, v in bal.items()))
        print(T.drop(columns=["_d", "_lo", "_hi"]).to_string(float_format=lambda x: f"{x:+.3f}"))
        out[h] = T
    print("\nstd_diff: trend minus fail in units of the variable's standard deviation among emerging stocks, 90% month-bootstrap "
          "interval. A difference here is what separated alike stocks before their paths diverged; it is not yet a "
          "trading signal (no costs, no timing test beyond the observation date).")
    return out


INTERACTIONS = [("conc5_63", "press", "gain concentration x pressure"), ("newhigh_126", "abvol", "steady new highs x abnormal activity"),
                ("E126", "peer_breadth", "own energy x peer breadth"), ("EU63", "EP63", "idiosyncratic x peer energy"),
                ("earn_63", "newhigh_126", "earnings-driven gain x steady accumulation"), ("dd_126", "dcoh63", "pullback depth x decoupling"),
                ("lead_gap", "peers_prior", "leading the group x group moved first")]


def t_interactions(R, C):
    banner("T6  INTERACTIONS among emerging stocks: P(trend over 189 sessions) in the four corners (within-date terciles L/H); "
           "interaction = (HH - HL) - (LH - LL)")
    em = C["emerging"].astype(bool)
    rows = []
    for a, b, lab in INTERACTIONS:
        ga, gb = within_date_tercile(R, a, em), within_date_tercile(R, b, em)
        cell = np.where((ga == 0) & (gb == 0), "LL", np.where((ga == 0) & (gb == 2), "LH", np.where((ga == 2) & (gb == 0), "HL",
                        np.where((ga == 2) & (gb == 2), "HH", None))))
        cell = np.where(pd.isna(cell), None, cell)
        ug, m, n_, bm = boot_means(R["month"], cell, C["trend_189"], block=9)
        if len(ug) < 4:
            continue
        ix = {k: list(ug).index(k) for k in ug}
        inter = (bm[:, ix["HH"]] - bm[:, ix["HL"]]) - (bm[:, ix["LH"]] - bm[:, ix["LL"]])
        val = (m[ix["HH"]] - m[ix["HL"]]) - (m[ix["LH"]] - m[ix["LL"]])
        rows.append(dict(interaction=lab, A=a, B=b, LL=m[ix["LL"]], LH=m[ix["LH"]], HL=m[ix["HL"]], HH=m[ix["HH"]],
                         n_min=int(n_.min()), interaction_pp=fmt_ci(val, np.nanquantile(inter, 0.05), np.nanquantile(inter, 0.95), pct=True)))
    T = pd.DataFrame(rows)
    print(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    # regime x energy
    rr = []
    for v in ("E126", "EU63", "peer_breadth", "newhigh_126", "press"):
        g = within_date_tercile(R, v, em)
        for reg in ("m_vol", "m_breadth", "m_corr"):
            for lv in ("low", "mid", "high"):
                msk = (R[reg] == lv).to_numpy()
                ug, m, n_, bm = boot_means(R["month"][msk], g[msk], C["trend_189"][msk], block=9)
                if 0 in ug and 2 in ug:
                    rr.append(dict(variable=v, regime=reg, level=lv, n=int(n_.sum()), H_minus_L_pp=fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)))
    print("\nThe same mechanism under different market conditions (OBS-001 market state, point-in-time terciles): H-L in P(trend189)")
    print(pd.DataFrame(rr).pivot_table(index=["variable", "regime"], columns="level", values="H_minus_L_pp", aggfunc="first").to_string())
    base = []
    for reg in ("m_vol", "m_breadth", "m_corr"):
        for lv in ("low", "mid", "high"):
            msk = em & (R[reg] == lv).to_numpy()
            base.append(dict(regime=reg, level=lv, emerging_rows=int(msk.sum()), P_trend189=np.nanmean(C["trend_189"][msk]),
                             P_fail252=np.nanmean(C["fail_252"][msk]), P_severe252=np.nanmean(C["severe_252"][msk])))
    print("\nBase rates of emerging stocks by market condition:")
    print(pd.DataFrame(base).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    return T


def t_propagation(R, S, cal):
    """T7: does an impulse in one stock reach its peers? Impulse: top-decile 21-session own energy in U_rel on a date.
    Followers: its current peers that are not impulses themselves. Their realised relative return over the next 21 and 63
    sessions is compared with placebo followers drawn at random from U_rel on the same date, from the follower's own size
    tercile and own 21-session energy tercile, never an impulse name (so short-term reversal cannot create the gap)."""
    banner("T7  PROPAGATION: realised relative return of an impulse stock's peers against placebo names of the same size and "
           "recent energy")
    rng = np.random.default_rng(SEED + 5)
    rows = []
    for t, D in R.groupby("t"):
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        if k < 0:
            continue
        peers = S["PEER_SETS"][k]
        q = D["E21"].quantile(0.9)
        imp = D[(D["E21"] >= q) & D["in_rel"]]
        if not len(imp):
            continue
        pos = dict(zip(D["col"], D.index))
        imp_cols = set(imp["col"])
        def terc(x):
            pr = x.rank(pct=True)
            return np.where(pr.isna(), -1, np.minimum((pr * 3).fillna(0).astype(int), 2))
        size_t, e21_t = terc(D["size"]), terc(D["E21"])
        size_of = dict(zip(D["col"], size_t))
        e21_of = dict(zip(D["col"], e21_t))
        not_imp = ~D["col"].isin(imp["col"]).to_numpy()
        pool_by = {(s_, e_): D.index[(size_t == s_) & (e21_t == e_) & D["in_rel"].to_numpy() & not_imp].to_numpy()
                   for s_ in range(3) for e_ in range(3)}
        for r in imp.itertuples():
            fol = [p for p in peers[r.col] if p >= 0 and p in pos and p not in imp_cols]
            for p in fol:
                ip = pos[p]
                if size_of[p] < 0 or e21_of[p] < 0:
                    continue
                pl = pool_by[(size_of[p], e21_of[p])]
                pl = pl[pl != ip]
                if not len(pl):
                    continue
                ic = rng.choice(pl)
                rows.append((t, r.col, p, R.at[ip, "rel_21"], R.at[ip, "rel_63"], R.at[ic, "rel_21"], R.at[ic, "rel_63"],
                             size_of.get(r.col, 1), size_of[p], R.at[ip, "size"], R.at[ip, "complete_63"] and R.at[ic, "complete_63"]))
    P_ = pd.DataFrame(rows, columns=["t", "leader", "follower", "f21", "f63", "p21", "p63", "lead_size", "fol_size", "fol_dv", "complete"])
    if not len(P_):
        print("no impulse events")
        return P_
    P_ = P_[P_["complete"].astype(bool)]                  # follower and placebo both traded to the end of 63 sessions
    P_["month"] = cal[P_["t"].to_numpy()].to_period("M").astype(str)
    out = []
    for lab, msk in (("all", np.ones(len(P_), bool)), ("large leader, smaller follower", (P_["lead_size"] == 2) & (P_["fol_size"] < 2)),
                     ("follower in the most liquid third (stale-pricing control)", P_["fol_size"] == 2),
                     ("follower in the least liquid third", P_["fol_size"] == 0)):
        sub = P_[msk.to_numpy() if hasattr(msk, "to_numpy") else msk]
        if len(sub) < 50:
            continue
        for hh in (21, 63):
            d = (sub[f"f{hh}"] - sub[f"p{hh}"]).to_numpy()
            ug, m, n_, bm = boot_means(sub["month"], np.zeros(len(d)), d, block=max(1, hh // 21))
            out.append(dict(subset=lab, horizon=hh, events=int(n_[0]), follower=sub[f"f{hh}"].mean(), placebo=sub[f"p{hh}"].mean(),
                            excess=fmt_ci(m[0], np.nanquantile(bm[:, 0], 0.05), np.nanquantile(bm[:, 0], 0.95))))
    print(pd.DataFrame(out).to_string(index=False, float_format=lambda x: f"{x:+.4f}"))
    print("excess: follower minus placebo realised relative log return (market and sector removed with loadings fixed at the "
          "date). Peers are chosen from co-movement up to the date, so a positive excess is lead-lag in residual returns; it is "
          "not proof of causation, and the stale-pricing control row should show whether illiquidity explains it.")
    return P_


def t_decoupling(R, C):
    """T8: decoupling (falling cohesion) and crowding (high cohesion, high market correlation)"""
    banner("T8  DECOUPLING AND CROWDING")
    allm = np.ones(len(R), bool)
    Cf = classify_full(R)
    g = within_date_tercile(R, "dcoh63", allm)
    ge = within_date_tercile(R, "EU63", allm)
    rows = []
    for a in (0, 1, 2):
        for b in (0, 2):
            msk = (g == a) & (ge == b)
            rows.append(dict(decoupling_tercile=["decoupled (cohesion fell most)", "middle", "converging"][a],
                             idiosyncratic_energy=["low", "high"][b // 2], rows=int(msk.sum()),
                             P_trend252_all_stocks=np.nanmean(Cf["trend_252"][msk]), mean_rel252=np.nanmean(R["rel_252"].where(R["complete_252"])[msk])))
    print("All observed stocks (not only emerging): later 12-month trend by decoupling and idiosyncratic energy")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    em = C["emerging"].astype(bool)
    gc = within_date_tercile(R, "coh", em)
    rows = []
    for a in (0, 2):
        for reg in ("low", "high"):
            msk = (gc == a) & (R["m_corr"] == reg).to_numpy()
            rows.append(dict(cohesion=["low", "high"][a // 2], market_correlation=reg, rows=int(msk.sum()),
                             P_fail252=np.nanmean(C["fail_252"][msk]), P_severe252=np.nanmean(C["severe_252"][msk]),
                             P_trend189=np.nanmean(C["trend_189"][msk])))
    print("\nEmerging stocks: crowding (cohesion with peers) under low and high market-wide correlation")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))


def classify_full(R, q_tr=TREND_Q):
    out = {}
    for h in (63, 189, 252):
        ok = R[f"complete_{h}"].to_numpy(bool)
        v = (R[f"rel_{h}"] / (R["sig_t"] * np.sqrt(h))).where(ok)
        hi = v.groupby(R["t"]).transform(lambda x: x.quantile(q_tr))
        out[f"trend_{h}"] = np.where(ok, ((v >= hi) & (R[f"reldd_{h}"] <= TREND_DD * R[f"rel_{h}"].clip(lower=0))).to_numpy(), np.nan)
    return out


def t_sensitivity(R):
    banner("T9  SENSITIVITY OF THE DEFINITIONS (emerging and trend thresholds): base rates and the direction of the core "
           "differences (trend minus fail among emerging, demeaned within date, in standard deviations)")
    rows = []
    for q in SENS_Q:
        C = classify(R, q, q)
        em = C["emerging"].astype(bool)
        r = dict(threshold=q, emerging_rows=int(em.sum()), P_trend189=np.nanmean(C["trend_189"][em]),
                 P_fail189=np.nanmean(C["fail_189"][em]))
        for v in CORE:
            x = R[v].where(em)
            xd = x - x.groupby(R["t"]).transform("mean")
            sd = x.std()
            tr, fl = C["trend_189"] == 1, C["fail_189"] == 1
            r[v] = (np.nanmean(xd[em & tr]) - np.nanmean(xd[em & fl])) / sd if sd > 0 else np.nan
        rows.append(r)
    print(pd.DataFrame(rows).set_index("threshold").T.to_string(float_format=lambda x: f"{x:+.3f}"))


# %% [11] EPISODES AND EVENT TIME
def t_episodes(EPS, cal):
    banner("T2  RETROSPECTIVE TREND-EPISODE RECORD (swings of the relative path; descriptive, uses the future)")
    rows = []
    for th, E in EPS.items():
        if not len(E):
            continue
        st = cal[np.minimum(E["start"].to_numpy(), len(cal) - 1)]
        E = E.assign(year=st.year)
        tr = E[E["trend"]]
        rows.append(dict(theta=th, upswings=len(E), trend_episodes=len(tr), trend_share=len(tr) / len(E),
                         median_duration=tr["dur"].median(), median_rel_gain=tr["gain"].median(), median_raw_return=tr["raw"].median(),
                         acceleration=tr["acc"].mean(), consolidation=tr["cons"].mean(), pullback=tr["pullback"].mean(),
                         advance=tr["advance"].mean(), pullbacks_per_episode=tr["n_pullbacks"].mean(),
                         max_pullback_sigma=tr["max_pullback_sig"].median(), deterioration_sessions=tr["deterioration"].median()))
    print(pd.DataFrame(rows).set_index("theta").T.to_string(float_format=lambda x: f"{x:.3f}"))
    print("theta: reversal threshold in units of the stock's own 21-session residual sigma. Phase shares are shares of the "
          "episode's sessions. A good definition should give similar phase structure across theta; large changes mean the "
          "episode description depends on an arbitrary threshold.")


def t_event_time(EPS, S, A, EW, cal, theta=3.0, cap=3000):
    banner(f"T3  EVENT TIME: states around the start of trend episodes against failed starts (theta {theta}); which "
           "differences appear before the start, and which only once the trend is obvious")
    E = EPS.get(theta)
    if E is None or not len(E):
        return None
    lo, hi = pd.Timestamp(OBS_FROM), pd.Timestamp(OBS_TO)
    st = cal[np.minimum(E["start"].to_numpy(), len(cal) - 1)]
    E = E[(st >= lo) & (st <= hi)].copy()
    E = E[(E["start"] + min(EVENT_OFFSETS) >= 260) & (E["start"] + max(EVENT_OFFSETS) < len(cal))]
    rng = np.random.default_rng(SEED + 9)
    parts = []
    for flag in (True, False):
        sub = E[E["trend"] == flag]
        if len(sub) > cap:
            sub = sub.iloc[np.sort(rng.choice(len(sub), cap, replace=False))]
        parts.append(sub)
    E = pd.concat(parts)
    recs = []
    for off in EVENT_OFFSETS:
        tt = (E["start"] + off).to_numpy()
        for t in np.unique(tt):
            m = tt == t
            cols = E["col"].to_numpy()[m]
            f = obs_features(S, A, EW, int(t), cols)
            for k in range(len(cols)):
                recs.append(dict(off=off, trend=bool(E["trend"].to_numpy()[m][k]),
                                 month=str(cal[E["start"].to_numpy()[m][k]].to_period("M")),
                                 **{v: f[v][k] for v in ["E63"] + CORE}))
    D = pd.DataFrame(recs)
    rows = []
    for v in ["E63"] + CORE:
        sd = D.loc[D["off"] == min(EVENT_OFFSETS), v].std()
        r = dict(variable=v)
        first = None
        for off in EVENT_OFFSETS:
            sub = D[D["off"] == off]
            ug, m, n_, bm = boot_means(sub["month"], sub["trend"].astype(int), sub[v].to_numpy(), block=3)
            if 0 in ug and 1 in ug:
                d, l, h = diff_ci(ug, bm, m, 0, 1)
                r[f"{off:+d}"] = fmt_ci(d / sd, l / sd, h / sd)
                if first is None and (l > 0 or h < 0):
                    first = off
        r["first separation"] = "" if first is None else f"{first:+d}"
        rows.append(r)
    T = pd.DataFrame(rows).set_index("variable")
    print(f"{int(E['trend'].sum()):,} trend episodes and {int((~E['trend']).sum()):,} failed starts (each capped at {cap}). Cells: "
          "trend minus failed, in standard deviations of the variable at the earliest offset, 90% interval by start month.")
    print(T.to_string())
    print("Offsets in sessions from the retrospective start (the trough). The start is only known afterwards: a separation at "
          "-21 or earlier is information that existed before the trend began; one that appears only at +21 or later is the trend "
          "itself becoming visible.")
    try:
        import matplotlib.pyplot as plt
        show = ["E63", "newhigh_126", "conc5_63", "peer_breadth", "dcoh63", "abvol"]
        fig, axes = plt.subplots(2, 3, figsize=(15, 7))
        for ax, v in zip(axes.ravel(), show):
            for flag, lab in ((True, "trend episodes"), (False, "failed starts")):
                g = D[D["trend"] == flag].groupby("off")[v].mean()
                ax.plot(g.index, g.values, marker="o", label=lab)
            ax.axvline(0, color="grey", lw=0.8)
            ax.set_title(f"{v}  ({VARS[v][0]})")
            ax.legend(fontsize=8)
        plt.suptitle("M-001: states around trend starts (sessions from the retrospective trough)")
        plt.tight_layout()
        plt.show()
    except Exception as ex:
        print(f"(figure not drawn: {type(ex).__name__})")
    return T


# %% [12] INSPECTION: individual stocks and representative trajectories
def find_col(S, U, name, date=None):
    """a full security id, or a ticker: the id that carried the ticker at @@BT@@date@@BT@@ (else any time in the period; an
    ambiguous ticker is reported, never guessed)"""
    relc = S["relc"]
    for k, j in enumerate(relc):
        if U["sids"][j] == name:
            return k
    hits = [k for k, j in enumerate(relc) if any(t_ == name for _, t_ in U["TKH"].get(U["sids"][j], []))]
    if date is not None and hits:
        at = [k for k in hits if tk_at(U, relc[k], date) == name]
        if not at:
            print(f"(note: {name} was not the ticker of this id on {pd.Timestamp(date).date()}; it carried it at another time)")
        hits = at or hits
    if len(hits) > 1:
        print(f"{name}: carried by {len(hits)} ids in the period (" + ", ".join(U["sids"][relc[k]] for k in hits) +
              "); pass the full id")
        return None
    return hits[0] if hits else None


def show_stock(name, date, steps=21, span=252, B=None):
    """print a stock's states every @@BT@@steps@@BT@@ sessions from date - span to date + span, its realised path after the date,
    and its peers at the date. Usage after the run: show_stock("AAPL", "2003-06-30")."""
    B = B or B_CUR
    S, A, U, cal, EW = B["S"], B["A"], B["U"], B["cal"], B["EW"]
    c = find_col(S, U, name, date)
    if c is None:
        print(f"{name}: not in the record")
        return
    t0 = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(date)), side="right")) - 1
    j = S["relc"][c]
    rows = []
    for t in range(max(260, t0 - span), min(len(cal) - 1, t0 + span) + 1, steps):
        f = obs_features(S, A, EW, t, np.array([c]))
        r = dict(date=cal[t].date(), close=float(A["C"][t, j]), phase=PH_NAME.get(int(S["phase"][t, c]), "-"))
        r.update({v: float(f[v][0]) for v in ["E21", "E63", "E126", "EP63", "EU63", "conc5_63", "newhigh_126", "dd_126", "coh",
                                              "dcoh63", "peer_breadth", "abvol", "press"]})
        rows.append(r)
    print(f"{tk_label(U, j, cal[t0])} around {cal[t0].date()}, every {steps} sessions:")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:+.2f}"))
    k = int(np.searchsorted(S["PEER_T"], t0, side="right")) - 1
    if k >= 0:
        pe = [p for p in S["PEER_SETS"][k][c] if p >= 0]
        e63 = energy(S, "MS", 63, t0, np.array(pe)) if pe else []
        print("peers at the date (from co-movement up to it; ticker at the date): " +
              ", ".join(f"{tk_at(U, S['relc'][p], cal[t0])} ({e:+.2f})" for p, e in zip(pe, e63)))


def t_representative(R, C, n=3):
    banner("T10  REPRESENTATIVE TRAJECTORIES: emerging stocks that became 12-month trends and alike ones that failed")
    em = C["emerging"].astype(bool) & R["complete_252"].to_numpy(bool)
    D = R[em].assign(tr=C["trend_252"][em], fl=C["fail_252"][em])
    picks = []
    for flag, asc in (("tr", False), ("fl", True)):
        sub = D[D[flag] == 1].sort_values("rel_252", ascending=asc)
        used = set()
        for r in sub.itertuples():
            y = r.date.year
            if y in used:
                continue
            used.add(y)
            picks.append((flag, r))
            if len(used) >= n:
                break
    for flag, r in picks:
        j = B_CUR["S"]["relc"][r.col]
        print(f"\n{'TREND' if flag == 'tr' else 'FAILED'}: {tk_label(B_CUR['U'], j, r.date)}, observed {r.date.date()}, realised "
              f"relative return 63 / 189 / 252 sessions {r.rel_63:+.2f} / {r.rel_189:+.2f} / {r.rel_252:+.2f}, relative drawdown "
              f"{r.reldd_252:.2f}; raw return 252 {r.raw_252:+.2f}")
        show_stock(B_CUR["U"]["sids"][j], str(r.date.date()), steps=42, span=210, B=B_CUR)


def t_findings(T4s, T5, legend=True):
    banner("T11  RELATIONSHIPS THAT HELD, REVERSED OR WERE NOT FOUND (from T4 by period and T5 at 189 sessions)")
    rows = []
    for v in MECH:
        r = dict(variable=v, kind=VARS[v][0])
        if v in T4s.index:
            pr = [(T4s.at[v, p + "_d"], T4s.at[v, p + "_sig"]) for p in SUBP_LABELS
                  if p + "_d" in T4s.columns]
            pr = [(d, sg is True or sg == 1.0) for d, sg in pr if isinstance(d, (int, float)) and np.isfinite(d)]
            if pr:
                pos_, neg_ = sum(d > 0 for d, _ in pr), sum(d < 0 for d, _ in pr)
                sp, sn = sum(d > 0 and sg for d, sg in pr), sum(d < 0 and sg for d, sg in pr)
                r["periods_+/-"] = f"{pos_}/{neg_}"
                r["significant_periods"] = sp + sn
                r["status"] = ("reversed between periods" if sp and sn else
                               "consistent and significant" if (pos_ == len(pr) or neg_ == len(pr)) and sp + sn >= 2 else
                               "not found" if sp + sn == 0 else "weak or unstable")
        if 189 in T5 and v in T5[189].index:
            lo, hi = T5[189].at[v, "_lo"], T5[189].at[v, "_hi"]
            r["matched_189"] = "separates" if (lo > 0 or hi < 0) else "no separation"
        rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False))
    if legend:
        print("\nLEGEND (kind): O observed, D derived from observations, M model-dependent estimate, X proxy (never a verified flow)")
        for v, (k, d) in VARS.items():
            print(f"   {v:13s} {k}  {d}")
