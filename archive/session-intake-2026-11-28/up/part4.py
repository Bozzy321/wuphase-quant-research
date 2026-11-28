# %% [12b] DYNAMICS (v1.1): how relationships develop, what moves first, and whether it was visible before the outcome
# Two alignments, always labelled:
#   ACTIONABLE  an onset is a weekly date at which a stock enters the emerging fifth (trailing 63-session relative return)
#               after ONSET_GAP weekly dates outside it; everything at and before the onset was known at that date
#   RETRO       the start (trough) of a retrospective swing episode (theta 3); the alignment itself uses the future and
#               is descriptive only
# Stock variables in the profiles are within-date percentile ranks minus 0.5 (so a market-wide shift cannot create a
# difference); market variables are levels of the OBS-001 market state. Absolute and relative outcomes are separate.
FIND = {}                                   # per period: the key numbers the findings frame reads
PROF = ["E21", "E63", "peerE21", "peerE63", "lead_gap", "EU63", "EP63", "coh", "dcoh63", "peer_breadth", "abvol", "amihud",
        "press", "updvol_63", "on_63", "id_63", "earn_63", "jumps63", "newhigh_126"]
PROF_MKT = ["mkt_breadth", "mkt_corr", "mkt_vol"]
SHOW_OFF = (-26, -13, -4, -1, 0, 4, 13, 26, 52)


def chance(cells, level=0.10):
    """how many of a table's intervals exclude 0, against how many would by chance if nothing were there"""
    cells = [c for c in cells if isinstance(c, str) and "[" in c]
    k = sum(c.rstrip().endswith("*") for c in cells)
    CHANCE.append((_BAN[0], _BAN[1], k, len(cells)))
    if cells:
        print(f"[chance check: {k} of {len(cells)} intervals exclude 0; with no relationship at all about {level * len(cells):.0f} "
              f"would (90% intervals). Compare with the NULL MARKET run before reading any single one.]")
    return k, len(cells)


def lagjoin(R, cols, k):
    """values of @@BT@@cols@@BT@@ for the same stock k weekly dates later (k < 0: earlier); NaN when it was not observed then"""
    key = R["col"].to_numpy().astype(np.int64) * 100000 + R["w"].to_numpy().astype(np.int64)
    pos = pd.Index(key).get_indexer(key + k)
    out = {}
    for c in cols:
        v = R[c].to_numpy(float)
        out[c] = np.where(pos >= 0, v[np.maximum(pos, 0)], np.nan)
    return pd.DataFrame(out, index=R.index)


def xpct(R, cols):
    return pd.DataFrame({c: R.groupby("t")[c].rank(pct=True) - 0.5 for c in cols if c in R}, index=R.index)


def boot1(month, y, block):
    """mean of y and its 90% interval from blocks of consecutive months"""
    ug, m, n_, bm = boot_means(month, np.zeros(len(y)), np.asarray(y, float), block=block)
    if not len(m):
        return np.nan, np.nan, np.nan, 0
    return m[0], np.nanquantile(bm[:, 0], 0.05), np.nanquantile(bm[:, 0], 0.95), int(n_[0])


def ci_s(y, month, block, pct=False):
    m, lo, hi, n = boot1(month, y, block)
    return fmt_ci(m, lo, hi, pct=pct) if n >= 30 else ""


def fm(R, y, xs, demean_sector=True, min_n=40):
    """Fama-MacBeth: one cross-sectional regression per weekly date of y on the regressors standardised within the date
    (sector means removed first when demean_sector); returns the per-date coefficients (units of y per 1 SD of x)"""
    rows = []
    cols = [y] + xs
    for t, D in R.groupby("t"):
        M = D[cols + (["sector"] if demean_sector else [])].dropna()
        if len(M) < max(min_n, 4 * len(xs)):
            continue
        V = M[cols].astype(float)
        if demean_sector:
            V = V - V.groupby(M["sector"].to_numpy()).transform("mean")
        X = V[xs].to_numpy()
        sd = X.std(0)
        keep = sd > 1e-12                  # a regressor with no variation on this date gets no coefficient (the date stays)
        if not keep.any():
            continue
        Xd = np.column_stack([np.ones(len(V)), (X[:, keep] - X[:, keep].mean(0)) / sd[keep]])
        b = np.linalg.lstsq(Xd, V[y].to_numpy(), rcond=None)[0]
        coef = np.full(len(xs), np.nan)
        coef[keep] = b[1:]
        rows.append([t] + list(coef))
    return pd.DataFrame(rows, columns=["t"] + xs)


def fm_ci(Cf, cal, x, block):
    if Cf is None or not len(Cf) or x not in Cf:
        return np.nan, np.nan, np.nan, ""
    mo = cal[Cf["t"].to_numpy()].to_period("M").astype(str)
    m, lo, hi, n = boot1(mo, Cf[x].to_numpy(), block)
    return m, lo, hi, (fmt_ci(m, lo, hi) + f" ({n} dates)" if n else "")


def first_sep(cells):
    """first offset whose interval excludes 0 there and at the next offset, with the same sign"""
    offs = sorted(cells)
    for a, b in zip(offs, offs[1:]):
        (da, la, ha), (db, lb, hb) = cells[a], cells[b]
        if ((la > 0 and lb > 0) or (ha < 0 and hb < 0)):
            return a
    return None


