# WuPhase CTA-LIFE L2 report library (measurement output only, no trading effect)
import math
import traceback
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import numpy as np
from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL, REBAL_DOW, GUARD, COST_MULT, ROLL_MULT

MARKETS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
           "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
GROUP_OF = {tk: g for g, L in MARKETS.items() for tk in L}
CAPITAL = 10_000_000
HALF1, HALF2 = range(2010, 2016), range(2016, 2023)


def tstat(xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    if len(xs) < 3:
        return float("nan"), float("nan"), len(xs)
    a = np.array(xs)
    sd = a.std(ddof=1)
    return float(a.mean()), float(a.mean() / (sd / math.sqrt(len(a)))) if sd > 0 else float("nan"), len(a)


def diag_report(self, st0):
    def st(k, v):
        v = str(v)
        for i in range(0, max(len(v), 1), 200):
            st0(k + ("" if i == 0 else f" .{i // 200}"), v[i:i + 200])
    R = self.ep_rec
    if not R:
        st("P0", "no episodes")
        return
    pnl = np.array([r["pnl"] for r in R])
    peak = np.array([r["peak"] for r in R])
    dur = np.array([r["dur"] for r in R])
    mfe = np.array([r["mfe"] for r in R])
    mae = np.array([r["mae"] for r in R])
    win, pp = pnl > 0, peak > 0
    gb = peak[pp] - pnl[pp]
    st("P1 episodes", f"n {len(R)} winners {int(win.sum())} losers {int((~win).sum())}; P&L winners {pnl[win].sum() / 1e3:,.0f}k "
       f"losers {pnl[~win].sum() / 1e3:,.0f}k; duration median {np.median(dur):.0f} p90 {np.percentile(dur, 90):.0f}; winners "
       f"{np.median(dur[win]):.0f} losers {np.median(dur[~win]):.0f} sessions")
    st("P2 path", f"MFE (daily vol units) median {np.median(mfe):.1f} p90 {np.percentile(mfe, 90):.1f}; MAE median {np.median(mae):.1f} "
       f"p10 {np.percentile(mae, 10):.1f}; deepest correction median {np.median([r['maxdd'] for r in R]):.1f}; recovered to a new "
       f"extreme after it {np.mean([r['rec'] for r in R]):.2f}; sessions from best price to exit median "
       f"{np.median([r['since_best'] for r in R]):.0f}; trend age at entry median {np.median([r['age'] for r in R]):.0f}")
    st("P3 giveback", f"ever in profit {int(pp.sum())} of {len(R)}, of which ended losing {int((pp & ~win).sum())}; given back from peak "
       f"{gb.sum() / 1e3:,.0f}k (winners {(peak[pp & win] - pnl[pp & win]).sum() / 1e3:,.0f}k, turned losers "
       f"{(peak[pp & ~win] - pnl[pp & ~win]).sum() / 1e3:,.0f}k); ratio median {np.median(gb / peak[pp]):.2f} p75 {np.percentile(gb / peak[pp], 75):.2f}")
    p21 = [r for r in R if r["post21"] is not None]
    p63 = [r for r in R if r["post63"] is not None]
    mean = lambda rs, k: float(np.mean([r[k] for r in rs])) if rs else float("nan")
    st("P4 post-exit", f"direction-adjusted move after exit (monthly vol units): 21s mean {mean(p21, 'post21'):+.2f} share>=1 "
       f"{np.mean([r['post21'] >= 1 for r in p21]):.2f}; 63s mean {mean(p63, 'post63'):+.2f} share>=1 {np.mean([r['post63'] >= 1 for r in p63]):.2f} "
       f"share<=-1 {np.mean([r['post63'] <= -1 for r in p63]):.2f}; 63s winners {mean([r for r in p63 if r['pnl'] > 0], 'post63'):+.2f} "
       f"losers {mean([r for r in p63 if r['pnl'] <= 0], 'post63'):+.2f}")
    st("P5 re-entry", f"same-direction re-entry within 21 sessions {np.mean([r['reentry'] for r in R]):.2f}; opposite entry within 5 "
       f"{np.mean([r['flip_in'] for r in R]):.2f}; episodes per market-year {len(R) / max(1, len(set((r['tk'], r['year']) for r in R))):.1f}")
    fees, slip, roll = (sum(r[k] for r in R) for k in ("fees", "slip", "roll"))
    st("P6 costs", f"fees {fees / 1e3:,.0f}k signed slippage {slip / 1e3:,.0f}k (1-tick model charge {self.tickc / 1e3:,.0f}k, timing drift "
       f"{(slip - self.tickc) / 1e3:,.0f}k), rolls (fees+slippage) {roll / 1e3:,.0f}k; "
       f"episode P&L before costs {(pnl.sum() + fees + slip) / 1e3:,.0f}k, after {pnl.sum() / 1e3:,.0f}k")
    cf = np.array([r["cf"] for r in R])
    st("P7 exposure changes", f"actual minus constant-entry-size P&L {(pnl.sum() - cf.sum()) / 1e3:,.0f}k (winners "
       f"{(pnl[win].sum() - cf[win].sum()) / 1e3:,.0f}k, losers {(pnl[~win].sum() - cf[~win].sum()) / 1e3:,.0f}k); constant-size {cf.sum() / 1e3:,.0f}k")
    per, cls = defaultdict(float), defaultdict(lambda: [0.0, 0.0])
    srt = sorted(R, key=lambda r: -r["pnl"])
    k5 = max(1, len(R) // 20)
    top = set(id(r) for r in srt[:k5])
    for r in R:
        per["2010-15" if r["year"] <= 2015 else ("2016-19" if r["year"] <= 2019 else "2020-22")] += r["pnl"]
        g = GROUP_OF[r["tk"]]
        cls[g][0] += r["pnl"]
        cls[g][1] += r["pnl"] if id(r) in top else 0.0
    st("P8 concentration", "by entry period $k " + " ".join(f"{k}:{v / 1e3:+,.0f}" for k, v in sorted(per.items())) +
       "; by class total/top5% " + " ".join(f"{k}:{v[0] / 1e3:+,.0f}/{v[1] / 1e3:+,.0f}" for k, v in sorted(cls.items())) +
       f"; top 5% episodes {sum(r['pnl'] for r in srt[:k5]) / 1e3:,.0f}k")
    A = defaultdict(lambda: [0, 0.0, 0.0])
    for r in R:
        fore = (r["post63"] or 0.0) * r["v"] * math.sqrt(21) * abs(r["q0"]) * r["mult"]
        if r["flipped"] and r["dur"] < 21:
            k = "1 oscillation"
        elif r["mfe"] < math.sqrt(21) and r["pnl"] <= 0:
            k = "2 failed start"
        elif r["post63"] is not None and r["post63"] >= 1:
            k = "3 premature exit"
        elif r["peak"] > 0 and r["pnl"] < 0.5 * r["peak"] and (r["post63"] is None or r["post63"] <= 0):
            k = "4 late exit"
        elif r["pnl"] > 0:
            k = "5 winner kept"
        else:
            k = "6 other loss"
        A[k][0] += 1
        A[k][1] += r["pnl"]
        A[k][2] += max(fore, 0.0)
    st("AT classes", " | ".join(f"{k}: n {v[0]} P&L {v[1] / 1e3:+,.0f}k continuation after exit {v[2] / 1e3:,.0f}k" for k, v in sorted(A.items())))
    ys = {y: v for y, v in getattr(self, "yearly", {}).items() if y >= 2010}
    ex = [v for y, v in ys.items() if y not in (2020, 2022)]
    st("AT ex2020_2022", f"annualised {100 * (np.prod([1 + v for v in ex]) ** (1 / max(1, len(ex))) - 1):+.2f}% over {len(ex)} years; "
       f"all {len(ys)} years {100 * (np.prod([1 + v for v in ys.values()]) ** (1 / max(1, len(ys))) - 1):+.2f}%")
    q = lambda a: " ".join(f"p{p} {np.percentile(a, p):.1f}" for p in (50, 75, 90, 95, 99)) + f" max {np.max(a):.1f}"
    st("E dev ticks", "; ".join(f"{k} n {len(v)}: {q(np.array(v))}" for k, v in self.dev.items() if v))
    G = np.array(self.gap_hist) if self.gap_hist else np.zeros((1, 2))
    res = G[:, 0] - G[:, 1]
    st("E ledger", f"LEAN minus ledger final {G[-1, 0]:,.0f} = price-source gap {G[-1, 1]:,.0f} + residual {res[-1]:,.0f}; max |total| "
       f"{np.abs(G[:, 0]).max():,.0f} max |gap| {np.abs(G[:, 1]).max():,.0f} max |residual| {np.abs(res).max():,.0f}")
    U = np.array(self.upd_hist) if self.upd_hist else np.array([0])
    Qm = np.array(self.qmis) if self.qmis else np.array([0.0])
    st("E qty", f"decisions where LEAN holdings differ from the ledger's {int((Qm > 0).sum())}; max contracts differing {Qm.max():.0f}; "
       f"LEAN total fees {float(self.portfolio.total_fees):,.0f} vs ledger {self.fees:,.0f}")
    mat = [r for r in R if abs(r["F0"]) >= 0.5]
    if mat:
        mp_ = np.array([r["pnl"] for r in mat])
        st("P9 material", f"episodes entered with |F| >= 0.5: n {len(mat)}, winners {int((mp_ > 0).sum())}, P&L {mp_.sum() / 1e3:,.0f}k, "
           f"duration median {np.median([r['dur'] for r in mat]):.0f}; smaller-signal episodes n {len(R) - len(mat)} P&L "
           f"{(pnl.sum() - mp_.sum()) / 1e3:,.0f}k")
    st("E sessions", f"decisions {len(self.eq)}; market updates per decision median {np.median(U):.0f} p5 {np.percentile(U, 5):.0f} "
       f"max {U.max()}; decisions with fewer than 10 markets {int((U < 10).sum())}; sessions per market {min(self.nsess.values())} to {max(self.nsess.values())}")
    rows = []
    for tk in self.F:
        D = self.dchk[tk]
        cb, hb = max(D["cont_bars"], 1), max(D["held_bars"], 1)
        rows.append(f"{tk} c0 {D['cont_zero_chg'] / cb:.3f} oiNoBar {D['oi_mapped_no_bar'] / cb:.2f} oiSerial {D['oi_mapped_serial'] / cb:.2f} "
                    f"z&s {D['zero_and_serial']} h0 {D['held_zero_chg'] / hb:.3f} hv0 {D['held_zero_vol'] / hb:.3f}")
    st("D data 1", "; ".join(rows[:10]))
    st("D data 2", "; ".join(rows[10:]))



def lc_report(self, st):
    L = self.lca
    def agg(f):
        o = defaultdict(lambda: np.zeros(8))
        for k, v in L.items():
            g = f(k)
            if g is not None:
                o[g] += np.array(v, dtype=float)
        return o
    def fmt(v):
        n63 = max(v[2], 1)
        return (f"n {int(v[2])} f21 {v[1] / max(v[0], 1):+.3f} f63 {v[3] / n63:+.3f} up1st {v[4] / n63:.2f} dn1st {v[5] / n63:.2f} "
                f"newext {v[6] / n63:.2f}")
    tot = agg(lambda k: 0)[0]
    st("L0 all states", fmt(tot))
    AN = ["0-5", "6-20", "21-60", "61-130", "131+"]
    PN = ["<0", "0-1", "1-3", "3+"]
    DN = ["<.5", ".5-1", "1-2", "2+"]
    KN = ["<1", "1-3", "3+"]
    o = agg(lambda k: k[0])
    st("L1 by age", " | ".join(f"{AN[i]}: {fmt(o[i])}" for i in sorted(o)))
    o = agg(lambda k: k[1])
    st("L2 by profit", " | ".join(f"{PN[i]}: {fmt(o[i])}" for i in sorted(o)))
    o = agg(lambda k: (k[0], k[1]))
    st("L3 age x profit f63 (n)", " ".join(f"{AN[a]}/{PN[p]}:{o[(a, p)][3] / max(o[(a, p)][2], 1):+.2f}({int(o[(a, p)][2])})"
                                       for a in range(5) for p in range(4) if (a, p) in o))
    grp = lambda k: "new" if k[0] <= 1 else ("estab" if (k[0] >= 3 and k[3] == 2) else None)
    o = agg(lambda k: (grp(k), k[2]) if grp(k) else None)
    for g in ("new", "estab"):
        st("L4 correction " + g, " | ".join(f"corr {DN[d]}: {fmt(o[(g, d)])}" for d in range(4) if (g, d) in o))
    o = agg(lambda k: (k[3], k[2]))
    st("L4b peak x corr f63 newext", " ".join(f"pk{KN[a]}/c{DN[d]}:{o[(a, d)][3] / max(o[(a, d)][2], 1):+.2f}/{o[(a, d)][6] / max(o[(a, d)][2], 1):.2f}({int(o[(a, d)][2])})"
                                           for a in range(3) for d in range(4) if (a, d) in o))
    def yr(f):
        o = agg(lambda k: (f(k), k[4]) if f(k) is not None else None)
        return o
    def comp(name, fa, fb, idx=3, cnt=2):
        oa, ob = yr(fa), yr(fb)
        ys = sorted(set(y for (_, y) in oa) & set(y for (_, y) in ob))
        d = {}
        for y in ys:
            va, vb_ = oa[(True, y)], ob[(True, y)]
            if va[cnt] >= 20 and vb_[cnt] >= 20:
                d[y] = va[idx] / va[cnt] - vb_[idx] / vb_[cnt]
        if len(d) >= 4:
            m_, t_, n_ = tstat(list(d.values()))
            h1 = [v for y, v in d.items() if y in HALF1]
            h2 = [v for y, v in d.items() if y in HALF2]
            st(name, f"mean {m_:+.3f} t {t_:+.2f} years {n_} halves {np.mean(h1) if h1 else float('nan'):+.3f}/{np.mean(h2) if h2 else float('nan'):+.3f}")
        else:
            st(name, f"too few years {len(d)}")
    comp("L5a estab minus new f63", lambda k: True if (k[0] >= 3 and k[3] == 2) else None, lambda k: True if k[0] <= 1 else None)
    comp("L5b estab corr1-2 minus corr<.5 f63", lambda k: True if (k[0] >= 3 and k[3] == 2 and k[2] == 2) else None,
         lambda k: True if (k[0] >= 3 and k[3] == 2 and k[2] == 0) else None)
    comp("L5c new corr1-2 minus corr<.5 f63", lambda k: True if (k[0] <= 1 and k[2] == 2) else None,
         lambda k: True if (k[0] <= 1 and k[2] == 0) else None)
    comp("L5d profit3+ minus profit<0 f63", lambda k: True if k[1] == 3 else None, lambda k: True if k[1] == 0 else None)
    R = self.ep_rec
    if not R:
        return
    pnl = np.array([r["pnl"] for r in R])
    srt = np.argsort(-pnl)
    top5 = set(srt[:max(1, len(R) // 20)].tolist())
    top1 = set(srt[:max(1, len(R) // 100)].tolist())
    bd = lambda d: "a<=20" if d <= 20 else ("b21-130" if d <= 130 else "c131+")
    out = []
    for b in ("a<=20", "b21-130", "c131+"):
        ix = [i for i, r in enumerate(R) if bd(r["dur"]) == b]
        if not ix:
            continue
        pp = pnl[ix]
        pre = sum(R[i]["pnl"] + R[i]["fees"] + R[i]["slip"] for i in ix)
        out.append(f"{b}: n {len(ix)} win {np.mean(pp > 0):.2f} P&L {pp.sum() / 1e3:+,.0f}k before costs {pre / 1e3:+,.0f}k "
                   f"excl top1% {sum(pnl[i] for i in ix if i not in top1) / 1e3:+,.0f}k excl top5% {sum(pnl[i] for i in ix if i not in top5) / 1e3:+,.0f}k")
    st("L6 duration economics", " | ".join(out))
    byy = defaultdict(float)
    for r in R:
        if 21 <= r["dur"] <= 130:
            byy[r["year"]] += r["pnl"] / CAPITAL
    st("L6b medium 21-130 yearly (frac of capital)", " ".join(f"{y}:{v:+.3f}" for y, v in sorted(byy.items())) + " | t " +
       f"{tstat(list(byy.values()))[1]:+.2f}" if len(byy) > 2 else "n/a")
    acc = np.zeros(4)
    acc_ex = np.zeros(4)
    for i, r in enumerate(R):
        s20, s60, s130 = r.get("snap20"), r.get("snap60"), r.get("snap130")
        c20 = s20[3] if s20 else r["pnl"]
        c60 = s60[3] if s60 else r["pnl"]
        c130 = s130[3] if s130 else r["pnl"]
        v = np.array([c20, c60 - c20, c130 - c60, r["pnl"] - c130])
        acc += v
        if i not in top5:
            acc_ex += v
    st("L7 P&L accrued by age band", f"all: 0-20 {acc[0] / 1e3:+,.0f}k 21-60 {acc[1] / 1e3:+,.0f}k 61-130 {acc[2] / 1e3:+,.0f}k 131+ {acc[3] / 1e3:+,.0f}k"
       f" | excl top5%: 0-20 {acc_ex[0] / 1e3:+,.0f}k 21-60 {acc_ex[1] / 1e3:+,.0f}k 61-130 {acc_ex[2] / 1e3:+,.0f}k 131+ {acc_ex[3] / 1e3:+,.0f}k")
    for a_ in (20, 60):
        rows = defaultdict(list)
        for i, r in enumerate(R):
            s_ = r.get("snap%d" % a_)
            if s_:
                rows[self._bP(s_[0])].append((i, r, s_))
        out = []
        for b in sorted(rows):
            L_ = rows[b]
            rem = [r["pnl"] - s_[3] for (_, r, s_) in L_]
            out.append(f"profit {PN[b]}: n {len(L_)} reach130 {np.mean([r['dur'] >= 130 for (_, r, _) in L_]):.2f} "
                       f"top5% {np.mean([i in top5 for (i, _, _) in L_]):.2f} remaining P&L {sum(rem) / 1e3:+,.0f}k "
                       f"mean {np.mean(rem) / 1e3:+,.1f}k win-from-here {np.mean([x_ > 0 for x_ in rem]):.2f}")
        st("L8 transition at age %d" % a_, " | ".join(out))
        rows2 = defaultdict(list)
        for i, r in enumerate(R):
            s_ = r.get("snap%d" % a_)
            if s_ and s_[0] >= 1:
                rows2[(s_[5], s_[4])].append((i, r, s_))
        out = []
        for kk in sorted(rows2):
            L_ = rows2[kk]
            rem = [r["pnl"] - s_[3] for (_, r, s_) in L_]
            out.append(f"had1vol corr {kk[0]} recovered {kk[1]}: n {len(L_)} reach130 {np.mean([r['dur'] >= 130 for (_, r, _) in L_]):.2f} "
                       f"remaining {sum(rem) / 1e3:+,.0f}k")
        st("L8b recovery at age %d (profit>=1)" % a_, " | ".join(out))
    cls = lambda r: ("osc" if (r["flipped"] and r["dur"] < 21) else
                     ("failed" if (r["mfe"] < math.sqrt(21) and r["pnl"] <= 0) else "other"))
    out = []
    for lv in (0.25, 0.5, 1.0):
        reach = [i for i, r in enumerate(R) if r.get("mf10", -9.0) >= lv]
        no = [i for i in range(len(R)) if i not in set(reach)]
        rs = set(reach)
        fs = [i for i, r in enumerate(R) if cls(r) == "failed"]
        os_ = [i for i, r in enumerate(R) if cls(r) == "osc"]
        out.append(f"F>={lv}: reach n {len(reach)} P&L {pnl[reach].sum() / 1e3:+,.0f}k; not n {len(no)} P&L {pnl[no].sum() / 1e3:+,.0f}k; "
                   f"failed reach {np.mean([i in rs for i in fs]) if fs else float('nan'):.2f} osc reach "
                   f"{np.mean([i in rs for i in os_]) if os_ else float('nan'):.2f} top5% reach {np.mean([i in rs for i in top5]):.2f}")
    st("L9 confirmation within 10", " | ".join(out))
    st("L9c sizing grain", f"trades {self.cnt['L_trades']} of which within +/-1 contract both sides {self.cnt['L_zero_zone']}; "
       "contracts at |F|=1 median by market " + " ".join(f"{k}:{np.median(v):.1f}" for k, v in self.p1s.items() if v))
    st("L9b F at entry", f"|F0| median {np.median([abs(r['F0']) for r in R]):.2f} p90 {np.percentile([abs(r['F0']) for r in R], 90):.2f}")



def l2_report(self, st):
    def tst(d):
        vals = [v for _, v in sorted(d.items())]
        m_, t_, n_ = tstat(vals)
        h1 = [v for y, v in d.items() if y in HALF1]
        h2 = [v for y, v in d.items() if y in HALF2]
        return f"mean {m_:+.3f} t {t_:+.2f} yrs {n_} halves {np.mean(h1) if h1 else float('nan'):+.3f}/{np.mean(h2) if h2 else float('nan'):+.3f}"
    R = self.ep_rec
    pnl = np.array([r["pnl"] for r in R]) if R else np.zeros(0)
    top = set(np.argsort(-pnl)[:max(1, len(R) // 20)].tolist()) if R else set()
    if OUT in (1, 0):
        V = [r for r in self.vtr]
        cs2 = {tk: self._cost_side(tk, 2.0)[0] for tk in self.F}
        cs1 = {tk: self._cost_side(tk, 1.0)[0] for tk in self.F}
        def net(r, cs):
            return r["g"] - (2 + 2 * r["rolls"]) * cs[r["tk"]] / r["u"]
        base = [r for r in V if r["th"] == 0.0 and r["q"]]
        coh = set(r["oid"] for r in sorted(base, key=lambda r: -r["g"])[:max(1, len(base) // 20)])
        cg0 = sum(r["g"] for r in base if r["oid"] in coh)
        byy = {}
        for th in (0.0, 0.5, 1.0):
            A = [r for r in V if r["th"] == th]
            Q = [r for r in A if r["q"]]
            NQ = [r for r in A if not r["q"]]
            if not Q:
                continue
            n2 = np.array([net(r, cs2) for r in Q])
            n1 = np.array([net(r, cs1) for r in Q])
            ses = sum(r["n"] for r in Q)
            osc = [i for i, r in enumerate(Q) if r["n"] < 21]
            fail = [i for i, r in enumerate(Q) if r["n"] >= 21 and r["mfe"] < 1 and n2[i] <= 0]
            cq = [r for r in Q if r["oid"] in coh]
            st(f"M1 theta {th}", f"obs {len(A)} qualified {len(Q)} never {len(NQ)} (their move {np.mean([r['gs'] for r in NQ]) if NQ else 0:+.2f}); "
               f"sacrificed mean {np.mean([r['sac'] for r in Q]):+.3f}; gross mean {np.mean([r['g'] for r in Q]):+.3f} sum {sum(r['g'] for r in Q):+.0f}; "
               f"net2t sum {n2.sum():+.0f} mean {n2.mean():+.3f} net1t sum {n1.sum():+.0f}; cost sum {sum(r['g'] for r in Q) - n2.sum():.0f}; "
               f"sessions {ses} net per session {n2.sum() / max(ses, 1):+.4f}; win {np.mean(n2 > 0):.2f}; osc n {len(osc)} net {n2[osc].sum() if osc else 0:+.0f}; "
               f"failed n {len(fail)} net {n2[fail].sum() if fail else 0:+.0f}; rest net {n2.sum() - (n2[osc].sum() if osc else 0) - (n2[fail].sum() if fail else 0):+.0f}; "
               f"cohort qualified {len(cq)}/{len(coh)} gross kept {sum(r['g'] for r in cq) / cg0 if cg0 else float('nan'):.2f}; "
               f"net excl cohort {sum(n2[i] for i, r in enumerate(Q) if r['oid'] not in coh):+.0f}")
            d = defaultdict(float)
            for i, r in enumerate(Q):
                d[r["y"]] += n2[i]
            byy[th] = d
        for th in (0.5, 1.0):
            if th in byy and 0.0 in byy:
                ys = sorted(set(byy[0.0]) | set(byy[th]))
                dd = {y: byy[th].get(y, 0.0) - byy[0.0].get(y, 0.0) for y in ys if 2010 <= y <= 2022}
                st(f"M1 yearly net theta {th} minus 0", tst(dd))
        if 0.0 in byy:
            st("M1 yearly net theta 0", " ".join(f"{y}:{v:+.0f}" for y, v in sorted(byy[0.0].items())))
    if OUT in (2, 0) and R:
        BN = ["0-5", "6-20", "21-60", "61-130", "131+"]
        def bands(r):
            ks = [r.get("k5"), r.get("k20"), r.get("k60"), r.get("k130")]
            cum = [k[0] if k else None for k in ks]
            cst = [k[1] if k else None for k in ks]
            out, outc, prev, prevc = [], [], 0.0, 0.0
            done = False
            for i in range(4):
                if done or cum[i] is None:
                    out.append(r["pnl"] - prev if not done else 0.0)
                    outc.append(r["costs"] - prevc if not done else 0.0)
                    done = True
                else:
                    out.append(cum[i] - prev)
                    outc.append(cst[i] - prevc)
                    prev, prevc = cum[i], cst[i]
            out.append(0.0 if done else r["pnl"] - prev)
            outc.append(0.0 if done else r["costs"] - prevc)
            return np.array(out), np.array(outc)
        lims = [(1, 5), (6, 20), (21, 60), (61, 130), (131, 10 ** 6)]
        tot = {g: [np.zeros(5), np.zeros(5), np.zeros(5), np.zeros(5)] for g in ("all", "cohort", "rest")}
        yb = defaultdict(lambda: np.zeros(5))
        for i, r in enumerate(R):
            b, bc = bands(r)
            alive = np.array([1.0 if r["dur"] >= lo else 0.0 for lo, _ in lims])
            ses = np.array([max(0, min(r["dur"], hi) - lo + 1) for lo, hi in lims], dtype=float)
            for g in ("all", "cohort" if i in top else "rest"):
                T = tot[g]
                T[0] += b
                T[1] += b + bc
                T[2] += alive
                T[3] += ses
            if i not in top:
                yb[r["year"]] += b
        for g in ("all", "cohort", "rest"):
            T = tot[g]
            st(f"M2 bands {g}", " | ".join(f"{BN[j]}: net {T[0][j] / 1e3:+,.0f}k gross {T[1][j] / 1e3:+,.0f}k alive {int(T[2][j])} "
                                           f"per-trade {T[0][j] / max(T[2][j], 1) / 1e3:+.1f}k per-session {T[0][j] / max(T[3][j], 1):+,.0f}" for j in range(5)))
        for j in (2, 3):
            st(f"M2 rest band {BN[j]} by year", tst({y: v[j] / CAPITAL for y, v in yb.items() if 2010 <= y <= 2022}))
        cs = {tk: self._cost_side(tk, 2.0)[1] for tk in self.F}
        act, c60, cf6 = 0.0, 0.0, 0.0
        parts = defaultdict(lambda: [0.0, 0.0, 0.0])
        yd = defaultdict(lambda: [0.0, 0.0])
        for i, r in enumerate(R):
            a_ = r["pnl"]
            k60 = r.get("k60")
            M = r.get("m60")
            q60 = abs(M["q"]) if M else 0.0
            cap = (k60[0] - q60 * cs[r["tk"]]) if (k60 and r["dur"] > 60) else a_
            fx = r.get("f60x")
            f6v = (fx[0] - fx[2] * cs[r["tk"]]) if fx else a_
            g = "cohort" if i in top else "rest"
            for gg in ("all", g):
                P_ = parts[gg]
                P_[0] += a_
                P_[1] += cap
                P_[2] += f6v
            yd[r["year"]][0] += a_ - cap
            yd[r["year"]][1] += a_ - f6v
        st("M3 exits", " | ".join(f"{g}: actual {v[0] / 1e3:+,.0f}k cap60 {v[1] / 1e3:+,.0f}k f60flip {v[2] / 1e3:+,.0f}k continuation value vs cap60 "
                                 f"{(v[0] - v[1]) / 1e3:+,.0f}k vs f60flip {(v[0] - v[2]) / 1e3:+,.0f}k" for g, v in parts.items()))
        st("M3 continuation vs cap60 by year", tst({y: v[0] / CAPITAL for y, v in yd.items() if 2010 <= y <= 2022}))
        st("M3 continuation vs f60flip by year", tst({y: v[1] / CAPITAL for y, v in yd.items() if 2010 <= y <= 2022}))
        M5 = self.m5a
        def cell(mat, pb, y, kind, j):
            v = M5.get((mat, pb, y, kind))
            if not v:
                return None, 0
            n_, s_ = (v[0], v[1]) if j == 21 else (v[2], v[3])
            return (s_ / n_ if n_ else None), n_
        for kind, j in (("all", 21), ("all", 63), ("spaced", 21)):
            cnt = defaultdict(int)
            sm_ = defaultdict(float)
            for (mat, pb, y, kd), v in M5.items():
                if kd != kind:
                    continue
                n_, s_ = (v[0], v[1]) if j == 21 else (v[2], v[3])
                cnt[(mat, pb)] += n_
                sm_[(mat, pb)] += s_
            did = {}
            for y in range(2010, 2023):
                vals = {}
                ok = True
                for mat in ("young", "estab"):
                    for pb in (0, 2):
                        m_, n_ = cell(mat, pb, y, kind, j)
                        if m_ is None or n_ < 10:
                            ok = False
                        vals[(mat, pb)] = m_
                if ok:
                    did[y] = (vals[("estab", 2)] - vals[("estab", 0)]) - (vals[("young", 2)] - vals[("young", 0)])
            lbl = ["<.5", ".5-1", "1-2", "2+"]
            st(f"M5 {kind} f{j}", " ".join(f"{mat}/{lbl[pb]}:{sm_[(mat, pb)] / max(cnt[(mat, pb)], 1):+.2f}({cnt[(mat, pb)]})"
                                          for mat in ("young", "estab") for pb in range(4) if cnt[(mat, pb)]) +
               " | DiD (estab deep-shallow) - (young deep-shallow) by year: " + (tst(did) if len(did) >= 4 else f"years {len(did)}"))
    if OUT in (3, 0) and R:
        groups = {"cur3+ (the 47 definition)": lambda M: M["cur"] >= 3, "U0 3+": lambda M: M["ent"] >= 3,
                  "U0 1-3": lambda M: 1 <= M["ent"] < 3, "U0 <1": lambda M: M["ent"] < 1}
        for gname, f in groups.items():
            S = [r for r in R if r.get("m60") and f(r["m60"])]
            if not S:
                continue
            act = sum((r["pnl"] - r["m60"]["a0"]) + (r["costs"] - r["m60"]["c0"]) for r in S)
            cst = sum(r["costs"] - r["m60"]["c0"] for r in S)
            cc = sum(r["m60"]["cc"] for r in S)
            cr = sum(r["m60"]["cr"] for r in S)
            cf = sum(r["m60"]["cf"] for r in S)
            post = sum(r["m60"]["post"] or 0.0 for r in S)
            st(f"M4 {gname}", f"n {len(S)}; from age 60 to exit: constant contracts {cc / 1e3:+,.0f}k; vol effect {(cr - cc) / 1e3:+,.0f}k; "
               f"portfolio effect {(cf - cr) / 1e3:+,.0f}k; forecast effect {(act - cf) / 1e3:+,.0f}k; actual gross {act / 1e3:+,.0f}k; "
               f"costs {cst / 1e3:,.0f}k; net {(act - cst) / 1e3:+,.0f}k; after exit 63s at age-60 contracts {post / 1e3:+,.0f}k; "
               f"median sessions 60 to exit {np.median([r['dur'] - 60 for r in S]):.0f}; mean contracts ratio exit/60 n/a")
        rows = []
        srt = sorted(range(len(R)), key=lambda i: -pnl[i])[:max(1, len(R) // 20)]
        for i in sorted(srt, key=lambda i: (R[i]["tk"], R[i]["dstart"] or datetime(2000, 1, 1).date())):
            r = R[i]
            if r.get("dstart") is None:
                continue
            w = self._window_pnl(r["tk"], r["dstart"], r["dend"])
            rows.append(f"{r['tk']},{r['dstart'].strftime('%y%m%d')},{r['dend'].strftime('%y%m%d')},{w / 1e3:.0f}")
        st("M9 cohort", ";".join(rows))
    if OUT in (4, 0):
        if BASE_COHORT:
            tw, bw = 0.0, 0.0
            for tk, d0, d1, b in BASE_COHORT:
                tw += self._window_pnl(tk, datetime.strptime(str(d0), "%y%m%d").date(), datetime.strptime(str(d1), "%y%m%d").date())
                bw += b * 1e3
            totp = sum(self.pnl_mkt.values())
            st("P cohort", f"retention {tw / bw if bw else float('nan'):.2f} (candidate {tw / 1e3:+,.0f}k vs base {bw / 1e3:+,.0f}k); "
               f"P&L outside cohort windows {(totp - tw) / 1e3:+,.0f}k; total {totp / 1e3:+,.0f}k")
        if R:
            cls = defaultdict(lambda: [0, 0.0])
            for r in R:
                k_ = ("osc" if (r["flipped"] and r["dur"] < 21) else ("failed" if (r["mfe"] < math.sqrt(21) and r["pnl"] <= 0) else "other"))
                cls[k_][0] += 1
                cls[k_][1] += r["pnl"]
            fees_, slip_ = sum(r["fees"] for r in R), sum(r["slip"] for r in R)
            st("P trades", f"episodes {len(R)} " + " ".join(f"{k}: {v[0]} {v[1] / 1e3:+,.0f}k" for k, v in sorted(cls.items())) +
               f"; costs fees {fees_ / 1e3:,.0f}k slip {slip_ / 1e3:,.0f}k; graduated {sum(1 for r in R if r.get('grad'))}; "
               f"median duration {np.median([r['dur'] for r in R]):.0f} p90 {np.percentile([r['dur'] for r in R], 90):.0f}")



def window_pnl(self, tk, d0, d1):
    H = self.pnl_hist.get(tk, [])
    lo = hi = None
    for d, v in H:
        if lo is None and d >= d0:
            lo = v
        if d <= d1:
            hi = v
    prev = None
    for d, v in H:
        if d < d0:
            prev = v
    if prev is not None:
        lo = prev
    return (hi - lo) if (lo is not None and hi is not None) else 0.0




# ============================== L3 PROTOCOL (frozen before any L3 output was seen, 28 Nov 2026) ==============================
# Q05 ENTRY QUALIFICATION (native, prospective, every market every session)
#   Observation state per market: sign of the combined forecast F. A new observation episode starts at every sign
#   change of F (F = 0 or no forecast changes nothing). It starts unqualified and becomes qualified at the first session
#   with s x F >= QTH (0.5); it stays qualified until the next sign change, whatever |F| does in between.
#   A position may OPEN (from flat, or as a reversal) only in the direction of a qualified observation episode. Until the
#   current episode qualifies the target is zero, so under original management a sign change of F closes the position
#   and the reversal waits for qualification (never-qualifying episodes simply stay flat and are counted).
#   Once open, original management sizes by F exactly as before; A2-D management governs established positions exactly
#   as in L2. After any mandatory exit, the L2 re-entry rule applies AND the new direction must be qualified.
# WEEKLY REBALANCING (established positions only, i.e. graduated and persistent until closed)
#   Discretionary size changes (same direction, non-zero target) are executed only at the first decision of each ISO
#   week. Daily, unchanged: trend invalidation (sign change, A2-D slow exit), mandatory exits, opening and closing,
#   notional-cap breaches (a position above the cap is cut at once), rolls and expiry handling. Young positions daily.
# A2-D ATTRIBUTION (A2-D runs): each session of an established position is classed S1 (F agrees, |F| >= floor: base
#   sizing), S2 (F agrees, |F| < floor: floor lifts size), S3 (F opposes, Fs supports: base would have exited or
#   reversed). Before the first S3 session of a trade is "pre-break", after it "post-break". Avoided premature exit =
#   all P&L after the break (split S3 / resumed S1-S2); floor share pre-break = S2 P&L x (1 - |F| / floor). Oscillation
#   and cost effects come from the run comparison (direction changes, fees and slippage). Winner retention uses fixed
#   base reference windows (market, entry date, exit date of the base top-5% trades), so merged episodes are not counted
#   twice: a candidate earns each window once, and P&L between two merged windows is counted in neither.
# INTERACTION INFERENCE: samples young trades at ages 3, 8, 13, 18 and established trades at graduation and every 10
#   sessions after. Forward 21 and 63 session market move in U0. Weighted least squares: f = a + b estab + pullback bin
#   dummies (0.5-1, 1-2, 2+) + estab x bins + controls (signed forecast s F, slow forecast s Fs, current/entry vol ratio,
#   open profit in U0, log age). Session weights (1) and episode weights (1 / samples in the episode). Standard errors
#   clustered by calendar month (absorbs overlapping windows within a month and cross-market dependence) and by year.


def l3_init(self):
    self.l3eid = 0
    self.l3p = defaultdict(list)
    self.l3s = []
    self.l3att = defaultdict(float)
    self.l3n = Counter()
    self.l3last = {}


def l3_trade(self, tk, x, c, n, fav, F):
    try:
        if "eid" not in x:
            self.l3eid += 1
            x["eid"] = self.l3eid
            x["nsmp"] = 0
        u0 = x["v"] * math.sqrt(21)
        if not u0 > 0:
            return
        age = n - x["n0"]
        prog, pb = fav / u0, (x["best"] - fav) / u0
        g = x.get("grad")
        take = (not g and age in (3, 8, 13, 18)) or (g and (age - g) % 10 == 0)
        if take and F is not None:
            vb = self.risk[tk].vb
            vr = (math.sqrt(vb) / self.mult[tk]) / x["v"] if (vb and vb > 0 and x["v"] > 0) else 1.0
            Fs = self.sigs.get(tk)
            pbin = 0 if pb < 0.5 else (1 if pb < 1 else (2 if pb < 2 else 3))
            feat = [1.0 if g else 0.0, pbin, x["s"] * F, x["s"] * (Fs or 0.0), vr, prog, math.log(max(age, 1))]
            mid = self.time.year * 12 + self.time.month
            x["nsmp"] += 1
            self.l3p[tk].append([0, x["s"], c, u0, feat, self.time.year, mid, x["eid"], None])
        if g and POLICY in ("A2D", "A2DS", "A3"):
            st_ = self.stc.get(tk)
            hs = self.held.get(tk)
            q = float(self.pos.get(hs, 0.0)) if hs is not None else 0.0
            pl = self.l3last.get(tk)
            if st_ is not None and pl is not None and q != 0:
                d = q * (c - pl) * self.mult[tk]
                if st_[0] == 3:
                    x["brk"] = True
                ph = "post" if x.get("brk") else "pre"
                self.l3att[(ph, st_[0])] += d
                self.l3n[(ph, st_[0])] += 1
                if ph == "pre" and st_[0] == 2 and st_[1] > 0:
                    self.l3att["floor_share_pre"] += d * (1.0 - st_[2] / st_[1])
    except Exception:
        self.errors.append("l3_trade " + traceback.format_exc()[-300:])


def l3_after(self, tk, c):
    rz_after(self, tk, c)
    if OUT == 7:
        ef_update(self, tk, c)
    try:
        self.l3last[tk] = c
        keep = []
        for p in self.l3p[tk]:
            p[0] += 1
            mv = p[1] * (c - p[2]) / p[3]
            if p[0] == 21:
                p[8] = mv
            if p[0] == 63:
                self.l3s.append((p[4], p[8], mv, p[5], p[6], p[7]))
                continue
            keep.append(p)
        self.l3p[tk] = keep
    except Exception:
        self.errors.append("l3_after " + traceback.format_exc()[-300:])


def _wls_cluster(X0, y, w, groups):
    keep = [0] + [j for j in range(1, X0.shape[1]) if np.std(X0[:, j]) > 1e-9]
    X = X0[:, keep]
    W = w[:, None]
    XtWX = X.T @ (X * W)
    try:
        inv = np.linalg.inv(XtWX)
    except Exception:
        inv = np.linalg.pinv(XtWX)
    b = inv @ (X.T @ (w * y))
    u = y - X @ b
    meat = np.zeros_like(XtWX)
    for g in np.unique(groups):
        m = groups == g
        s = (X[m] * (w[m] * u[m])[:, None]).sum(axis=0)
        meat += np.outer(s, s)
    G = len(np.unique(groups))
    k = X.shape[1]
    adj = G / max(G - 1, 1) * (len(y) - 1) / max(len(y) - k, 1)
    V = adj * inv @ meat @ inv
    bf = np.full(X0.shape[1], np.nan)
    sf = np.full(X0.shape[1], np.nan)
    bf[keep] = b
    sf[keep] = np.sqrt(np.maximum(np.diag(V), 0))
    return bf, sf, G


def l3_report(self, st):
    rz_report(self, st)
    if OUT == 7:
        ef_report(self, st)
    try:
        tot = sum(self.pnl_mkt.values())
        R = self.ep_rec
        fees_, slip_ = (sum(r["fees"] for r in R), sum(r["slip"] for r in R)) if R else (0.0, 0.0)
        dirchg = sum(1 for r in R if r.get("flipped"))
        st("L3 run", f"POLICY {POLICY} ENTRY {ENTRY} REBAL {REBAL}; net {tot / 1e3:+,.0f}k gross {(tot + fees_ + slip_) / 1e3:+,.0f}k "
           f"fees {fees_ / 1e3:,.0f}k slip {slip_ / 1e3:,.0f}k; episodes {len(R)}; reversals within 5 sessions {dirchg}; "
           f"obs episodes {self.cnt['Q_obs']} qualified {self.cnt['Q_qualified']} entry-waits {self.cnt['Q_wait']}; "
           f"weekly skips {self.cnt['W_skip']} contracts not traded {self.cnt['W_skip_contracts']:,.0f}; contracts traded {sum(self.ctr.values()):,.0f}")
        if self.l3n:
            A = self.l3att
            st("L3 A2D attribution", " ".join(f"{ph}/S{s_}: {A[(ph, s_)] / 1e3:+,.0f}k ({self.l3n[(ph, s_)]})" for ph in ("pre", "post") for s_ in (1, 2, 3)) +
               f"; floor share pre-break {A['floor_share_pre'] / 1e3:+,.0f}k; avoided premature exit (all post-break) "
               f"{sum(A[('post', s_)] for s_ in (1, 2, 3)) / 1e3:+,.0f}k")
        S = [s for s in self.l3s if s[1] is not None]
        if len(S) > 50:
            for hz, yi in (("f63", 2), ("f21", 1)):
                F_ = np.array([s[0] for s in S], dtype=float)
                y = np.array([s[yi] for s in S], dtype=float)
                est = F_[:, 0]
                pbin = F_[:, 1].astype(int)
                d1, d2, d3 = (pbin == 1) * 1.0, (pbin == 2) * 1.0, (pbin == 3) * 1.0
                X = np.column_stack([np.ones(len(y)), est, d1, d2, d3, est * d1, est * d2, est * d3, F_[:, 2], F_[:, 3], F_[:, 4], F_[:, 5], F_[:, 6]])
                eid = np.array([s[5] for s in S])
                cnts = Counter(eid.tolist())
                for wn, w in (("session", np.ones(len(y))), ("episode", np.array([1.0 / cnts[e] for e in eid]))):
                    for cn, grp in (("month", np.array([s[4] for s in S])), ("year", np.array([s[3] for s in S]))):
                        b, se, G = _wls_cluster(X, y, w, grp)
                        st(f"L3 interaction {hz} {wn} {cn}", f"n {len(y)} clusters {G}; estab x pb1-2 {b[6]:+.3f} (t {b[6] / se[6] if se[6] > 0 else float('nan'):+.2f}); "
                           f"estab x pb2+ {b[7]:+.3f} (t {b[7] / se[7] if se[7] > 0 else float('nan'):+.2f}); pb1-2 young {b[3]:+.3f} (t {b[3] / se[3] if se[3] > 0 else float('nan'):+.2f}); "
                           f"estab {b[1]:+.3f}; sF {b[8]:+.3f} sFs {b[9]:+.3f} volratio {b[10]:+.3f} prog {b[11]:+.3f} logage {b[12]:+.3f}")
                raw = {}
                for g in (0, 1):
                    for pbv in (0, 2):
                        m = (est == g) & (pbin == pbv)
                        raw[(g, pbv)] = (float(y[m].mean()) if m.any() else float("nan"), int(m.sum()))
                st(f"L3 raw cells {hz}", " ".join(f"{'estab' if g else 'young'}/pb{('<.5', '', '1-2')[pbv]}: {raw[(g, pbv)][0]:+.3f} ({raw[(g, pbv)][1]})" for g in (0, 1) for pbv in (0, 2)) +
                   f"; raw DiD {(raw[(1, 2)][0] - raw[(1, 0)][0]) - (raw[(0, 2)][0] - raw[(0, 0)][0]):+.3f}")
        M = [r["m60"] for r in R if r.get("m60")]
        if M:
            c3 = sum(1 for m in M if m["cur"] >= 3)
            e3 = sum(1 for m in M if m["ent"] >= 3)
            b3 = sum(1 for m in M if m["cur"] >= 3 and m["ent"] >= 3)
            vr = [m["ent"] / m["cur"] for m in M if m["cur"] > 0.5]
            st("L3 reconcile 47 vs 66", f"trades open at 60 with a position {len(M)}; current-vol 3+ {c3}; entry-vol 3+ {e3}; both {b3}; "
               f"entry-vol only {e3 - b3}; current-vol only {c3 - b3}; median progress ratio entry/current units {np.median(vr) if vr else float('nan'):.2f}")
    except Exception:
        st("Z l3 error", traceback.format_exc()[-400:])



# ============================== R1 MEASUREMENT (CTA-RESIZE-001, CTA-WEEKLY-RISK-001) ==============================
# Measurement only unless GUARD / REBAL_DOW / COST_MULT / ROLL_MULT are set (registered settings). See the protocols in
# experiments/CTA-RESIZE-001 and experiments/CTA-WEEKLY-RISK-001.
RZ_H = (1, 3, 5, 10, 21)


def _rz_init(self):
    if getattr(self, "rz_ok", False):
        return
    self.rz_ok = True
    self.rzs, self.rzlast, self.rzpend, self.rzP, self.rzS = {}, {}, {}, defaultdict(list), []
    self.rzg, self.rzlastc, self.rzgp, self.rzexp = {}, {}, defaultdict(float), [0.0, 0.0, 0]
    self.rzk = Counter()
    self.wr = defaultdict(list)


def rz_tgt(self, k, F, v, idm, tpv, a, capr, n):
    try:
        _rz_init(self)
        sd = math.sqrt(v)
        self.rzs[k] = dict(F=max(abs(F), 1e-9), sd=sd, idm=idm, tpv=tpv, a=a, capr=max(capr, 1e-9), n=n)
        self.rzg.pop(k, None)
        x = self.ep_x.get(k)
        if x is not None and x.get("grad"):
            P = self.px[k]
            sp = sd / self.mult[k]
            z5 = x["s"] * (P[-1] - P[-6]) / (sp * math.sqrt(5)) if len(P) > 6 and sp > 0 else 0.0
            rec = dict(tk=k, s=x["s"], p0=P[-1], sp=sp, y=self.time.year, z5=z5, ev=None, f={}, age=0)
            self.rzpend[k] = rec
            self.rzP[k].append(rec)
        else:
            self.rzpend.pop(k, None)
    except Exception:
        self.errors.append("rz_tgt " + traceback.format_exc()[-300:])


def rz_order(self, tk, cur, want):
    try:
        _rz_init(self)
        st = self.rzs.get(tk)
        if tk in self.force:
            kind = "forced exit"
        elif cur == 0:
            kind = "open"
        elif want == 0:
            kind = "close"
        elif np.sign(cur) != np.sign(want):
            kind = "reversal"
        elif self._is_estab(tk):
            kind = "resize established"
        else:
            kind = "resize young"
        self.rzk[kind] += 1
        prev = self.rzlast.get(tk)
        rec = self.rzpend.get(tk)
        if kind == "resize established" and st is not None and prev is not None and rec is not None:
            L = math.log
            comp = dict(forecast=L(st["F"] / prev["F"]), vol=L(prev["sd"] / st["sd"]), idm=L(st["idm"] / prev["idm"]),
                        capital=L(st["tpv"] / prev["tpv"]), alloc=L(st["a"] / prev["a"]), cap=L(st["capr"] / prev["capr"]))
            comp["rounding"] = L(max(abs(want), 1e-9) / max(abs(cur), 1e-9)) - sum(comp.values())
            org = max(comp, key=lambda c_: abs(comp[c_]))
            d = 1 if abs(want) > abs(cur) else -1
            rec["ev"] = dict(d=d, dq=abs(want - cur), org=org, comp=comp, m=self.mult[tk])
        if st is not None:
            self.rzlast[tk] = st
    except Exception:
        self.errors.append("rz_order " + traceback.format_exc()[-300:])


def rz_gap(self, tk, cur, want):
    try:
        _rz_init(self)
        st = self.rzs.get(tk)
        sd = st["sd"] if st else 0.0
        self.rzg[tk] = (cur - want, int(np.sign(cur)))
        self.rzexp[0] += abs(cur) * sd
        self.rzexp[1] += abs(want) * sd
        self.rzexp[2] += 1
    except Exception:
        self.errors.append("rz_gap " + traceback.format_exc()[-300:])


def rz_after(self, tk, c):
    try:
        _rz_init(self)
        g = self.rzg.get(tk)
        last = self.rzlastc.get(tk)
        if g is not None and last is not None:
            d = g[0] * self.mult[tk] * (c - last)
            self.rzgp["more" if g[0] * g[1] > 0 else "less"] += d
            self.rzgp["n_" + ("more" if g[0] * g[1] > 0 else "less")] += 1
        self.rzlastc[tk] = c
        keep = []
        for r in self.rzP[tk]:
            r["age"] += 1
            if r["age"] in RZ_H:
                r["f"][r["age"]] = r["s"] * (c - r["p0"]) / r["sp"] if r["sp"] > 0 else 0.0
            if r["age"] >= RZ_H[-1]:
                self.rzS.append(r)
                continue
            keep.append(r)
        self.rzP[tk] = keep
    except Exception:
        self.errors.append("rz_after " + traceback.format_exc()[-300:])


def rz_guard(self, tgt):
    try:
        _rz_init(self)
        kc = getattr(self, "rzC", None)
        if kc is None:
            return
        keys, C = kc
        tpv = float(self.portfolio.total_portfolio_value)
        wh, wt, gross = [], [], 0.0
        for k in keys:
            st = self.rzs.get(k)
            sd = st["sd"] if st else 0.0
            hs = self.held.get(k)
            q = float(self.portfolio[hs].quantity) if hs is not None else 0.0
            wh.append(q * sd)
            wt.append(float(round(tgt.get(k, 0.0))) * sd)
            if hs is not None and q != 0:
                gross += abs(q) * abs(float(self.securities[hs].price)) * self.mult[k]
        wh, wt = np.array(wh), np.array(wt)
        if len(wh) == 0 or C is None or C.shape[0] != len(wh):
            return
        vh = math.sqrt(max(float(wh @ C @ wh), 0.0))
        vt = math.sqrt(max(float(wt @ C @ wt), 0.0))
        if tpv > 0:
            self.wr["exante"].append(vh / tpv * math.sqrt(252.0))
            self.wr["exante_tgt"].append(vt / tpv * math.sqrt(252.0))
            self.wr["margin"].append(float(self.portfolio.total_margin_used) / tpv)
            self.wr["gross"].append(gross / tpv)
            if vh > 0:
                sh = wh * (C @ wh) / (vh * vh)
                self.wr["top_share"].append(float(np.max(sh)))
        if GUARD and REBAL == "WEEKLY" and not self.rebal_day and vt > 0 and vh > 1.10 * vt:
            self.rebal_day = True
            self.cnt["G_trig"] += 1
    except Exception:
        self.errors.append("rz_guard " + traceback.format_exc()[-300:])


def rz_report(self, st):
    try:
        _rz_init(self)
        def tst(d):
            vals = [v for _, v in sorted(d.items()) if 2010 <= _ <= 2022]
            m_, t_, n_ = tstat(vals)
            return f"mean {m_:+.3f} t {t_:+.2f} yrs {n_}"
        st("RZ orders", " ".join(f"{k}: {v}" for k, v in sorted(self.rzk.items())) +
           f"; weekly skips {self.cnt['W_skip']}; guard triggers {self.cnt['G_trig']}")
        S = [r for r in self.rzS if len(r["f"]) == len(RZ_H)]
        ev = [r for r in S if r["ev"] is not None]
        ctl = [r for r in S if r["ev"] is None]
        cs = {tk: self._cost_side(tk, 2.0)[1] for tk in self.F}
        if not ev:
            st("RZ events", f"none (samples {len(S)})")
        else:
            for dname, dv in (("increase", 1), ("decrease", -1)):
                E = [r for r in ev if r["ev"]["d"] == dv]
                if not E:
                    continue
                parts = []
                for h in RZ_H:
                    me = float(np.mean([r["f"][h] for r in E]))
                    mc = float(np.mean([r["f"][h] for r in ctl])) if ctl else float("nan")
                    parts.append(f"h{h} {me:+.3f} (ctl {mc:+.3f})")
                st(f"RZ {dname}", f"n {len(E)}: directional move in daily sigma " + " ".join(parts))
                for h in (5, 21):
                    idx = {}
                    for c in ctl:
                        idx.setdefault((c["tk"], c["y"]), []).append((c["z5"], c["f"][h]))
                    pre = {}
                    for kk_, L_ in idx.items():
                        L_.sort()
                        z_ = np.array([u for u, _ in L_])
                        cs_ = np.concatenate([[0.0], np.cumsum([w for _, w in L_])])
                        pre[kk_] = (z_, cs_)
                    byy = defaultdict(list)
                    for r in E:
                        p_ = pre.get((r["tk"], r["y"]))
                        if p_ is None:
                            continue
                        lo_ = int(np.searchsorted(p_[0], r["z5"] - 0.25, "left"))
                        hi_ = int(np.searchsorted(p_[0], r["z5"] + 0.25, "right"))
                        if hi_ > lo_:
                            byy[r["y"]].append(r["f"][h] - (p_[1][hi_] - p_[1][lo_]) / (hi_ - lo_))
                    st(f"RZ {dname} vs matched h{h}", tst({y: float(np.mean(v)) for y, v in byy.items()}) +
                       f"; matched events {sum(len(v) for v in byy.values())} of {len(E)}")
            orgs = sorted(set(r["ev"]["org"] for r in ev))
            out = []
            for o in orgs:
                E = [r for r in ev if r["ev"]["org"] == o]
                val = {h: sum(r["ev"]["d"] * r["ev"]["dq"] * r["ev"]["m"] * r["f"][h] * r["sp"] for r in E) for h in (1, 5, 21)}
                cost = sum(r["ev"]["dq"] * cs[r["tk"]] for r in E)
                tim = {h: float(np.mean([r["ev"]["d"] * r["f"][h] for r in E])) for h in (5, 21)}
                out.append(f"{o}: n {len(E)} inc {sum(1 for r in E if r['ev']['d'] > 0)} timing h5 {tim[5]:+.3f} h21 {tim[21]:+.3f}; "
                           f"value vs keeping h1 {val[1] / 1e3:+,.0f}k h5 {val[5] / 1e3:+,.0f}k h21 {val[21] / 1e3:+,.0f}k cost {cost / 1e3:,.0f}k")
            st("RZ by origin", " | ".join(out))
            sh = {c: float(np.mean([abs(r["ev"]["comp"][c]) for r in ev])) for c in ev[0]["ev"]["comp"]}
            tot = sum(sh.values()) or 1.0
            st("RZ component shares", " ".join(f"{c} {v / tot:.2f}" for c, v in sorted(sh.items(), key=lambda kv: -kv[1])))
            for h in (5, 21):
                byy = defaultdict(float)
                for r in ev:
                    byy[r["y"]] += r["ev"]["d"] * r["ev"]["dq"] * r["ev"]["m"] * r["f"][h] * r["sp"] - r["ev"]["dq"] * cs[r["tk"]]
                st(f"RZ total change value h{h} by year (net of change cost, $)", tst(byy) + f"; total {sum(byy.values()) / 1e3:+,.0f}k")
        if self.rzexp[2]:
            st("RZ weekly gap", f"gap P&L weekly holds MORE than daily target {self.rzgp['more'] / 1e3:+,.0f}k ({int(self.rzgp['n_more'])}); "
               f"LESS {self.rzgp['less'] / 1e3:+,.0f}k ({int(self.rzgp['n_less'])}); held/daily-target risk on skip decisions "
               f"{self.rzexp[0] / max(self.rzexp[1], 1e-9):.3f}")
        W = self.wr
        if W["exante"]:
            E = np.array([v for _, v in self.eq])
            r = E[1:] / E[:-1] - 1
            q = lambda a, p: float(np.percentile(a, p))
            r5 = np.array([np.prod(1 + r[i:i + 5]) - 1 for i in range(0, len(r) - 5)])
            r21 = np.array([np.prod(1 + r[i:i + 21]) - 1 for i in range(0, len(r) - 21)])
            cv = lambda a, p: float(np.mean(np.sort(a)[:max(1, int(len(a) * p))]))
            st("WR risk", f"realised vol {100 * r.std() * math.sqrt(252):.2f}%; ex-ante held mean {100 * np.mean(W['exante']):.2f}% p95 "
               f"{100 * q(W['exante'], 95):.2f}% (daily-target ex-ante mean {100 * np.mean(W['exante_tgt']):.2f}%); worst day "
               f"{100 * r.min():.2f}% 5d {100 * r5.min():.2f}% 21d {100 * r21.min():.2f}%; CVaR1 {100 * cv(r, 0.01):.2f}% CVaR5 "
               f"{100 * cv(r, 0.05):.2f}%; margin/equity mean {100 * np.mean(W['margin']):.1f}% max {100 * np.max(W['margin']):.1f}%; "
               f"gross/equity mean {np.mean(W['gross']):.2f} max {np.max(W['gross']):.2f}; top market risk share mean "
               f"{np.mean(W['top_share']) if W['top_share'] else float('nan'):.2f}; contracts traded {sum(self.ctr.values()):,.0f}; "
               f"guard triggers {self.cnt['G_trig']}")
    except Exception:
        st("Z rz error", traceback.format_exc()[-400:])



# ============================== R2 CTA-ENTRY-FORM-001 STAGE 1 (EXPLORATORY measurement, no trading effect) ==============
# Records each market's DATAFIX price series, daily price sigma and forecasts; every opportunity definition is computed at
# the end from those arrays using only data up to each session. Discovery markets and dates only (END = 2022-12-31).
EF_H = (21, 63, 130, 260)


def ef_update(self, tk, c):
    try:
        if not hasattr(self, "efd"):
            self.efd = defaultdict(lambda: dict(c=[], sp=[], F=[], y=[]))
        vb = self.risk[tk].vb
        D = self.efd[tk]
        D["c"].append(c)
        D["sp"].append(math.sqrt(vb) / self.mult[tk] if vb and vb > 0 else float("nan"))
        F = self.sig.get(tk)
        D["F"].append(F if F is not None else float("nan"))
        D["y"].append(self.time.year)
    except Exception:
        self.errors.append("ef_update " + traceback.format_exc()[-300:])


def _ef_events(c, sp):
    n = len(c)
    out = {k: [] for k in ("E1 breakout60", "E2 emerging TSMOM60", "E3 EMA16x64", "E4 recovery in trend")}
    e16 = e64 = None
    a16, a64 = 2.0 / 17.0, 2.0 / 65.0
    prev_d3 = 0
    last2 = 0
    last1 = 0
    tdir, ext, retr = 0, None, False
    for i in range(n):
        e16 = c[i] if e16 is None else e16 + a16 * (c[i] - e16)
        e64 = c[i] if e64 is None else e64 + a64 * (c[i] - e64)
        if i < 261 or not np.isfinite(sp[i]) or sp[i] <= 0:
            continue
        hi60, lo60 = max(c[i - 60:i]), min(c[i - 60:i])
        if c[i] > hi60 and last1 != 1:
            last1 = 1
            out["E1 breakout60"].append((i, 1))
        elif c[i] < lo60 and last1 != -1:
            last1 = -1
            out["E1 breakout60"].append((i, -1))
        f60 = (c[i] - c[i - 60]) / (sp[i] * math.sqrt(60))
        if abs(f60) >= 1 and int(np.sign(f60)) != last2:
            last2 = int(np.sign(f60))
            out["E2 emerging TSMOM60"].append((i, last2))
        d3 = int(np.sign(e16 - e64))
        if d3 != 0 and prev_d3 != 0 and d3 != prev_d3:
            out["E3 EMA16x64"].append((i, d3))
        if d3 != 0:
            prev_d3 = d3
        f130 = (c[i] - c[i - 130]) / (sp[i] * math.sqrt(130))
        f260 = (c[i] - c[i - 260]) / (sp[i] * math.sqrt(260))
        d = int(np.sign(f130)) if np.sign(f130) == np.sign(f260) else 0
        U = sp[i] * math.sqrt(21)
        if d != tdir:
            tdir, ext, retr = d, c[i], False
            continue
        if d == 0:
            continue
        if d * (c[i] - ext) > 0:
            ext = c[i]
        if d * (ext - c[i]) >= U:
            retr = True
        if retr and d * (c[i] - (max(c[i - 5:i]) if d > 0 else min(c[i - 5:i]))) > 0:
            out["E4 recovery in trend"].append((i, d))
            retr, ext = False, c[i]
    return out


def ef_report(self, st):
    try:
        if not hasattr(self, "efd"):
            st("EF none", "no data")
            return
        cs2 = {tk: self._cost_side(tk, 2.0)[0] for tk in self.F}
        def tst(d):
            vals = [v for _, v in sorted(d.items()) if 2010 <= _ <= 2022]
            m_, t_, n_ = tstat(vals)
            return f"{m_:+.3f} (t {t_:+.2f})"
        agg = defaultdict(lambda: defaultdict(list))
        yex = defaultdict(lambda: defaultdict(list))
        cls = defaultdict(lambda: defaultdict(list))
        mkyr = 0
        for tk, D in self.efd.items():
            c = np.array(D["c"], float)
            sp = np.array(D["sp"], float)
            F = np.array(D["F"], float)
            yr = np.array(D["y"])
            n = len(c)
            if n < 400:
                continue
            mkyr += len(set(yr[261:].tolist()))
            U = sp * math.sqrt(21)
            null = {}
            for h in EF_H:
                for y in set(yr.tolist()):
                    j = np.nonzero((yr == y) & (np.arange(n) >= 261) & (np.arange(n) + h < n) & np.isfinite(U) & (U > 0))[0]
                    if len(j):
                        null[(y, h)] = float(np.mean((c[j + h] - c[j]) / U[j]))
            ev = _ef_events(list(c), list(sp))
            e0 = []
            sF = np.sign(np.nan_to_num(F))
            for i in range(262, n):
                if sF[i] != 0 and sF[i - 1] != 0 and sF[i] != sF[i - 1] and np.isfinite(U[i]) and U[i] > 0:
                    e0.append((i, int(sF[i])))
            ev["E0 forecast sign change"] = e0
            e0set = {}
            for i, d in e0:
                e0set.setdefault(d, []).append(i)
            for name, L in ev.items():
                for i, d in L:
                    if not (np.isfinite(U[i]) and U[i] > 0):
                        continue
                    rec = agg[name]
                    rec["n"].append(1)
                    w = c[i + 1:min(i + 22, n)]
                    if len(w):
                        rec["mae21"].append(float(np.min(d * (w - c[i]) / U[i])))
                    w2 = c[i + 1:min(i + 261, n)]
                    if len(w2) == 260:
                        rec["mfe260"].append(float(np.max(d * (w2 - c[i]) / U[i])))
                    cost = 2 * cs2[tk] / U[i]
                    rec["cost"].append(cost)
                    near = any(abs(j - i) <= 10 for j in e0set.get(d, [])) if name != "E0 forecast sign change" else True
                    rec["overlapE0"].append(1.0 if near else 0.0)
                    for h in EF_H:
                        if i + h < n:
                            fw = float(d * (c[i + h] - c[i]) / U[i])
                            rec[f"f{h}"].append(fw)
                            nl = null.get((int(yr[i]), h))
                            if nl is not None:
                                ex = fw - d * nl
                                rec[f"x{h}"].append(ex)
                                yex[(name, h)][int(yr[i])].append(ex)
                                if h == 63:
                                    cls[name][GROUP_OF.get(tk, "?")].append(ex)
                            if h == 63:
                                rec["net63"].append(fw - cost)
        for name in sorted(agg):
            R = agg[name]
            m = lambda k: float(np.mean(R[k])) if R[k] else float("nan")
            st(f"EF {name}", f"n {len(R['n'])} per market-year {len(R['n']) / max(mkyr, 1):.1f}; initial adverse 21s mean {m('mae21'):+.2f} "
               f"p25 {np.percentile(R['mae21'], 25) if R['mae21'] else float('nan'):+.2f}; fwd 21/63/130/260 {m('f21'):+.3f}/{m('f63'):+.3f}/"
               f"{m('f130'):+.3f}/{m('f260'):+.3f}; excess vs null 63 {tst({y: float(np.mean(v)) for y, v in yex[(name, 63)].items()})} "
               f"130 {tst({y: float(np.mean(v)) for y, v in yex[(name, 130)].items()})} 260 {tst({y: float(np.mean(v)) for y, v in yex[(name, 260)].items()})}; "
               f"MFE260 median {np.median(R['mfe260']) if R['mfe260'] else float('nan'):.2f}; cost {m('cost'):.3f}; net63 {m('net63'):+.3f}; "
               f"overlap with forecast entry {m('overlapE0'):.2f}")
            st(f"EF {name} by class x63", " ".join(f"{g} {np.mean(v):+.2f}({len(v)})" for g, v in sorted(cls[name].items())))
    except Exception:
        st("Z ef error", traceback.format_exc()[-400:])
