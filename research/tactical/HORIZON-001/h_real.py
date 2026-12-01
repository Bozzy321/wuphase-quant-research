# HORIZON-001 real-data study (definitions.md committed at 5bfe142 before any outcome). Research node, QC data only.
# Needs: wp_load.py globals (P2, MULT, SIG, SD, GROUPS, qb), wp_io.py (save), QC project files rr_orders.py, mvm.py,
# e1_core.py (only its loader functions), h_lib.py. Episodes come from mvm.py's unchanged ledger(); orders are read
# inside the kernel; only result tables leave QC (saved with wp_io.save).
import numpy as np, pandas as pd, math, time as _tm
_c = open("e1_core.py").read(); exec(_c[:_c.index("_t0 = _t.time()")], globals())
exec(open("h_lib.py").read(), globals())
EDAT = globals().get("EDAT", {})
for _tk in HMK:
    if _tk not in EDAT:
        EDAT[_tk] = eload(_tk)
FE = {tk: feat(EDAT[tk]["df"], EDAT[tk]["tick"], MULT[tk], tk) for tk in HMK}
UD = union_cal(FE); nU = len(UD)
CS = globals().get("CS_H")
if CS is None or len(CS) != nU:
    CS = corr_stack(FE, UD, HMK); CS_H = CS
_src = open("mvm.py").read(); _src = _src[:_src.index("LED = globals()")]
exec(_src, globals())
LEDH = globals().get("LEDH", {})
KEYS = [k for k in ("A2D", "M1", "BASE")]
for _k in KEYS:
    if _k not in LEDH:
        try:
            LEDH[_k] = ledger(_k)
        except Exception as _e:
            print("ledger failed", _k, repr(_e)[:200])
KEYS = [k for k in KEYS if k in LEDH]
CAPK = {"A2D": 10_000_000, "M1": 1_000_000, "BASE": 1_000_000}
O1, O2, O3 = [], [], []
O1.append("HORIZON-001 real data. Units: vol units (daily sd at the reference date). * = month-block 95% interval excludes 0.")
O1 += baseline_horizons(FE)


def uff(arr_by_mkt):
    """market-bar arrays -> union calendar (last value on or before each union date)."""
    M = np.full((nU, len(HMK)), np.nan)
    for j, tk in enumerate(HMK):
        M[FE[tk]["U"], j] = arr_by_mkt[tk]
    return pd.DataFrame(M).ffill().values