def d_absrel(R, C, cal):
    banner("D1  ABSOLUTE AGAINST RELATIVE OUTCOMES of emerging stocks (relative = market and sector removed; absolute = the "
           "raw price path). A relative trend that lost money is a stock that only declined less than its market")
    em = C["emerging"].astype(bool)
    rows = []
    for h in (63, 189, 252):
        ok = em & R[f"complete_{h}"].to_numpy(bool)
        rt, at, up = C[f"trend_{h}"] == 1, C[f"abs_trend_{h}"] == 1, C[f"abs_up_{h}"] == 1
        for lab in ["all"] + SUBP_LABELS:
            m = ok & ((R["period"] == lab).to_numpy() if lab != "all" else True)
            if m.sum() < 50:
                continue
            mo = R["month"].to_numpy()[m]
            r = dict(horizon=h, period=lab, rows=int(m.sum()), P_rel_trend=rt[m].mean(), P_abs_trend=at[m].mean(),
                     P_both=(rt & at)[m].mean(), P_price_up=up[m].mean())
            sub = m & rt
            r["P(price fell | rel trend)"] = ci_s((~up[sub]).astype(float), R["month"].to_numpy()[sub], max(1, h // 21), pct=True)
            sub2 = m & at
            r["P(rel trend | abs trend)"] = rt[sub2].mean() if sub2.sum() else np.nan
            rows.append(r)
    T = pd.DataFrame(rows)
    print(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    FIND["absrel"] = T
    return T


def onset_table(R, C):
    """ACTIONABLE onsets: emerging at w, not emerging at any of the previous ONSET_GAP weekly dates (observed at 9 of them)"""
    em = pd.Series(C["emerging"].astype(float), index=R.index)
    R2 = R[["col", "w"]].assign(em=em)
    any_em, n_obs = np.zeros(len(R)), np.zeros(len(R))
    for k in range(1, ONSET_GAP + 1):
        v = lagjoin(R2, ["em"], -k)["em"].to_numpy()
        any_em += np.nan_to_num(v)
        n_obs += np.isfinite(v)
    return C["emerging"].astype(bool) & (any_em == 0) & (n_obs >= 9)


def profiles(R, rows_idx, groups, offs=W_OFF, block=6):
    """event-time profiles of PROF (percentile) and PROF_MKT (level) for the rows in rows_idx (anchor rows), grouped by
    @@BT@@groups@@BT@@ (1 continuation, 0 failure); returns per variable and offset: group means, difference with interval, and the
    paired change from the earliest offset for all anchors"""
    Xp = xpct(R, PROF)
    for c in PROF_MKT:
        Xp[c] = R[c].astype(float)
    Xp["col"], Xp["w"] = R["col"], R["w"]
    VAR = PROF + PROF_MKT
    sub_mo = R["month"].to_numpy()[rows_idx]
    g = np.asarray(groups)
    vals = {}
    for k in offs:
        L = lagjoin(Xp, VAR, k).to_numpy()[rows_idx]
        vals[k] = L
    out = {}
    for iv, v in enumerate(VAR):
        cells, dep, means = {}, {}, {}
        base = vals[min(offs)][:, iv]
        for k in offs:
            y = vals[k][:, iv]
            ok = np.isfinite(y) & np.isfinite(g)
            ug, m, n_, bm = boot_means(sub_mo[ok], g[ok].astype(int), y[ok], block=block)
            if 0 in ug and 1 in ug:
                d, lo, hi = diff_ci(ug, bm, m, 0, 1)
                cells[k] = (d, lo, hi)
                means[k] = (m[list(ug).index(1)], m[list(ug).index(0)])
            dd = y - base
            okd = np.isfinite(dd)
            if okd.sum() >= 30:
                mm, lo, hi, n = boot1(sub_mo[okd], dd[okd], block)
                dep[k] = (mm, lo, hi)
        out[v] = dict(cells=cells, dep=dep, means=means, first_sep=first_sep(cells), first_dep=first_sep({k: x for k, x in dep.items() if k > min(offs)}))
    return out


def print_profiles(P, title, unit):
    rows = []
    for v, d in P.items():
        r = dict(variable=v)
        for k in SHOW_OFF:
            if k in d["cells"]:
                r[f"{k:+d}"] = fmt_ci(*d["cells"][k])
        r["first separation"] = "" if d["first_sep"] is None else f"{d['first_sep']:+d}w"
        r["first departure (all)"] = "" if d["first_dep"] is None else f"{d['first_dep']:+d}w"
        rows.append(r)
    print(title)
    Tp = pd.DataFrame(rows).set_index("variable")
    print(Tp.to_string())
    pre = [x for x in Tp.columns if x.startswith("-") or x == "+0"]
    chance([c for c in Tp[pre].to_numpy().ravel()])     # only offsets at or before the anchor: later ones separate by construction
    print("Cells after the anchor (+1w and later) differ by construction (continuation is defined by those later returns); "
          "they show how the paths unfold, not evidence. Evidence is at -1w and earlier, and at +0w for ACTIONABLE anchors.")
    print(f"Cells: continuation minus failure, {unit}, 90% interval by blocks of consecutive months as long as the outcome horizon; * excludes 0. "
          "first separation: first weekly offset where continuation and failure differ there and at the next offset. "
          f"first departure: first offset after {min(W_OFF)}w where the mean of all anchors has moved from its {min(W_OFF)}w value.")


def d_onsets(R, C, EPS, cal):
    banner("D2  WHAT CHANGES FIRST: event-time profiles around ACTIONABLE onsets (known at the date) and RETRO episode starts "
           "(known only afterwards)")
    on = onset_table(R, C)
    idx = np.nonzero(on.to_numpy() if hasattr(on, "to_numpy") else on)[0]
    print(f"ACTIONABLE onsets: {len(idx):,} (stock entered the emerging fifth after {ONSET_GAP} weekly dates outside it)")
    res = {}
    for h, lab in ((189, "9-month relative trend vs failure"), (252, "12-month relative trend vs failure")):
        g = np.where(C[f"trend_{h}"][idx] == 1, 1.0, np.where(C[f"fail_{h}"][idx] == 1, 0.0, np.nan))
        if np.isfinite(g).sum() < 100:
            continue
        print(f"\n[{lab}] continuation {int((g == 1).sum()):,}, failure {int((g == 0).sum()):,}")
        P = profiles(R, idx, g, block=h // 21)
        print_profiles(P, f"ACTIONABLE onset profiles ({lab}); offsets in weeks from the onset", "percentile points (market: level)")
        res[f"act_{h}"] = P
    g = np.where(C["abs_trend_189"][idx] == 1, 1.0, np.where(C["abs_up_189"][idx] == 0, 0.0, np.nan))
    if np.isfinite(g).sum() >= 100:
        print(f"\n[absolute: 9-month price trend vs price fell] continuation {int((g == 1).sum()):,}, failure {int((g == 0).sum()):,}")
        P = profiles(R, idx, g, block=9)
        print_profiles(P, "ACTIONABLE onset profiles (absolute outcomes)", "percentile points (market: level)")
        res["act_abs_189"] = P
    # three-month-only continuation against nine-month continuation (does early strength decay?)
    g = np.where(C["trend_189"][idx] == 1, 1.0, np.where((C["trend_63"][idx] == 1) & (C["trend_189"][idx] == 0), 0.0, np.nan))
    if np.isfinite(g).sum() >= 100:
        print(f"\n[9-month trend vs a 3-month trend that did not last to 9 months] {int((g == 1).sum()):,} vs {int((g == 0).sum()):,}")
        P = profiles(R, idx, g, block=9)
        print_profiles(P, "ACTIONABLE onset profiles (lasting vs decaying)", "percentile points (market: level)")
        res["act_decay"] = P
    # RETRO alignment
    E = EPS.get(3.0)
    if E is not None and len(E):
        wk_t = np.sort(R["t"].unique())
        tw = dict(zip(R["t"].to_numpy(), R["w"].to_numpy()))     # session -> weekly index w (w also counts skipped dates)
        Rk = R.set_index(["col", "w"]).index
        st = E["start"].to_numpy()
        w0 = np.searchsorted(wk_t, st, side="right") - 1
        okw = (w0 >= 0) & (st >= wk_t[0]) & (st <= wk_t[-1])
        E2 = E[okw].assign(w=[tw[wk_t[i]] for i in w0[okw]])
        key = pd.MultiIndex.from_arrays([E2["col"].to_numpy(), E2["w"].to_numpy()])
        pos = Rk.get_indexer(key)
        E2 = E2[pos >= 0]
        idx_r = pos[pos >= 0]
        g = np.where(E2["trend"].to_numpy(), 1.0, 0.0)
        print(f"\nRETRO episode starts (theta 3) matched to an observed weekly row: {len(idx_r):,} ({int(g.sum()):,} trend episodes, "
              f"{int((g == 0).sum()):,} failed starts)")
        if len(idx_r) >= 100:
            P = profiles(R, idx_r, g, block=9)
            print_profiles(P, "RETRO start profiles (descriptive; the start is known only afterwards)", "percentile points (market: level)")
            res["retro"] = P
    # ordering: what departs first among continuing onsets
    if "act_189" in res:
        P = res["act_189"]
        order = sorted([(d["first_dep"] if d["first_dep"] is not None else 999, v) for v, d in P.items()])
        print("\nOrder of first departure from the -26 week value (all actionable onsets; '-' never departs):")
        print("   " + ";  ".join(f"{v} {('%+dw' % k) if k != 999 else '-'}" for k, v in order))
        sep = sorted([(d["first_sep"] if d["first_sep"] is not None else 999, v) for v, d in P.items()])
        print("Order of first separation of 9-month continuation from failure:")
        print("   " + ";  ".join(f"{v} {('%+dw' % k) if k != 999 else '-'}" for k, v in sep))
    try:
        import matplotlib.pyplot as plt
        show = ["E63", "peerE63", "lead_gap", "coh", "abvol", "press"]
        fig, axes = plt.subplots(2, 3, figsize=(15, 7))
        for ax, v in zip(axes.ravel(), show):
            for key_, ls in (("act_189", "-"), ("retro", ":")):
                if key_ not in res:
                    continue
                mm = res[key_][v]["means"]
                ks = sorted(mm)
                ax.plot(ks, [mm[k][0] for k in ks], ls, marker="o", ms=3, label=f"{'actionable' if key_ != 'retro' else 'retro'} continued")
                ax.plot(ks, [mm[k][1] for k in ks], ls, marker="x", ms=3, label=f"{'actionable' if key_ != 'retro' else 'retro'} failed")
            ax.axvline(0, color="grey", lw=0.8)
            ax.set_title(v)
            ax.legend(fontsize=7)
        plt.suptitle("M-001 v1.1: within-date percentile around onsets (weeks); solid actionable, dotted retrospective")
        plt.tight_layout()
        plt.show()
    except Exception as ex:
        print(f"(figure not drawn: {type(ex).__name__})")
    FIND["onsets"] = res
    return res, on


def d_leaders(R, C, on, cal):
    banner("D3  LEADERS, FOLLOWERS AND INDEPENDENT MOVERS at ACTIONABLE onsets (classified with information at the onset)")
    idx = np.nonzero(np.asarray(on))[0]
    D = R.iloc[idx]
    pe, pl, ol = D["peerE63"].to_numpy(float), D["peerE63_lag21"].to_numpy(float), D["E63_lag21"].to_numpy(float)
    cls = np.where(~np.isfinite(pe), None, np.where(pe <= 0, "independent (peers flat or falling)",
                   np.where(~(np.isfinite(pl) & np.isfinite(ol)), None, np.where(pl > ol, "follower (peers moved first)",
                                                                               "leader (moved before its peers)")))).astype(object)
    mo = D["month"].to_numpy()
    rows = []
    for c in ["leader (moved before its peers)", "follower (peers moved first)", "independent (peers flat or falling)"]:
        m = cls == c
        if m.sum() < 30:
            continue
        r = dict(cls=c, onsets=int(m.sum()), share=m.mean())
        for h in (63, 189, 252):
            r[f"P_trend{h}"] = np.nanmean(C[f"trend_{h}"][idx][m])
        r["P_abs_trend189"] = np.nanmean(C["abs_trend_189"][idx][m])
        r["P_fail189"] = np.nanmean(C["fail_189"][idx][m])
        r["P_severe252"] = np.nanmean(C["severe_252"][idx][m])
        r["own fwdE63"] = np.nanmean(D["fwdE_63"].to_numpy(float)[m])
        r["peers fwdE63"] = ci_s(D["peer_fwdE_63"].to_numpy(float)[m], mo[m], 3)
        r["peers fwdE189"] = np.nanmean(D["peer_fwdE_189"].to_numpy(float)[m])
        o, p = D["fwdE_63"].to_numpy(float)[m], D["peer_fwdE_63"].to_numpy(float)[m]
        ok = np.isfinite(o) & np.isfinite(p)
        if ok.sum():
            r["both continue 63"] = np.mean((o[ok] > 0) & (p[ok] > 0))
            r["own only"] = np.mean((o[ok] > 0) & (p[ok] <= 0))
            r["peers only"] = np.mean((o[ok] <= 0) & (p[ok] > 0))
            r["neither"] = np.mean((o[ok] <= 0) & (p[ok] <= 0))
        rows.append(r)
    T = pd.DataFrame(rows).set_index("cls")
    print(T.T.to_string(float_format=lambda x: f"{x:.3f}"))
    # differences against independent movers, with intervals, overall and by sub-period
    out = []
    for c in ["leader (moved before its peers)", "follower (peers moved first)"]:
        for lab in ["all"] + SUBP_LABELS:
            pm = (D["period"].to_numpy() == lab) if lab != "all" else np.ones(len(D), bool)
            gg = np.where(cls == c, 1, np.where(cls == "independent (peers flat or falling)", 0, -1))
            ok = pm & (gg >= 0)
            for key, yv, blk in (("P_trend189", C["trend_189"][idx], 9), ("P_abs_trend189", C["abs_trend_189"][idx], 9),
                                 ("peers fwdE63", D["peer_fwdE_63"].to_numpy(float), 3)):
                ug, m, n_, bm = boot_means(mo[ok], gg[ok], np.asarray(yv, float)[ok], block=blk)
                if 0 in ug and 1 in ug and n_.min() >= 20:
                    out.append(dict(comparison=c.split(" (")[0] + " - independent", period=lab, measure=key,
                                    diff=fmt_ci(*diff_ci(ug, bm, m, 0, 1), pct=key.startswith("P_"))))
    if out:
        print("\nDifferences against independent movers (P_ in percentage points):")
        print(pd.DataFrame(out).pivot_table(index=["comparison", "measure"], columns="period", values="diff", aggfunc="first").to_string())
    print("Definitions (fixed, sign-based, no fitted threshold): independent = the peers' mean 63-session energy at the onset is "
          "<= 0; otherwise follower = the peers' mean 63-session energy 21 sessions earlier exceeded the stock's own, leader = it "
          "did not. Peers are the 10 highest shrunk-correlation names from U_rel in force at the onset. fwdE: realised energy "
          "over the next 63 or 189 sessions (outcome). Classification is point in time; the outcomes are not.")
    FIND["leaders"] = dict(table=T, diffs=pd.DataFrame(out))
    return T


def pseudo_peers(R, S, seed=SEED + 21):
    """placebo peers for every row: 10 random names of the same sector observed on the same date, never one of the stock's
    real peers or the stock itself. Returns their mean past E63 / E21 and forward E63 / E189."""
    rng = np.random.default_rng(seed)
    relc = S["relc"]
    out = np.full((len(R), 4), np.nan)
    for t, D in R.groupby("t"):
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        if k < 0:
            continue
        cols = D["col"].to_numpy()
        e63, e21 = D["E63"].to_numpy(float), D["E21"].to_numpy(float)
        f63, f189 = D["fwdE_63"].to_numpy(float), D["fwdE_189"].to_numpy(float)
        sec = D["sector"].to_numpy()
        peers = S["PEER_SETS"][k][cols]
        posd = {c: i for i, c in enumerate(cols)}
        by_sec = defaultdict(list)
        for i, s_ in enumerate(sec):
            by_sec[s_].append(i)
        by_sec = {s_: np.array(v) for s_, v in by_sec.items()}
        ridx = D.index.to_numpy()
        for i in range(len(cols)):
            pool = by_sec[sec[i]]
            if len(pool) < 15:
                continue
            excl = {i} | {posd[p] for p in peers[i] if p >= 0 and p in posd}
            cand = rng.choice(pool, size=min(len(pool), 20), replace=False)
            cand = [c for c in cand if c not in excl][:PEER_N]
            if len(cand) < 5:
                continue
            cand = np.array(cand)
            out[ridx[i]] = (np.nanmean(e63[cand]), np.nanmean(e21[cand]), np.nanmean(f63[cand]), np.nanmean(f189[cand]))
    return pd.DataFrame(out, index=R.index, columns=["psE63", "psE21", "ps_fwdE_63", "ps_fwdE_189"])


def d_transmission(R, C, S, cal):
    banner("D4  RELATIVE-ENERGY TRANSMISSION (hypothesis A): does a stock's strength later appear in its peer group, beyond "
           "the group's own momentum, size, volatility, liquidity and sector, and beyond random same-sector names?")
    PS = pseudo_peers(R, S)
    D = pd.concat([R, PS], axis=1)
    # peers' mean size / vol / amihud on the same date (observed peers only)
    extra = np.full((len(D), 3), np.nan)
    for t, G in D.groupby("t"):
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        if k < 0:
            continue
        cols = G["col"].to_numpy()
        posd = {c: i for i, c in enumerate(cols)}
        F = G[["size", "vol", "amihud"]].to_numpy(float)
        pe = S["PEER_SETS"][k][cols]
        ridx = G.index.to_numpy()
        for i in range(len(cols)):
            ii = [posd[p] for p in pe[i] if p >= 0 and p in posd]
            if len(ii) >= 3:
                extra[ridx[i]] = np.nanmean(F[ii], axis=0)
    D["p_size"], D["p_vol"], D["p_amihud"] = extra[:, 0], extra[:, 1], extra[:, 2]
    D["rel_size"] = D["size"] - D["p_size"]
    out = {}
    specs = []
    for h, blk in ((63, 3), (189, 9)):
        y, yp = f"peer_fwdE_{h}", f"ps_fwdE_{h}"
        base_c = ["E21", "size", "vol"]
        Cr = fm(D, y, ["E63", "peerE63", "peerE21"] + base_c + ["p_size", "p_vol", "p_amihud"])
        Cp = fm(D, yp, ["E63", "psE63", "psE21"] + base_c)
        Cr2 = fm(D, y, ["E63", "peerE63", "peerE21"] + base_c)
        both = Cr2[["t", "E63"]].merge(Cp[["t", "E63"]], on="t", suffixes=("_r", "_p"))
        both["d"] = both["E63_r"] - both["E63_p"]
        mo = cal[both["t"].to_numpy()].to_period("M").astype(str)
        dm, dl, dh, dn = boot1(mo, both["d"].to_numpy(), blk)
        rows = [("own strength E63 -> peers' later energy (real peers, full controls)", fm_ci(Cr, cal, "E63", blk)[3]),
                ("   same, without the peer liquidity controls", fm_ci(Cr2, cal, "E63", blk)[3]),
                ("   placebo: own E63 -> random same-sector names' later energy", fm_ci(Cp, cal, "E63", blk)[3]),
                ("   real minus placebo (relationship-specific part)", fmt_ci(dm, dl, dh)),
                ("   peers' own past E63 -> their later energy (group momentum, control)", fm_ci(Cr, cal, "peerE63", blk)[3])]
        Cb = fm(D, f"fwdE_{h}", ["peerE63", "E63", "E21", "size", "vol"])
        Cbp = fm(D, f"fwdE_{h}", ["psE63", "E63", "E21", "size", "vol"])
        rows += [("peers' past E63 -> the stock's later energy (follower direction)", fm_ci(Cb, cal, "peerE63", blk)[3]),
                 ("   placebo: random same-sector names' past E63 -> the stock's later energy", fm_ci(Cbp, cal, "psE63", blk)[3]),
                 ("   the stock's own past E63 -> its later energy (own momentum, control)", fm_ci(Cb, cal, "E63", blk)[3])]
        print(f"\nHorizon {h} sessions (Fama-MacBeth over weekly dates, sector means removed; coefficient = later energy per "
              "1 SD of the regressor; 90% interval by month blocks):")
        for lab, v in rows:
            print(f"   {lab:92s} {v}")
        out[h] = dict(real=fm_ci(Cr, cal, "E63", blk)[:3], placebo=fm_ci(Cp, cal, "E63", blk)[:3], diff=(dm, dl, dh),
                      reverse=fm_ci(Cb, cal, "peerE63", blk)[:3], reverse_placebo=fm_ci(Cbp, cal, "psE63", blk)[:3])
        specs.append((h, Cr))
    # when does it persist or fail: the 63-session coefficient on subsets
    print("\nWhen does it hold? Coefficient of own E63 on peers' later 63-session energy (same controls), by condition:")
    cond = []
    gco = within_date_tercile(D, "coh", np.ones(len(D), bool), by_vol=False)
    gli = within_date_tercile(D, "p_amihud", np.ones(len(D), bool), by_vol=False)
    subsets = [("peer cohesion low", gco == 0), ("peer cohesion high", gco == 2),
               ("stock larger than its peers", (D["rel_size"] > 0).to_numpy()), ("stock smaller than its peers", (D["rel_size"] <= 0).to_numpy()),
               ("peers liquid (low price impact)", gli == 0), ("peers illiquid (high price impact)", gli == 2)]
    for reg in ("m_breadth", "m_corr", "m_vol"):
        for lv in ("low", "high"):
            subsets.append((f"market {reg[2:]} {lv}", (D[reg] == lv).to_numpy()))
    for p in SUBP_LABELS:
        subsets.append((f"sub-period {p}", (D["period"] == p).to_numpy()))
    for lab, msk in subsets:
        Cs = fm(D[np.asarray(msk, bool)], "peer_fwdE_63", ["E63", "peerE63", "peerE21", "E21", "size", "vol"], min_n=30)
        m_, lo, hi, s_ = fm_ci(Cs, cal, "E63", 3)
        cond.append(dict(condition=lab, coefficient=s_, _d=m_, _lo=lo, _hi=hi))
    Tc = pd.DataFrame(cond)
    print(Tc[["condition", "coefficient"]].to_string(index=False))
    chance(Tc["coefficient"].tolist())
    # joint development of strong stocks and their groups
    em = C["emerging"].astype(bool)
    rows = []
    for lab, own, grp in (("emerging stock, real peers", D["fwdE_63"], D["peer_fwdE_63"]),
                          ("emerging stock, placebo peers", D["fwdE_63"], D["ps_fwdE_63"])):
        o, p = own.to_numpy(float)[em], grp.to_numpy(float)[em]
        ok = np.isfinite(o) & np.isfinite(p)
        rows.append(dict(sample=lab, rows=int(ok.sum()), both_continue=np.mean((o[ok] > 0) & (p[ok] > 0)),
                         own_only=np.mean((o[ok] > 0) & (p[ok] <= 0)), group_only=np.mean((o[ok] <= 0) & (p[ok] > 0)),
                         neither=np.mean((o[ok] <= 0) & (p[ok] <= 0))))
    print("\nJoint development over the next 63 sessions (sign of the realised energy):")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print("Read: the relationship-specific part is real minus placebo. A positive real coefficient with an equal placebo "
          "coefficient is sector or style momentum, not transmission between related stocks. Lead-lag in residual returns is "
          "not causation: a common unobserved driver reaching the leader first gives the same pattern.")
    FIND["transmission"] = dict(main=out, conditions=Tc)
    return out


def coh_types(R):
    dt = within_date_tercile(R, "dcoh63", np.ones(len(R), bool), by_vol=False)
    lg, eu, pb = R["lead_gap"].to_numpy(float), R["EU63"].to_numpy(float), R["peer_breadth"].to_numpy(float)
    ty = np.full(len(R), None, object)
    ty[(dt == 0) & (lg > 0) & (eu > 0)] = "decoupling: independent leader"
    ty[(dt == 0) & (lg <= 0)] = "decoupling: behind its group"
    ty[(dt == 0) & pd.isna(ty)] = "decoupling: other"
    ty[dt == 1] = "stable cohesion"
    ty[(dt == 2) & (pb >= 0.5)] = "converging: strong group (broad participation or crowding)"
    ty[(dt == 2) & (pb < 0.5)] = "converging: weak group (common risk)"
    return ty


def d_cohesion(R, C, cal):
    banner("D5  CHANGING RELATIONSHIPS (hypothesis B): cohesion change types and later persistence, by market environment")
    ty = coh_types(R)
    em = C["emerging"].astype(bool)
    TYPES = ["decoupling: independent leader", "decoupling: behind its group", "decoupling: other", "stable cohesion",
             "converging: strong group (broad participation or crowding)", "converging: weak group (common risk)"]
    rows = []
    for t_ in TYPES:
        m = em & (ty == t_)
        if m.sum() < 30:
            continue
        rows.append(dict(type=t_, emerging_rows=int(m.sum()), P_trend189=np.nanmean(C["trend_189"][m]),
                         P_abs_trend189=np.nanmean(C["abs_trend_189"][m]), P_fail189=np.nanmean(C["fail_189"][m]),
                         P_severe252=np.nanmean(C["severe_252"][m]), own_fwdE63=np.nanmean(R["fwdE_63"].to_numpy(float)[m]),
                         peers_fwdE63=np.nanmean(R["peer_fwdE_63"].to_numpy(float)[m]), EU63=np.nanmean(R["EU63"].to_numpy(float)[m]),
                         peerE63=np.nanmean(R["peerE63"].to_numpy(float)[m]), coh=np.nanmean(R["coh"].to_numpy(float)[m])))
    print("Emerging stocks by cohesion-change type (dcoh63 terciles within date; EU63 idiosyncratic energy; peerE63 the group's):")
    print(pd.DataFrame(rows).set_index("type").T.to_string(float_format=lambda x: f"{x:+.3f}"))
    # difference against stable cohesion, by environment
    out = []
    envs = [("all", np.ones(len(R), bool))] + [(f"sub-period {p}", (R["period"] == p).to_numpy()) for p in SUBP_LABELS]
    for reg in ("m_corr", "m_breadth", "m_vol"):
        for lv in ("low", "mid", "high"):
            envs.append((f"{reg[2:]} {lv}", (R[reg] == lv).to_numpy()))
    for t_ in ("decoupling: independent leader", "converging: strong group (broad participation or crowding)",
               "converging: weak group (common risk)", "decoupling: behind its group"):
        gg = np.where(ty == t_, 1, np.where(ty == "stable cohesion", 0, -1))
        r = dict(type=t_)
        for lab, msk in envs:
            ok = em & msk & (gg >= 0)
            ug, m, n_, bm = boot_means(R["month"].to_numpy()[ok], gg[ok], C["trend_189"][ok], block=9)
            if 0 in ug and 1 in ug and n_.min() >= 20:
                d, lo, hi = diff_ci(ug, bm, m, 0, 1)
                r[lab] = fmt_ci(d, lo, hi, pct=True)
                r["_" + lab] = (d, lo, hi)
        out.append(r)
    T = pd.DataFrame(out).set_index("type")
    vis = [c for c in T.columns if not c.startswith("_")]
    print("\nP(9-month relative trend): type minus stable cohesion, percentage points, by environment (90% month-block interval):")
    print(T[vis].T.to_string())
    chance(list(T[vis].to_numpy().ravel()))
    # regime-level: market-wide cohesion and later persistence of emerging stocks
    G = pd.DataFrame(dict(t=R["t"], coh=R["coh"].astype(float), em=em, tr=C["trend_189"]))
    dd = G.groupby("t").agg(coh=("coh", "mean"))
    dd["p_tr"] = G[G["em"]].groupby("t")["tr"].mean()
    dd = dd.dropna()
    if len(dd) > 30:
        mo = cal[dd.index.to_numpy()].to_period("M").astype(str)
        rng = np.random.default_rng(SEED + 31)
        um = np.unique(mo)
        cors = []
        for b in range(BOOT):
            pick = set(um[(rng.integers(0, len(um), len(um) // 9 + 1)[:, None] + np.arange(9)[None, :]).ravel() % len(um)])
            s_ = dd[np.isin(mo, list(pick))]
            if len(s_) > 10:
                cors.append(np.corrcoef(s_["coh"], s_["p_tr"])[0, 1])
        c0 = np.corrcoef(dd["coh"], dd["p_tr"])[0, 1]
        print(f"\nAcross dates: correlation of the market-wide mean peer cohesion with the later 9-month trend rate of that date's "
              f"emerging stocks {c0:+.2f} (90% interval {np.nanquantile(cors, 0.05):+.2f} to {np.nanquantile(cors, 0.95):+.2f}; "
              f"{len(dd)} dates with overlapping outcomes, so few independent observations: descriptive)")
    print("Read: a type whose sign differs between environments is reported as environment-dependent, not as a rule. The types "
          "describe what changed (own idiosyncratic move, the group's move); why participants behaved that way is not observed.")
    FIND["cohesion"] = T
    return T


def d_composition(R, C, cal):
    banner("D6  COMPOSITION OF THE RECENT GAIN (hypothesis C): earnings windows, 4-sigma jumps, overnight and intraday "
           "relative returns (corrected attribution), and what followed")
    cov = R["earn_status"].to_numpy(float) > 0
    tot = np.nansum(R[["c_jump", "c_on", "c_id", "c_miss"]].to_numpy(float), axis=1) + np.nan_to_num(R["c_earn"].to_numpy(float))
    err = np.abs(tot - R["c_total"].to_numpy(float))[cov]
    print(f"Exactness: max |sum of the five buckets - total 63-session relative return| over covered rows = "
          f"{np.nanmax(err) if len(err) else float('nan'):.2e} (sigma sqrt 63 units). Rows with earnings coverage: {cov.mean():.3f}.")
    em = C["emerging"].astype(bool) & cov
    D = R[em].copy()
    Ce = {k: v[em] for k, v in C.items()}
    D.loc[~D["complete_189"].to_numpy(bool), ["rel_189", "raw_189"]] = np.nan     # stopped or cut off: no 189-session outcome
    print(f"Emerging rows with earnings coverage: {len(D):,}. Mean composition of their 63-session relative gain (sigma sqrt 63): " +
          ", ".join(f"{c} {D[c].astype(float).mean():+.3f}" for c in ("c_earn", "c_jump", "c_on", "c_id", "c_miss", "c_total")))
    tt = D["c_total"].astype(float).where(D["c_total"] > 0)
    for c in ("c_earn", "c_jump", "c_on", "c_id"):
        D["sh_" + c[2:]] = D[c].astype(float) / tt
    rows = []
    for c in ("sh_earn", "sh_jump", "sh_on", "sh_id"):
        g = within_date_tercile(D, c, np.ones(len(D), bool))
        r = dict(share=c[3:])
        for key, yv, blk, pct in (("trend189", Ce["trend_189"], 9, True), ("abs_trend189", Ce["abs_trend_189"], 9, True),
                                  ("fail189", Ce["fail_189"], 9, True), ("severe252", Ce["severe_252"], 12, True),
                                  ("fwdE189", D["fwdE_189"].to_numpy(float), 9, False)):
            ug, m, n_, bm = boot_means(D["month"].to_numpy(), g, np.asarray(yv, float), block=blk)
            if 0 in ug and 2 in ug:
                r[f"H-L {key}"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=pct)
        rows.append(r)
    print("\nEmerging stocks by the share of their gain from each source (terciles within date and volatility tercile), H minus L:")
    print(pd.DataFrame(rows).set_index("share").to_string())
    out = {}
    for y, lab, blk in (("fwdE_189", "realised own energy over the next 189 sessions", 9),
                        ("rel_189", "realised relative log return over 189 sessions", 9)):
        Cf = fm(D, y, ["c_earn", "c_jump", "c_on", "c_id", "c_miss", "vol", "size"])
        print(f"\nPersistence per 1 SD of each component (Fama-MacBeth, emerging covered rows; y = {lab}):")
        for x in ("c_earn", "c_jump", "c_on", "c_id", "c_miss"):
            m_, lo, hi, s_ = fm_ci(Cf, cal, x, blk)
            print(f"   {x:8s} {s_}")
            out[(y, x)] = (m_, lo, hi)
    D["raw_sc_189"] = D["raw_189"].astype(float) / (D["vol63_raw"].astype(float) * np.sqrt(189 / 252))
    Cf = fm(D, "raw_sc_189", ["c_earn", "c_jump", "c_on", "c_id", "c_miss", "vol", "size"])
    print("\nSame, absolute outcome (raw 189-session return in units of total volatility):")
    for x in ("c_earn", "c_jump", "c_on", "c_id", "c_miss"):
        m_, lo, hi, s_ = fm_ci(Cf, cal, x, 9)
        print(f"   {x:8s} {s_}")
        out[("abs", x)] = (m_, lo, hi)
    by = []
    for p in SUBP_LABELS:
        Dp = D[(D["period"] == p).to_numpy()]
        Cf = fm(Dp, "fwdE_189", ["c_earn", "c_jump", "c_on", "c_id", "c_miss", "vol", "size"], min_n=30)
        by.append(dict(period=p, **{x: fm_ci(Cf, cal, x, 9)[3].split(" (")[0] for x in ("c_earn", "c_jump", "c_on", "c_id")}))
    print("\nBy sub-period (y = own energy over the next 189 sessions):")
    print(pd.DataFrame(by).to_string(index=False))
    print("MEASURED: the bucket amounts (daily bars; overnight = previous close to open, intraday = open to close, each net of "
          "the market and sector with the same loadings). INFERRED, not measured: earnings windows as information events, "
          "overnight moves as news repriced before the open, intraday moves as trading-hours price discovery, jumps as discrete "
          "shocks. No intraday or order data are used, so none of these is attributed to a type of participant.")
    FIND["composition"] = out
    return out


LL_PAIRS = [("abvol", "E21"), ("amihud", "E21"), ("press", "E21"), ("updvol_63", "E21"), ("coh", "E21"), ("peerE21", "E21")]


def d_leadlag(R, C, cal):
    banner("D7  LIQUIDITY, PARTICIPATION AND PEERS: what moves first (hypothesis D). Panel lead-lag over 5 weekly dates "
           "(about 25 sessions, non-overlapping windows), Fama-MacBeth, sector means removed")
    vars_ = sorted({a for a, b in LL_PAIRS} | {b for a, b in LL_PAIRS})
    # 5 weekly dates (about 25 sessions): the 21-session windows at w and w + 5 share no session, so the date-t value
    # cannot sit inside the later change (a 4-date step shares the date's last session and builds in a mechanical link)
    past = lagjoin(R, vars_, -5)
    fut = lagjoin(R, vars_, 5)
    rows = []
    em = C["emerging"].astype(bool)
    samples = [("all", np.ones(len(R), bool)), ("emerging", em)] + [(p, (R["period"] == p).to_numpy()) for p in SUBP_LABELS]
    for x, y in LL_PAIRS:
        D = R[["t", "sector", "size", "vol"]].copy()
        D["X"], D["Y"] = R[x].astype(float), R[y].astype(float)
        D["dX_p"], D["dY_p"] = D["X"] - past[x], D["Y"] - past[y]
        D["dX_f"], D["dY_f"] = fut[x] - D["X"], fut[y] - D["Y"]
        for lab, msk in samples:
            Dm = D[msk]
            Cf = fm(Dm, "dY_f", ["dX_p", "dY_p", "X", "Y", "size", "vol"])
            Cb = fm(Dm, "dX_f", ["dY_p", "dX_p", "X", "Y", "size", "vol"])
            cc = Dm.groupby("t").apply(lambda g: g[["dX_p", "dY_p"]].corr().iloc[0, 1] if len(g.dropna()) > 30 else np.nan)
            f_ = fm_ci(Cf, cal, "dX_p", 1)
            b_ = fm_ci(Cb, cal, "dY_p", 1)
            rows.append(dict(pair=f"{x} / {y}", sample=lab, x_leads_y=f_[3].split(" (")[0], y_leads_x=b_[3].split(" (")[0],
                             same_window_corr=float(np.nanmean(cc)), _f=f_[:3], _b=b_[:3]))
    T = pd.DataFrame(rows)
    print(T[["pair", "sample", "x_leads_y", "y_leads_x", "same_window_corr"]].to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
    chance(T["x_leads_y"].tolist() + T["y_leads_x"].tolist())
    print("x_leads_y: change in y over the next 5 weekly dates per 1 SD of x's change over the last 5, holding y's own past change "
          "and both levels; y_leads_x the reverse. Precedes = x_leads_y excludes 0 and y_leads_x does not; follows = the "
          "reverse; coincides = only the same-window correlation. Liquidity variables are proxies, never observed buying.")
    FIND["leadlag"] = T
    return T


def findings_frame(period):
    banner(f"D8  FINDINGS FRAME for {period}: the seven questions, numbers only (interpretation in the written findings)")
    F = FIND
    lines = []
    tr = F.get("transmission", {}).get("main", {})
    for h in (63, 189):
        if h in tr:
            r, p_, d_, rv, rvp = (tr[h][k] for k in ("real", "placebo", "diff", "reverse", "reverse_placebo"))
            lines.append(("A transmission", f"{h}s: own E63 -> peers {fmt_ci(*r)}; placebo {fmt_ci(*p_)}; real - placebo {fmt_ci(*d_)}; "
                                            f"peers -> stock {fmt_ci(*rv)} (placebo {fmt_ci(*rvp)})"))
    Tc = F.get("transmission", {}).get("conditions")
    if Tc is not None and len(Tc):
        sig = Tc[(Tc["_lo"] > 0) | (Tc["_hi"] < 0)]
        lines.append(("A conditions", "intervals excluding 0: " + ("; ".join(f"{a} {b:+.3f}" for a, b in zip(sig["condition"], sig["_d"])) or "none")))
    T = F.get("cohesion")
    if T is not None and len(T):
        for t_ in T.index:
            cells = {c[1:]: T.at[t_, c] for c in T.columns if c.startswith("_") and isinstance(T.at[t_, c], tuple)}
            pos = [k for k, (d, lo, hi) in cells.items() if lo > 0]
            neg = [k for k, (d, lo, hi) in cells.items() if hi < 0]
            lines.append(("B " + t_[:40], f"P(trend189) vs stable: higher in {pos or 'none'}; lower in {neg or 'none'}" +
                          ("  -> REVERSES between environments" if pos and neg else "")))
    comp = F.get("composition", {})
    for x in ("c_earn", "c_jump", "c_on", "c_id"):
        if ("fwdE_189", x) in comp:
            lines.append(("C " + x, f"later own energy per SD {fmt_ci(*comp[('fwdE_189', x)])}; absolute {fmt_ci(*comp[('abs', x)])}"))
    LL = F.get("leadlag")
    if LL is not None and len(LL):
        for _, r in LL[LL["sample"] == "all"].iterrows():
            fsig = r["_f"][1] > 0 or r["_f"][2] < 0
            bsig = r["_b"][1] > 0 or r["_b"][2] < 0
            verdict = "precedes" if fsig and not bsig else "follows" if bsig and not fsig else "both directions" if fsig and bsig else "coincides or none"
            lines.append(("D " + r["pair"], f"{r['pair'].split(' / ')[0]} {verdict} {r['pair'].split(' / ')[1]} (x leads {r['x_leads_y']}; y leads {r['y_leads_x']})"))
    on = F.get("onsets", {}).get("act_189")
    if on:
        early = [v for v, d in on.items() if d["first_sep"] is not None and d["first_sep"] <= 0]
        lines.append(("visible before", "variables separating 9-month continuation from failure at or before the actionable onset: " +
                      (", ".join(f"{v} ({on[v]['first_sep']:+d}w)" for v in early) or "none")))
    for a, b in lines:
        print(f"   {a:46s} {b}")
    FIND["frame_lines"] = lines
    return lines
