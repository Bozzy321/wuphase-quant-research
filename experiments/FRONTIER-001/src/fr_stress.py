# FRONTIER-001 stress scenarios B1, B2, B4 (registration section 1) and summary metrics from the saved backtest logs
# (results/<arm>.txt, lines "C3 months| ..." and "FR ...| ..."). Usage: python3 fr_stress.py ARM [ARM ...]
import math, os, re, sys
import numpy as np

D = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(D, "..", "results")


def months(arm):
    t = open(os.path.join(RES, arm + ".txt"), encoding="utf-8").read()
    m = re.search(r"C3 months\| from (\d{4})-(\d{2}) month-end to month-end net %: ([-0-9. ]+)", t)
    y0, m0 = int(m.group(1)), int(m.group(2))
    r = np.array([float(x) for x in m.group(3).split()]) / 100.0
    lab = [(y0 + (m0 - 1 + i) // 12, (m0 - 1 + i) % 12 + 1) for i in range(len(r))]
    return r, lab


def mdd(path):
    w = np.cumprod(1 + path, axis=-1)
    w = np.concatenate([np.ones(w.shape[:-1] + (1,)), w], axis=-1)
    return (w / np.maximum.accumulate(w, axis=-1) - 1).min(axis=-1), w[..., -1]


def boot(r, L, shock=False, n=10000, blk=12, seed=1):
    rng = np.random.default_rng(seed)
    nb = int(math.ceil(L / blk))
    st = rng.integers(0, len(r) - blk + 1, size=(n, nb))
    idx = (st[:, :, None] + np.arange(blk)[None, None, :]).reshape(n, -1)[:, :L]
    P = r[idx]
    if shock:
        mu = r.mean()
        w0 = rng.integers(0, max(1, L - 24 + 1), size=n)
        for i in range(n):
            s = slice(w0[i], w0[i] + 24)
            P[i, s] = mu + 2 * (P[i, s] - mu)
    P = np.maximum(P, -0.999)
    dd, end = mdd(P)
    cg = end ** (12.0 / L) - 1
    return dict(p50=float(np.mean(dd <= -0.5)), p30=float(np.mean(dd <= -0.3)), below=float(np.mean(end < 1)),
                cg5=100 * float(np.percentile(cg, 5)), cg50=100 * float(np.percentile(cg, 50)))


def replay(r, lab):
    w = np.concatenate([[1.0], np.cumprod(1 + r)])
    dd = w / np.maximum.accumulate(w) - 1
    it = int(np.argmin(dd))
    base = 1 + dd[it]
    y22 = np.array([x for x, l in zip(r, lab) if l[0] == 2022])
    out = {}
    for nm, p in (("2022", y22), ("2022rev", -y22)):
        path = base * np.cumprod(1 + p)
        out[nm] = 100 * (min(base, path.min()) - 1)
    out["maxdd"] = 100 * dd[it]
    return out


if __name__ == "__main__":
    print("arm | months | skew | B1 120m P(DD>=50) P(DD>=30) P(end<1) CAGR p5/p50 | B1 full P(DD>=50) | B2 120m P(DD>=50) "
          "P(DD>=30) CAGR p5 | B4 maxDD, then 2022 replay, reversed 2022")
    for arm in sys.argv[1:]:
        r, lab = months(arm)
        x = r - r.mean()
        sk = float((x ** 3).mean() / x.std() ** 3)
        b1, bf, b2 = boot(r, 120), boot(r, len(r)), boot(r, 120, shock=True)
        rp = replay(r, lab)
        print(f"{arm} | {len(r)} | {sk:+.2f} | {100 * b1['p50']:.1f}% {100 * b1['p30']:.1f}% {100 * b1['below']:.1f}% "
              f"{b1['cg5']:+.1f}/{b1['cg50']:+.1f} | {100 * bf['p50']:.1f}% | {100 * b2['p50']:.1f}% {100 * b2['p30']:.1f}% "
              f"{b2['cg5']:+.1f} | {rp['maxdd']:.1f}% {rp['2022']:.1f}% {rp['2022rev']:.1f}%")
