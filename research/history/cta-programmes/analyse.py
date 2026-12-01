# CTA programme comparison and compounding arithmetic (mandate 2026-12-01d, part A sections 1 and 4).
# Reads manager monthly net returns transcribed from public AutumnGold report pages (not committed, see section 0
# of research/history/cta-programmes.md; pass the folder as argv[1]), FRED TB3MS (committed), and CE-003 monthly net returns (repo).
# Reporting only: no parameter is fitted, every scaling constant is stated, hindsight scalings are labelled.
# Usage: python3 -I analyse.py /path/to/raw > output.txt
import math, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RAW = sys.argv[1]

# Months reported as exactly 0.00 that are trading gaps, not flat months (stated on the source pages or implied by
# the account history): Mulvaney Aug 2001 to Feb 2002 (managed account ended Jul 2001, fund began Mar 2002);
# EMC Nov to Dec 1986 (zero rows in an otherwise volatile year; treated as not trading).
GAPS = {"mulvaney": {200108, 200109, 200110, 200111, 200112, 200201, 200202}, "emc": {198611, 198612}}


def load_manager(name):
    out = []
    for line in open(os.path.join(RAW, name + ".txt")):
        f = line.split()
        if not f or not f[0].isdigit():
            continue
        y = int(f[0])
        for m, v in enumerate(f[1:13], 1):
            if v in ("–", "-", "—"):
                continue
            ym = y * 100 + m
            if ym in GAPS.get(name, ()):
                continue
            out.append((ym, float(v) / 100))
    return sorted(out)


def load_tb():
    tb = {}
    for p in (os.path.join(HERE, "tb3ms_1984_2009.txt"),
              os.path.join(ROOT, "experiments", "CE-003-structural-cta", "data", "tb3ms_2010_2026.txt")):
        for line in open(p):
            if line.startswith("#") or not line.strip():
                continue
            y, rest = line.split(":")
            for m, v in enumerate(rest.split(), 1):
                tb[int(y) * 100 + m] = float(v) / 100 / 12
    return tb


def load_ce(arm, fname):
    t = open(os.path.join(ROOT, "experiments", "CE-003-structural-cta", "results", fname)).read()
    vals = [float(x) / 100 for x in re.search(r"C3 months\|[^:]*: (.*)", t).group(1).split()]
    out, y, m = [], 2010, 7
    for v in vals:
        out.append((y * 100 + m, v))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


TB = load_tb()


def sd(x):
    mu = sum(x) / len(x)
    return (sum((v - mu) ** 2 for v in x) / (len(x) - 1)) ** 0.5


def moments(x):
    n, mu = len(x), sum(x) / len(x)
    m2 = sum((v - mu) ** 2 for v in x) / n
    m3 = sum((v - mu) ** 3 for v in x) / n
    m4 = sum((v - mu) ** 4 for v in x) / n
    return m3 / m2 ** 1.5, m4 / m2 ** 2 - 3