FU = uff({tk: FE[tk]["F"] for tk in HMK})
GI = np.array([list(HGRP).index(HCLS[tk]) for tk in HMK])
ALL = {}
for key in KEYS:
    L = LEDH[key]; EP = L["EP"].copy().reset_index(drop=True)
    POS = {}
    for tk in HMK:
        p = L["POSD"][tk]; POS[tk] = p.reindex(p.index.union(FE[tk]["dates"])).ffill().reindex(FE[tk]["dates"]).fillna(0.0).values
    PU = uff(POS)
    # strategy TPV proxy: capital + scaled cumulative marks
    mk_ = np.zeros(nU)
    for tk in HMK:
        d = L["DPNL"][tk]; ix = UD.get_indexer(d.index); ok = ix >= 0; np.add.at(mk_, ix[ok], np.nan_to_num(d.values[ok]))
    scl = EP.pnl.sum() / mk_.sum() if mk_.sum() != 0 else 1.0
    TPV = CAPK[key] + np.cumsum(mk_) * scl
    # class weights and IDM (harness formula, reconstructed)
    K = np.isfinite(FU); AW = np.zeros((nU, len(HMK))); IDM = np.ones(nU)
    for i in range(nU):
        k = K[i]
        if not k.any():
            continue
        g = GI[k]; ng = len(set(g)); cnt = np.bincount(g, minlength=6)
        AW[i, k] = 1.0 / (ng * cnt[GI[k]])
        sg = np.where(PU[i] != 0, np.sign(PU[i]), np.sign(np.nan_to_num(FU[i])))
        x = AW[i] * sg; v = float(x @ CS[i] @ x)
        IDM[i] = min(2.5, 1.0 / math.sqrt(v)) if v > 0 else 1.0
    # orders: forced exits
    ORDk = ORD.get(key) if "ORD" in globals() else None
    FORCED = set()
    if ORDk is not None and len(ORDk):
        o_ = ORDk[ORDk.tag.str.startswith("forced")]
        for v, dd in zip(o_.v, o_.dd):
            r_ = own(v); FORCED.add((PAR.get(r_, r_), pd.Timestamp(dd).normalize()))
    rec = []
    for i, e in EP.iterrows():
        P = FE[e.tk]; dts = P["dates"].values
        t0 = int(np.searchsorted(dts, np.datetime64(pd.Timestamp(e.d0)), side="right") - 1)
        t1 = -1 if e.open else int(np.searchsorted(dts, np.datetime64(pd.Timestamp(e.d1)), side="right") - 1)
        rec.append((t0, t1))
    EP["t0"] = [a for a, b in rec]; EP["t1"] = [b for a, b in rec]
    EP = EP[(EP.t0 >= 260) & (EP.t0 < np.array([FE[t]["n"] for t in EP.tk]) - 1)].reset_index(drop=True)
    cols = {c: [] for c in ("s0match", "carrier", "agree", "t12in", "cause", "sub", "driver", "grad", "life", "t12out", "fsout",
                            "post5", "post20", "post60", "c20s", "c20n", "c60s", "c60n", "c5s", "c5n", "nc1", "m60", "La", "Lc", "MFEv",
                            "avail", "adv1", "envk", "ctl60s", "ctl60n")}
    EXZ = {}
    for (tk, s), g in EP[~EP.open].groupby(["tk", "s"]):
        EXZ[(tk, s)] = hexz(FE[tk]["n"], g.t1.values)
    ENZ = {}
    for (tk, s), g in EP.groupby(["tk", "s"]):
        ENZ[(tk, s)] = hexz(FE[tk]["n"], g.t0.values)

    def actual_path(i, e, POS=POS):
        P = FE[e.tk]; n = P["n"]; t0 = int(e.t0); a = t0 + 1; q0 = e.q0 if e.q0 > 0 else 1.0
        last = n - 1 if e.open or e.t1 < 0 else min(int(e.t1), n - 1)
        pp = POS[e.tk][a:last + 1]; X = np.where(np.sign(pp) == e.s, pp / q0, 0.0)
        if not e.open and int(e.t1) + 1 <= n - 1:
            return a, np.r_[X, 0.0], False
        return a, X, True
    for i, e in EP.iterrows():
        P = FE[e.tk]; t0, t1, s, n = int(e.t0), int(e.t1), int(e.s), P["n"]; sd0 = P["sd"][t0]
        F0 = P["F"][t0]; cols["s0match"].append(np.sign(P["T12"][t0] if key == "M1" else F0) == s)
        ch = {h: s * SM / 4 * P["f"][h][t0] for h in HZ}
        cols["carrier"].append(max(ch, key=lambda h: ch[h])); cols["agree"].append(sum(1 for h in HZ if ch[h] > 0))
        cols["t12in"].append(P["T12"][t0] == s)
        a, X, op = actual_path(i, e); g_, c_ = seg(P, X, a, sd0); cum = np.cumsum(g_)
        cols["La"].append(g_.sum()); cols["MFEv"].append(max(0.0, cum.max() if len(cum) else 0.0))
        tend = (t1 if t1 >= 0 else n - 1)
        a2, Xc, _ = x_fixed(P, t0, s, tend); gc_, _ = seg(P, Xc, a2, sd0); cols["Lc"].append(gc_.sum())
        cols["m60"].append(gk(P, t0, 60, s)[0])
        hi_ = min(n - 1, max(tend, t0 + 60)); pth = s * (P["C"][t0 + 1:hi_ + 1] - P["O"][t0 + 1]) / sd0
        cols["avail"].append(np.nanmax(pth) if len(pth) else np.nan)
        ph = s * (P["C"][t0 + 1:tend + 1] - P["O"][t0 + 1]) / sd0
        dn = np.flatnonzero(ph <= -1); up = np.flatnonzero(ph >= 1)
        cols["adv1"].append(len(dn) > 0 and (len(up) == 0 or dn[0] < up[0]))
        k_ = int(min(max(tend - t0, 1), 120)); cc = ctl_idx(P, t0, ENZ[(e.tk, s)])
        v_ = s * gk(P, cc, k_) - 3 * P["tick"] / P["sd"][cc] if len(cc) else np.array([])
        cols["envk"].append(np.nanmean(v_) if len(v_) and np.isfinite(v_).any() else np.nan)
        v6 = s * gk(P, cc, 60) if len(cc) else np.array([])
        cols["ctl60s"].append(np.nansum(v6)); cols["ctl60n"].append(np.isfinite(v6).sum())
        if e.open or t1 < 0:
            for c in ("cause", "sub", "driver"):
                cols[c].append("open")
            for c in ("grad", "life", "t12out", "fsout", "post5", "post20", "post60", "c20s", "c20n", "c60s", "c60n", "c5s", "c5n", "nc1"):
                cols[c].append(np.nan)
            continue
        life = t1 - t0; cols["life"].append(life)
        grad = False
        if key == "A2D":
            u0 = sd0 * math.sqrt(21)
            for t in range(t0 + 21, t1 + 1):
                if s * (P["C"][t] - P["C"][t0]) / u0 >= 1:
                    grad = True; break
        cols["grad"].append(grad)
        cols["t12out"].append(P["T12"][t1] == s); cols["fsout"].append(np.sign(P["Fs"][t1]) == s)
        for k in (5, 20, 60):
            cols[f"post{k}"].append(gk(P, t1, k, s)[0])
            cx = ctl_idx(P, t1, EXZ[(e.tk, s)]); vv = s * gk(P, cx, k) if len(cx) else np.array([])
            cols[f"c{k}s"].append(np.nansum(vv)); cols[f"c{k}n"].append(np.isfinite(vv).sum())
        F1 = P["F"][t1]; drv = min(HZ, key=lambda h: s * (P["f"][h][t1] - P["f"][h][t0]))
        cols["driver"].append({20: "fast20", 60: "med60", 130: "slow130", 260: "slow260"}[drv])
        u0_, u1_ = P["U"][t0], P["U"][t1]; m = HMK.index(e.tk)
        cause, sub, nc1 = None, "", np.nan
        if (e.tk, pd.Timestamp(e.d1).normalize()) in FORCED:
            cause = "E1 forced"
        elif key == "M1":
            cause = "E2' structural (T12 flip)" if P["T12"][t1] != s else "E5' risk/rounding/eligibility"
        elif key == "A2D" and grad and np.sign(P["Fs"][t1]) != s:
            cause = "E2 structural (Fs flip)"
        elif not (key == "A2D" and grad) and np.sign(F1) != s:
            cause = "E3 blend sign"
        if cause is None or key != "M1":
            FP0 = F0
            FP1 = (s * max(abs(F1) if np.sign(F1) == s else 0.0, 0.5)) if (key == "A2D" and grad) else F1
            sc0 = AW[u0_, m] * IDM[u0_] * TPV[u0_] / (P["sd"][t0] * P["mult"]); sc1 = AW[u1_, m] * IDM[u1_] * TPV[u1_] / (P["sd"][t1] * P["mult"])
            if FP0 != 0 and sc0 > 0 and np.isfinite(FP1):
                nc1 = e.q0 * (FP1 * sc1) / (FP0 * sc0)
            if cause is None:
                if np.isfinite(nc1) and s * nc1 >= 1:
                    cause = "E6 unexplained"
                else:
                    fpart = math.log(max(abs(FP1), 1e-6) / max(abs(FP0), 1e-6))
                    parts = {"class weight": math.log(max(AW[u1_, m], 1e-9) / max(AW[u0_, m], 1e-9)), "IDM": math.log(IDM[u1_] / IDM[u0_]),
                             "capital": math.log(max(TPV[u1_], 1) / max(TPV[u0_], 1)), "volatility": -math.log(P["sd"][t1] / P["sd"][t0])}
                    if fpart <= sum(parts.values()):
                        cause = "E4 forecast fade"
                    else:
                        cause = "E5 risk rescale"; sub = min(parts, key=lambda q: parts[q])
        cols["cause"].append(cause); cols["sub"].append(sub); cols["nc1"].append(nc1)
    for c, v in cols.items():
        EP[c] = v
    for c in ("t12out", "fsout", "grad", "s0match", "t12in", "adv1"):
        EP[c] = pd.to_numeric(pd.Series(EP[c]).map(lambda z: np.nan if z is None or (isinstance(z, float) and np.isnan(z)) else float(bool(z))), errors="coerce")
    EP["per"] = hper(EP.d0); EP["exper"] = np.where(EP.open, "open", EP.per)
    EP["d1x"] = [FE[t]["dates"][int(x)] if x >= 0 else pd.NaT for t, x in zip(EP.tk, EP.t1)]
    ALL[key] = dict(EP=EP, POS=POS, actual=actual_path)
    # ---------------- Q1 report
    c = EP[~EP.open]
    O1.append(f"== {key}: episodes {len(EP)} (closed {len(c)}, open {int(EP.open.sum())}); fill P&L {EP.pnl.sum() / 1e3:+,.0f}k; reconstruction: entry sign match {EP.s0match.mean():.0%};"
              f" TPV mark scale {scl:.3f}; median life closed {c.life.median():.0f} bars; never-favourable closed losers (MFE<1R) median life {c[(c.pnl < 0) & (c.MFE < c.R)].life.median():.0f}")
    if key != "M1":
        O1.append("  entry thesis carrier (largest blend contribution in trade direction): n / fill P&L / median life / share T12-aligned / exit causes")
        for h in HZ:
            q = EP[EP.carrier == h]; qc = q[~q.open]
            O1.append(f"    f{h:<3d} n{len(q):5d} {q.pnl.sum() / 1e3:+9,.0f}k life {qc.life.median():5.0f} T12-aligned {q.t12in.mean():.0%} | " +
                      ", ".join(f"{k_[:2]} {(qc.cause == k_).mean():.0%}" for k_ in sorted(qc.cause.unique())))
        O1.append("  components agreeing with the trade at entry (0-4): " + " | ".join(f"{a_}: n{int((EP.agree == a_).sum())} {EP[EP.agree == a_].pnl.sum() / 1e3:+,.0f}k" for a_ in range(5)))
    O1.append(f"  T12 aligned at entry: {EP.t12in.mean():.0%} (fill P&L aligned {EP[EP.t12in == 1].pnl.sum() / 1e3:+,.0f}k, not aligned {EP[EP.t12in != 1].pnl.sum() / 1e3:+,.0f}k)")
    O1.append("  exit cause | n | share | fill P&L | median life | T12 still = s at exit | Fs still = s | post5/20/60 gross mean | EV20 | EV60 (post minus pooled same-environment control)")
    for cz, q in c.groupby("cause"):
        O1.append(f"    {cz:30s} n{len(q):5d} {len(q) / len(c):4.0%} {q.pnl.sum() / 1e3:+9,.0f}k life {q.life.median():4.0f} T12same {q.t12out.mean():4.0%} Fssame {q.fsout.mean():4.0%} | "
                  f"{q.post5.mean():+.2f}/{q.post20.mean():+.2f}/{q.post60.mean():+.2f} | EV20 {fmt_ci(evb_pooled(q.post20, q.c20s, q.c20n, q.d1x))} EV60 {fmt_ci(evb_pooled(q.post60, q.c60s, q.c60n, q.d1x))}")
        if cz.startswith("E3"):
            O1.append("        blend-sign exits by driver (most negative component change since entry): " + ", ".join(f"{d_} {int((q.driver == d_).sum())} ({q[q.driver == d_].pnl.sum() / 1e3:+,.0f}k)" for d_ in ("fast20", "med60", "slow130", "slow260")))
        if cz.startswith("E5 "):
            O1.append("        risk-rescale exits by largest negative piece: " + ", ".join(f"{d_} {int((q['sub'] == d_).sum())}" for d_ in ("IDM", "volatility", "class weight", "capital")))
    O1.append(f"  all closed: T12 still = s at exit {c.t12out.mean():.0%}; EV5 {fmt_ci(evb_pooled(c.post5, c.c5s, c.c5n, c.d1x))} EV20 {fmt_ci(evb_pooled(c.post20, c.c20s, c.c20n, c.d1x))} EV60 {fmt_ci(evb_pooled(c.post60, c.c60s, c.c60n, c.d1x))}")
    for nm, q in (("T12 still = s", c[c.t12out == 1]), ("T12 flipped", c[c.t12out == 0]), ("life <= 5", c[c.life <= 5]), ("life > 60", c[c.life > 60])):
        O1.append(f"    {nm:14s} n{len(q):5d} {q.pnl.sum() / 1e3:+9,.0f}k post5/20/60 {q.post5.mean():+.2f}/{q.post20.mean():+.2f}/{q.post60.mean():+.2f} EV20 {fmt_ci(evb_pooled(q.post20, q.c20s, q.c20n, q.d1x))} EV60 {fmt_ci(evb_pooled(q.post60, q.c60s, q.c60n, q.d1x))}")
    for p in ("10-16", "17-22", "23-26"):
        q = c[c.per == p]
        O1.append(f"    entry {p}: n{len(q)} T12same at exit {q.t12out.mean():.0%} EV20 {fmt_ci(evb_pooled(q.post20, q.c20s, q.c20n, q.d1x))} EV60 {fmt_ci(evb_pooled(q.post60, q.c60s, q.c60n, q.d1x))} | causes " +
                  ", ".join(f"{k_[:3]} {(q.cause == k_).mean():.0%}" for k_ in sorted(q.cause.unique())))
    O1.append(f"  reconstruction check: exits with calibrated target |n_c| < 0.5 among E3-E5: {(np.abs(c[c.cause.str[:2].isin(['E3', 'E4', 'E5'])].nc1) < 0.5).mean():.0%}")
