# WuPhase SIMPLE-001 report module: complete-system statistics computed inside the backtest and written to the log.
# Definitions: experiments/SIMPLE-001/registration.md ("Reported").
import math
from datetime import date
import numpy as np

STATS_FROM = date(2010, 7, 1)
PERIODS = [("2010-16", date(2010, 7, 1), date(2016, 12, 31)), ("2017-22", date(2017, 1, 1), date(2022, 12, 31)),
           ("2023-26", date(2023, 1, 1), date(2026, 12, 31))]
SEED, NPATH, HOR, BLK = 20261201, 10000, 60, 12


def _core(E):
    E = np.asarray(E, dtype=float)
    r = E[1:] / E[:-1] - 1.0
    yrs = max(len(r) / 252.0, 1e-9)
    cagr = (E[-1] / E[0]) ** (1.0 / yrs) - 1.0
    vol = float(r.std() * math.sqrt(252)) if len(r) > 1 else float("nan")
    sh = float(r.mean() / r.std() * math.sqrt(252)) if len(r) > 1 and r.std() > 0 else float("nan")
    dd = E / np.maximum.accumulate(E) - 1.0
    return cagr, vol, sh, float(dd.min()), r, dd


def _dd_spells(E):
    E = np.asarray(E, dtype=float)
    pk = np.maximum.accumulate(E)
    dd = E / pk - 1.0
    i_tr = int(np.argmin(dd))
    i_pk = int(np.argmax(E[:i_tr + 1])) if i_tr > 0 else 0
    rec = next((j for j in range(i_tr, len(E)) if E[j] >= E[i_pk]), None)
    dur = (rec - i_pk) if rec is not None else (len(E) - 1 - i_pk)
    longest, cur = 0, 0
    for x in dd:
        cur = cur + 1 if x < 0 else 0
        longest = max(longest, cur)
    return i_pk, i_tr, rec, dur, longest


def _worst(E, n):
    E = np.asarray(E, dtype=float)
    if len(E) <= n:
        return float("nan")
    return float((E[n:] / E[:-n] - 1.0).min())


def _skew(x):
    x = np.asarray(x, dtype=float)
    if len(x) < 3 or x.std() == 0:
        return float("nan")
    m = x.mean()
    return float(np.mean((x - m) ** 3) / x.std() ** 3)


def monthly(D, E):
    out, last = [], None
    me = []
    for i, d in enumerate(D):
        if i + 1 == len(D) or (D[i + 1].year, D[i + 1].month) != (d.year, d.month):
            me.append((d, E[i]))
    prev = E[0]
    for d, v in me:
        out.append((d, v / prev - 1.0))
        prev = v
    return out


def bootstrap(mr):
    x = np.asarray(mr, dtype=float)
    n = len(x)
    rng = np.random.default_rng(SEED)
    nb = int(math.ceil(HOR / BLK))
    st = rng.integers(0, n, size=(NPATH, nb))
    idx = (st[:, :, None] + np.arange(BLK)[None, None, :]) % n
    idx = idx.reshape(NPATH, nb * BLK)[:, :HOR]
    R = x[idx]
    W = np.cumprod(1.0 + R, axis=1)
    W = np.concatenate([np.ones((NPATH, 1)), W], axis=1)
    dd = (W / np.maximum.accumulate(W, axis=1) - 1.0).min(axis=1)
    return float(np.mean(dd <= -0.5)), float(np.mean(W[:, -1] < 1.0)), float(np.median(W[:, -1])), float(np.percentile(dd, 5))


def trade_stats(pnl):
    p = np.asarray(pnl, dtype=float)
    if len(p) == 0:
        return dict(n=0)
    tot = p.sum()
    k = int(math.ceil(0.05 * len(p)))
    top = np.sort(p)[::-1][:k].sum()
    w, l = p[p > 0], p[p <= 0]
    return dict(n=len(p), tot=tot, top5=(top / tot if tot != 0 else float("nan")), win=len(w) / len(p),
                payoff=(w.mean() / abs(l.mean()) if len(w) and len(l) and l.mean() != 0 else float("nan")),
                best=float(p.max()), worst=float(p.min()))


def compute(D, E, pnl, costf, mr, longshort=None):
    """D dates, E equity (both from STATS_FROM), pnl per trade, costf summed cost fraction, mr margin ratios."""
    cagr, vol, sh, mdd, r, dd = _core(E)
    i_pk, i_tr, rec, dur, longest = _dd_spells(E)
    yrs = len(r) / 252.0
    M = monthly(D, E)
    mrv = [x for _, x in M]
    out = dict(cagr=cagr, vol=vol, sharpe=sh, calmar=(cagr / abs(mdd) if mdd < 0 else float("nan")), mdd=mdd,
               dd_peak=str(D[i_pk]), dd_trough=str(D[i_tr]), dd_rec=(str(D[rec]) if rec is not None else "none"),
               dd_dur=dur, uw=longest, w1=_worst(E, 252), w3=_worst(E, 756), w5=_worst(E, 1260), mskew=_skew(mrv),
               final=float(E[-1]), yrs=yrs, cost=costf / max(yrs, 1e-9),
               mr_mean=float(np.mean(mr)) if len(mr) else float("nan"), mr_max=float(np.max(mr)) if len(mr) else float("nan"))
    out.update({"t_" + k: v for k, v in trade_stats(pnl).items()})
    out["tpy"] = out.get("t_n", 0) / max(yrs, 1e-9)
    per = {}
    for nm, a, b in PERIODS:
        ix = [i for i, d in enumerate(D) if a <= d <= b]
        if len(ix) > 20:
            i0 = max(ix[0] - 1, 0)
            Es = E[i0:ix[-1] + 1]
            c_, v_, s_, m_, _, _ = _core(Es)
            per[nm] = (c_, v_, s_, m_)
    out["per"] = per
    out["boot"] = bootstrap(mrv)
    out["months"] = len(mrv)
    out["mret"] = mrv
    return out