def ym_add(ym, k):
    y, m = divmod(ym, 100)
    t = y * 12 + m - 1 + k
    return (t // 12) * 100 + t % 12 + 1


def dd_stats(ym, r):
    e, pk, pk_i, best = 1.0, 1.0, -1, (0.0, None, None, None)
    longest, start = 0, None
    cur_peak_i = -1
    for i, v in enumerate(r):
        e *= 1 + v
        if e >= pk:
            if start is not None:
                longest = max(longest, i - start)
            pk, cur_peak_i, start = e, i, None
        else:
            if start is None:
                start = cur_peak_i + 1
            d = e / pk - 1
            if d < best[0]:
                best = (d, cur_peak_i, i, None)
    if start is not None:
        longest = max(longest, len(r) - start)
    d, p, t, _ = best
    rec = None
    if t is not None:
        e2 = 1.0
        lv = [1.0]
        for v in r:
            e2 *= 1 + v
            lv.append(e2)
        target = lv[p + 1]
        for j in range(t + 1, len(r)):
            if lv[j + 1] >= target:
                rec = j
                break
    pk_lab = ym[p] if p is not None and p >= 0 else "start"
    return d, pk_lab, (ym[t] if t is not None else None), (ym[rec] if rec is not None else "not yet"), \
        (t - p if t is not None else 0), (rec - t if rec is not None else None), longest


def worst_window(r, k):
    return min(math.prod(1 + v for v in r[i:i + k]) - 1 for i in range(len(r) - k + 1))


def summary(label, series, lo=None, hi=None, ex_series=None):
    s = [(a, b) for a, b in series if (lo is None or a >= lo) and (hi is None or a <= hi)]
    ym = [a for a, _ in s]
    r = [b for _, b in s]
    ex = [b - TB[a] for a, b in s] if ex_series is None else [b for a, b in s]
    n = len(r) / 12
    cagr = math.prod(1 + v for v in r) ** (1 / n) - 1
    cagr_ex = math.prod(1 + v for v in ex) ** (1 / n) - 1
    vol = sd(ex) * 12 ** 0.5
    mu = sum(ex) / len(ex) * 12
    sk, ku = moments(ex)
    q = [math.prod(1 + v for v in ex[i:i + 3]) - 1 for i in range(0, len(ex) - 2, 3)]
    skq, _ = moments(q)
    d, p, t, rec, fall, rlen, longest = dd_stats(ym, r)
    lg = sorted((math.log1p(v) for v in r), reverse=True)
    top = sum(lg[: max(1, round(0.05 * len(lg)))]) / sum(lg) if sum(lg) > 0 else float("nan")
    k = 0.10 / vol
    sc = [k * v for v in ex]
    sc_cagr = math.prod(1 + v for v in sc) ** (1 / n) - 1
    sd_sc = dd_stats(ym, sc)[0]
    print(f"{label} {ym[0]}-{ym[-1]} ({len(r)} m): CAGR total {100*cagr:+.2f}% | excess of bills: CAGR {100*cagr_ex:+.2f}%, "
          f"mean {100*mu:+.2f}%, vol {100*vol:.2f}%, Sharpe {mu/vol:.2f}, skew monthly {sk:+.2f} (quarterly {skq:+.2f}), "
          f"excess kurtosis {ku:.2f} | max DD (total, monthly) {100*d:.1f}% peak {p} trough {t} ({fall} m) recovered {rec} "
          f"({rlen} m after trough); longest underwater {longest} m; worst 12 m {100*worst_window(r,12):+.1f}%; "
          f"positive months {100*sum(v>0 for v in r)/len(r):.0f}%; best 5% of months = {100*top:.0f}% of log growth | "
          f"excess scaled x{k:.2f} to 10% vol: CAGR {100*sc_cagr:+.2f}%, max DD {100*sd_sc:.1f}%, "
          f"approx mu-sigma^2/2 {100*(k*mu-0.005):+.2f}%")
    return ex


def years(series, ys):
    out = []
    for y in ys:
        v = [b for a, b in series if a // 100 == y]
        out.append(f"{y} {100*(math.prod(1+x for x in v)-1):+.1f}%" if len(v) == 12 else f"{y} n/a")
    return ", ".join(out)


def apply_fees(series, mgmt, perf):
    """Forward simulation of a fee schedule on trading-only monthly returns: equity earns bills plus trading,
    management fee monthly, performance fee on new highs crystallised each December (high water mark).
    Returns monthly net excess-of-bills returns."""
    e, hwm, out = 1.0, 1.0, []
    for ym, v in series:
        tb = TB[ym]
        e1 = e * (1 + v + tb) - e * mgmt / 12
        if ym % 100 == 12 and e1 > hwm:
            e1 -= perf * (e1 - hwm)
            hwm = e1
        out.append((ym, e1 / e - 1 - tb))
        e = e1
    return out


def kelly(ex):
    mu = sum(ex) / len(ex)
    var = sd(ex) ** 2
    best = max((sum(math.log1p(f * v) for v in ex) / len(ex), f) for f in [i / 100 for i in range(1, 6001)]
               if all(1 + f * v > 0 for v in ex))
    return mu / var, best[1], best[0] * 12


def bootstrap(ex, target, years_, paths, block, mean_haircut, seed=20261201):
    """Circular block bootstrap of monthly excess returns scaled to target vol (whole-sample vol, hindsight)."""
    rnd = random.Random(seed)
    k = target / (sd(ex) * 12 ** 0.5)
    mu = sum(ex) / len(ex)
    x = [k * (v - mean_haircut * mu) for v in ex]
    n, T = len(x), years_ * 12
    cagr, dd25, dd50, neg = [], 0, 0, 0
    for _ in range(paths):
        e, pk, mdd, t = 1.0, 1.0, 0.0, 0
        while t < T:
            s = rnd.randrange(n)
            for j in range(block):
                if t >= T:
                    break
                e *= 1 + x[(s + j) % n]
                pk = max(pk, e)
                mdd = min(mdd, e / pk - 1)
                t += 1
            if e <= 0:
                break
        cagr.append(max(e, 1e-12) ** (1 / years_) - 1)
        dd25 += mdd <= -0.25
        dd50 += mdd <= -0.50
        neg += e < 1
    cagr.sort()
    return cagr[len(cagr) // 2], cagr[len(cagr) // 10], dd25 / paths, dd50 / paths, neg / paths


def main():
    M = {
        "DUNN WMA": load_manager("dunn_wma"),
        "Mulvaney": load_manager("mulvaney"),
        "EMC Classic": load_manager("emc"),
        "Eckhardt Evolution": load_manager("eckhardt"),
        "Man AHL Diversified plc DN USD": load_manager("ahl_div_dn_usd"),
    }
    CE = {"CE-M1-R0": load_ce("CE-M1-R0", "CE-M1-R0-313b96f6.txt"), "CE-M1-R1": load_ce("CE-M1-R1", "CE-M1-R1-07066909.txt")}

    print("== A. Whole published record (net of the manager's fees; total return includes interest on collateral)")
    for k, v in M.items():
        summary(k, v)
    print("\n== B. Key years (compounded from the monthly table)")
    for k, v in M.items():
        print(f"{k}: {years(v, (2008, 2010, 2014, 2020, 2022, 2023, 2024, 2025))}")
    print("\n== C. Common window 2010-07 to 2026-04 (CE-003 starts 2010-07; Eckhardt ends 2026-04)")
    for k in ("DUNN WMA", "Mulvaney", "EMC Classic", "Eckhardt Evolution"):
        summary(k, M[k], 201007, 202604)
    for k, v in CE.items():
        summary(k + " trading only, no fees", v, 201007, 202604, ex_series=True)
    fee = {}
    for k, v in CE.items():
        fee[k] = apply_fees(v, 0.02, 0.20)
        summary(k + " with 2/20 overlay", fee[k], 201007, 202604, ex_series=True)
    print("\n== D. Window 2016-01 to 2025-12 (Man AHL Diversified monthly data available)")
    for k in M:
        summary(k, M[k], 201601, 202512)
    for k, v in CE.items():
        summary(k + " trading only, no fees", v, 201601, 202512, ex_series=True)
        summary(k + " with 2/20 overlay", fee[k], 201601, 202512, ex_series=True)

    print("\n== E. Kelly arithmetic on monthly excess returns (normal approx mu/sigma^2 vs empirical max E[log(1+f r)])")
    rows = [(k + " whole record", [b - TB[a] for a, b in v]) for k, v in M.items()]
    rows += [(k + " 2010-07..2026-04", [b - TB[a] for a, b in v if 201007 <= a <= 202604]) for k, v in M.items()
             if k != "Man AHL Diversified plc DN USD"]
    rows += [(k + " trading only", [b for a, b in v]) for k, v in CE.items()]
    for lab, ex in rows:
        fn, fe, g = kelly(ex)
        vol = sd(ex) * 12 ** 0.5
        mu = sum(ex) / len(ex) * 12
        print(f"{lab}: Sharpe {mu/vol:.2f}, skew {moments(ex)[0]:+.2f}; Kelly multiple normal {fn:.2f}x "
              f"(vol {100*fn*vol:.0f}%), empirical {fe:.2f}x (vol {100*fe*vol:.0f}%, growth {100*g:+.1f}%/yr); "
              f"half Kelly vol {50*fe*vol:.0f}%")

    print("\n== F. Vol-target frontier illustration on CE-M1-R1 trading-only monthly returns (hindsight constant scaling;"
          " 16.3 years history; not the section 2 frontier test, which uses daily simulation with margin and costs)")
    ex = [b for a, b in CE["CE-M1-R1"]]
    mu, vol = sum(ex) / len(ex) * 12, sd(ex) * 12 ** 0.5
    sr = mu / vol
    print(f"history: mean {100*mu:.2f}% vol {100*vol:.2f}% Sharpe {sr:.2f}")
    for tgt in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
        k = tgt / vol
        sc = [k * v for v in ex]
        n = len(sc) / 12
        cg = math.prod(1 + v for v in sc) ** (1 / n) - 1
        ym = [a for a, _ in CE["CE-M1-R1"]]
        d = dd_stats(ym, sc)[0]
        w12 = worst_window(sc, 12)
        c = tgt / sr
        p50 = 0.5 ** (2 / c - 1)
        p70 = 0.7 ** (2 / c - 1)
        print(f"target {100*tgt:.0f}%: historic CAGR {100*cg:+.2f}% (GBM g = SR*sig - sig^2/2 = {100*(sr*tgt-tgt*tgt/2):+.2f}%),"
              f" max DD {100*d:.1f}%, worst 12 m {100*w12:+.1f}%; fraction of Kelly {c:.2f};"
              f" GBM P(ever below 70% of start) {100*p70:.2f}%, P(ever below 50%) {100*p50:.3f}%")
    print("block bootstrap (12-month blocks, 10-year paths, 20,000 paths, seed 20261201): median CAGR, 10th pct CAGR,"
          " P(max DD <= -25%), P(max DD <= -50%), P(10-year loss)")
    for hc, lab in ((0.0, "history mean"), (0.5, "mean halved (Sharpe about 0.32)")):
        for tgt in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
            med, p10, a, b, ng = bootstrap(ex, tgt, 10, 20000, 12, hc)
            print(f"{lab}, target {100*tgt:.0f}%: median {100*med:+.2f}%, p10 {100*p10:+.2f}%, DD25 {100*a:.1f}%,"
                  f" DD50 {100*b:.1f}%, loss {100*ng:.1f}%")


if __name__ == "__main__":
    main()