HZ1_OUT = "\n".join(O1)
save("o_hz1", HZ1_OUT)

# ---------------- Q2: management families on common entries
FAMS = ("A", "M", "B5", "B20", "B60", "B120", "C", "D")
FR = {}
for key in ALL:
    EP = ALL[key]["EP"]; ap = ALL[key]["actual"]
    res, epr, txc, dinfo = run_fams(FE, EP, UD, CS, HMK, fams=FAMS, with_actual=ap)
    FR[key] = (res, epr, txc, dinfo)
    O2.append(f"== {key} entries n{len(EP)}; families: A actual, M (a') mechanical A2-D lifecycle rule, B fixed horizon, C structural (T12), D constant risk + portfolio limit (exit as C)."
              f" D limit binds on {dinfo['bind']:.0%} of days, mean scale {dinfo['g'].mean():.2f}, mean |net units| per held market {np.abs(dinfo['units'])[np.abs(dinfo['units']) > 0].mean():.1f}")
    O2 += fam_table(res, UD, FAMS, base="A")
    O2.append("  per-episode mean net vol units (entry-date sd) by entry period, and mean held bars:")
    for f in FAMS:
        v = (epr[f][:, 0] - epr[f][:, 1])
        O2.append(f"    {f:5s} " + " | ".join(f"{p} {np.nanmean(v[EP.per.values == p]):+.2f} ({np.nanmean(epr[f][EP.per.values == p, 2]):.0f} bars)" for p in ("10-16", "17-22", "23-26"))
                  + f" | paired vs A: {fmt_ci(mblock(v - (epr['A'][:, 0] - epr['A'][:, 1]), EP.d0.values))}")
    sub = EP[EP.t12in == 1].reset_index(drop=True)
    res2, _, _, _ = run_fams(FE, sub, UD, CS, HMK, fams=("A", "C"), with_actual=lambda i, e: ap(i, e))
    O2.append(f"  T12-aligned entries only (n{len(sub)}):")
    O2 += fam_table(res2, UD, ("A", "C"), base="A", label="    ")
    # dominance rule (definitions)
    for f in FAMS[1:]:
        shs = []
        for pn, a, b in PERS:
            sel = (UD >= a) & (UD <= b)
            shs.append(sstats((res[f]["g"] - res[f]["c"])[sel])["sh"] - sstats((res["A"]["g"] - res["A"]["c"])[sel])["sh"])
        sel = (UD >= "2010-01-01") & (UD <= "2026-10-30")
        _, (slo, shi) = boot_pair((res[f]["g"] - res[f]["c"])[sel], (res["A"]["g"] - res["A"]["c"])[sel], month_codes(UD, sel))
        O2.append(f"  dominance check {f}: Sharpe minus A by period " + "/".join(f"{x:+.2f}" for x in shs) + f"; full-sample interval [{slo:+.2f},{shi:+.2f}] -> {'DOMINATES' if min(shs) > 0 and slo > 0 else 'no'}")
