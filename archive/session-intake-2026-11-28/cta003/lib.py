# WuPhase CTA-LIFE L2 report library (measurement output only, no trading effect)
import math
import traceback
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import numpy as np
from cfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT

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

_lc_report = _lib.lc_report