def _f(x, k=2, pct=True):
    try:
        return f"{100 * x:.{k}f}" if pct else f"{x:.{k}f}"
    except Exception:
        return "nan"


def lines(arm, o):
    L = [f"S1A|{arm}|CAGR {_f(o['cagr'])}|vol {_f(o['vol'])}|Sharpe {_f(o['sharpe'], 3, False)}|Calmar {_f(o['calmar'], 3, False)}"
         f"|maxDD {_f(o['mdd'])}|peak {o['dd_peak']} trough {o['dd_trough']} rec {o['dd_rec']}|dd_dur {o['dd_dur']}|uw {o['uw']}"
         f"|final {o['final']:.0f}",
         f"S1B|{arm}|w1 {_f(o['w1'])}|w3 {_f(o['w3'])}|w5 {_f(o['w5'])}|mskew {_f(o['mskew'], 3, False)}|trades {o.get('t_n', 0)}"
         f"|tpy {o['tpy']:.1f}|top5 {_f(o.get('t_top5', float('nan')), 1)}|win {_f(o.get('t_win', float('nan')), 1)}"
         f"|payoff {_f(o.get('t_payoff', float('nan')), 2, False)}|cost {_f(o['cost'])}|margin {_f(o['mr_mean'], 1)} max {_f(o['mr_max'], 1)}",
         f"S1C|{arm}|" + "|".join(f"{k} {_f(v[0])} {_f(v[1])} {_f(v[2], 2, False)} {_f(v[3])}" for k, v in o["per"].items())
         + f"|P50 {_f(o['boot'][0], 2)}|Pbelow {_f(o['boot'][1], 2)}|medW {_f(o['boot'][2], 3, False)}|dd5pct {_f(o['boot'][3], 1)}"
         f"|months {o['months']}"]
    return L


def report(algo):
    D = [d for d, v in algo.eq if d >= STATS_FROM]
    E = np.array([v for d, v in algo.eq if d >= STATS_FROM], dtype=float)
    pnl = []
    lng, sht = 0.0, 0.0
    last = algo.eq[-1][0]
    for T in algo.trades:
        if T["d0"] >= last:
            continue
        p = algo.cash.get(T["id"], 0.0)
        if T["d1"] is None or T["d1"] >= last:
            try:
                p += T["side"] * T["n"] * float(algo.securities[T["sym"]].price) * algo._m(T["sym"])
            except Exception:
                pass
        pnl.append(p)
        if T["side"] > 0:
            lng += p
        else:
            sht += p
    o = compute(D, E, pnl, algo.costf, algo.mr)
    arm = algo_arm(algo)
    for s in lines(arm, o):
        algo.log(s)
    c = dict(algo.cnt)
    algo.log(f"S1D|{arm}|long {lng:.0f} short {sht:.0f}|fees {algo.fees:.0f} tick1 {algo.tick:.0f} capd {algo.capd:.0f}|open_end "
             f"{sum(1 for T in algo.trades if T['d1'] is None)}|errors {len(algo.errors)}")
    algo.log(f"S1E|{arm}|" + " ".join(f"{k}:{v}" for k, v in sorted(c.items())))
    algo.log(f"S1M|{arm}|" + ",".join(f"{100 * x:.2f}" for x in o["mret"]))
    if getattr(algo, "ce_sets", None):
        algo.log(f"S1S|{arm}|" + " ".join(algo.ce_sets))
    em = getattr(algo, "elig_m", None)
    if em:
        algo.log(f"S1U|{arm}|" + " ".join(f"{k}:{v}" for k, v in sorted(em.items())))
    algo.log(f"S1X|{arm}|" + " || ".join(algo.errors[:5])[:900])
    st = algo.set_runtime_statistic
    st("S1 arm", arm)
    st("S1 CAGR", _f(o["cagr"]))
    st("S1 Sharpe", _f(o["sharpe"], 3, False))
    st("S1 maxDD", _f(o["mdd"]))
    st("S1 vol", _f(o["vol"]))
    st("S1 P50", _f(o["boot"][0], 2))
    st("S1 errors", str(len(algo.errors)))
    return o


def algo_arm(algo):
    try:
        from s1cfg import ARM
        return ARM
    except Exception:
        return "?"