HZ2_OUT = "\n".join(O2)
save("o_hz2", HZ2_OUT)

# ---------------- Q3: attribution, winners, missed opportunities
BEG, FIN = pd.Timestamp("2010-06-01"), pd.Timestamp("2026-10-30")
OPWH = []
for tk in HMK:
    P = FE[tk]; sel = (P["dates"] >= BEG) & (P["dates"] <= FIN); ii = np.flatnonzero(sel); v = np.nan_to_num(P["r"][ii])
    cs = np.r_[0.0, np.cumsum(v)]; wins = []
    for i in range(0, len(v) - 120, 20):
        mm = (cs[i + 120] - cs[i]) / math.sqrt(120)
        if abs(mm) >= 2:
            wins.append([i, i + 120, int(np.sign(mm))])
    merged = []
    for w in wins:
        if merged and w[0] < merged[-1][1]:
            if w[2] == merged[-1][2]:
                merged[-1][1] = max(merged[-1][1], w[1]); continue
            w = [merged[-1][1], w[1], w[2]]
            if w[1] - w[0] < 20:
                continue
        merged.append(list(w))
    for a, b, dsg in merged:
        OPWH.append(dict(tk=tk, a=int(ii[a]), b=int(ii[b - 1]), dir=dsg))
OPWH = pd.DataFrame(OPWH)
WIN = {tk: np.zeros(FE[tk]["n"], int) for tk in HMK}
for w in OPWH.itertuples():
    WIN[w.tk][w.a:w.b + 1] = w.dir
for key in ALL:
    EP = ALL[key]["EP"]; c = EP[~EP.open].copy()
    cat = []
    for e in c.itertuples():
        if e.pnl < 0:
            if e.La >= 0:
                k = "L1 execution friction"
            elif e.maxq >= 2 * e.q0 and e.Lc > 0.5 * e.La:
                k = "L2 excessive exposure"
            elif e.MFEv >= 1:
                k = "L3 profit giveback"
            elif not np.isfinite(e.m60):
                k = "L? recent (no 60-bar outcome)"
            elif e.m60 <= -1:
                k = "L4 incorrect direction"
            elif e.m60 < 1:
                k = "L5 unattractive opportunity"
            elif e.adv1 == 1:
                k = "L6 poor entry timing"
            elif e.cause[:2] in ("E1", "E2", "E5", "E6") and not e.cause.startswith("E2'"):
                k = "L7 premature exit"
            else:
                k = "L8 incompatible horizon"
        elif e.pnl > 0:
            w_ = WIN[e.tk][int(e.t0) + 1:int(e.t1) + 1]
            if len(w_) and (w_ == e.s).mean() >= 0.5:
                k = "W1 large-move capture"
            elif np.isfinite(e.envk) and e.envk > 0:
                k = "W2 environment-supported"
            else:
                k = "W3 idiosyncratic"
        else:
            k = "zero"
        cat.append(k)
    c["cat"] = cat; c["repx"] = c.rep & ~(c.m60 >= 1)
    los = c[c.pnl < 0]; win = c[c.pnl > 0]
    O3.append(f"== {key}: closed {len(c)}; losers {len(los)} {los.pnl.sum() / 1e3:+,.0f}k; winners {len(win)} {win.pnl.sum() / 1e3:+,.0f}k; open {int(EP.open.sum())} {EP[EP.open].pnl.sum() / 1e3:+,.0f}k")
    O3.append("  losers (first match): category | n | fill loss | share of loss | median life | of which repeated-unresolved (n, loss) | by period loss 10-16/17-22/23-26")
    for k_, q in los.groupby("cat"):
        O3.append(f"    {k_:30s} n{len(q):5d} {q.pnl.sum() / 1e3:+9,.0f}k {q.pnl.sum() / los.pnl.sum():4.0%} life {q.life.median():4.0f} | rep {int(q.repx.sum())} {q[q.repx].pnl.sum() / 1e3:+,.0f}k | "
                  + "/".join(f"{q[q.per == p].pnl.sum() / 1e3:+,.0f}k" for p in ("10-16", "17-22", "23-26")))
    O3.append(f"    repeated expenditure overlay total: n{int(los.repx.sum())} {los[los.repx].pnl.sum() / 1e3:+,.0f}k ({los[los.repx].pnl.sum() / los.pnl.sum():.0%} of losses)")
    O3.append("  winners: category | n | fill P&L | median life | capture (marks / available move, median) | giveback vu median | exit causes | T12 still = s at exit | post60 mean")
    for k_, q in win.groupby("cat"):
        cap = (q.La / q.avail).where(q.avail > 0)
        O3.append(f"    {k_:26s} n{len(q):5d} {q.pnl.sum() / 1e3:+9,.0f}k life {q.life.median():4.0f} capture {cap.median():+.2f} giveback {(q.MFEv - q.La).median():.2f} | "
                  + ", ".join(f"{z[:3]} {(q.cause == z).mean():.0%}" for z in sorted(q.cause.unique())) + f" | T12same {q.t12out.mean():.0%} | post60 {q.post60.mean():+.2f}"
                  + " | by period P&L " + "/".join(f"{q[q.per == p].pnl.sum() / 1e3:+,.0f}k" for p in ("10-16", "17-22", "23-26")))
    O3.append(f"  winners overall: capture median {(win.La / win.avail).where(win.avail > 0).median():+.2f}, sum marks / sum available {win.La.sum() / win.avail[win.avail > 0].sum():+.2f}; top 10% of winners earn {win.pnl.sort_values(ascending=False).head(max(1, len(win) // 10)).sum() / win.pnl.sum():.0%} of winner P&L")
    res, epr, txc, dinfo = FR[key]
    O3.append("  opportunity windows (fixed rule, |120-session move| >= 2 vol units) and flat market-days, per family: day-weighted aligned/flat/opposite share inside windows | net USD inside windows | outside (no-window days) | per year")
    for f in FAMS:
        inside, outside, al, fl, op_, nd = 0.0, 0.0, 0, 0, 0, 0
        for tk in HMK:
            P = FE[tk]; sel = (P["dates"] >= BEG) & (P["dates"] <= FIN); w = WIN[tk][sel]; gm = res[f]["gm"][tk][sel]; xm = np.sign(res[f]["xm"][tk][sel])
            inside += gm[w != 0].sum(); outside += gm[w == 0].sum()
            al += int(((xm == w) & (w != 0)).sum()); fl += int(((xm == 0) & (w != 0)).sum()); op_ += int(((xm == -w) & (w != 0)).sum()); nd += int((w != 0).sum())
        yrs = 16.4
        O3.append(f"    {f:5s} aligned {al / nd:.0%} flat {fl / nd:.0%} opposite {op_ / nd:.0%} | inside {inside * UNIT / yrs / 1e3:+,.0f}k/yr outside {outside * UNIT / yrs / 1e3:+,.0f}k/yr")
O3.append(f"windows: {len(OPWH)}, market-days {int(sum((w != 0).sum() for w in WIN.values()))}")
HZ3_OUT = "\n".join(O3)
save("o_hz3", HZ3_OUT)
print(HZ1_OUT[-2000:]); print(HZ2_OUT[-1500:]); print(HZ3_OUT[-1500:])
