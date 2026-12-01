# PROPX-002 core (registration.md committed before any outcome). Reuses MOVES-001 m_core.py unchanged (prep, ev_of,
# boot_ci, per_of, OUTS, PERS, MD0, MD1) and generalises only the PROPX state from one leader per follower to the
# registered list of (leader, follower, sign) pairs. The state per pair is exactly MOVES-001 S4: leader |z20| >= 1.5 on
# the union calendar (leader z20 forward filled, as cross()), follower own |z20| < 1, D = sign x sign(leader z20).
# Outcomes, matched controls (same follower, OFF days of that pair in t+6 .. t+252 with the same 12-month sign and
# volatility tercile, scored in D) and the month-block bootstrap are m_core's, unchanged. Pure numpy/pandas.
import numpy as np, pandas as pd, math
exec(open(globals().get("MCORE", "m_core.py")).read(), globals())

FAM = {"rates": -1, "fx": 1}
PAIRS = [("CL", "ZQ", "rates"), ("CL", "GE", "rates"), ("CL", "SR3", "rates"),
         ("BZ", "ZQ", "rates"), ("BZ", "GE", "rates"), ("BZ", "SR3", "rates"),
         ("RB", "ZQ", "rates"), ("RB", "GE", "rates"), ("RB", "SR3", "rates"),
         ("ZN", "6C", "fx"), ("ZN", "6S", "fx"), ("ZN", "6M", "fx"), ("ZN", "6N", "fx")]
P2MK = ["CL", "BZ", "RB", "ZN", "ZQ", "GE", "SR3", "6C", "6S", "6M", "6N"]
P2CLS = {"CL": "energy", "BZ": "energy", "RB": "energy", "ZN": "rates", "ZQ": "rates", "GE": "rates", "SR3": "rates",
         "6C": "fx", "6S": "fx", "6M": "fx", "6N": "fx"}
FXF = ["6C", "6S", "6M", "6N"]


def pname(p):
    return f"{p[0]}>{p[1]}"


def pstates(PRE, pairs=None):
    pairs = [p for p in (pairs or PAIRS) if p[0] in PRE and p[1] in PRE]
    mk = sorted(PRE)
    UD = pd.DatetimeIndex(sorted(set().union(*[set(PRE[t]["dates"]) for t in mk])))
    Z = {}
    for t in mk:
        z = pd.Series(np.nan, index=UD); z.loc[PRE[t]["dates"]] = PRE[t]["z20"]; Z[t] = z.ffill().values
    for t in mk:
        PRE[t].setdefault("dir", {})
    for lead, fol, fam in pairs:
        P = PRE[fol]; p = UD.get_indexer(P["dates"]); zl = Z[lead][p]
        on = (np.abs(zl) >= 1.5) & (np.abs(P["z20"]) < 1)
        P["st"][pname((lead, fol, fam))] = on
        P["dir"][pname((lead, fol, fam))] = np.where(on, FAM[fam] * np.sign(zl), 0.0)
    return pairs


def collect2(PRE, pairs):
    rec = []
    for lead, fol, fam in pairs:
        s = pname((lead, fol, fam)); P = PRE[fol]
        valid = P["valid"]; T12 = P["T12"]; V = P["V"]; dates = P["dates"]
        Y = {("PS", d): P["PS"][d] for d in (1, -1)}
        for d in (1, -1):
            Y[("PA", d)] = P["PA"]; Y[("F20", d)] = P["F"][(20, d)]; Y[("F60", d)] = P["F"][(60, d)]
        mon = pd.DatetimeIndex(dates).to_period("M").astype(str).values; per = per_of(dates)
        onm = P["st"][s].astype(bool); dr = P["dir"][s]
        on = onm & valid & (dr != 0)
        if on.sum() == 0:
            continue
        off = (~onm) & valid
        pref = {}
        for k1 in (1, -1):
            for k2 in (1, 2, 3):
                ix = np.flatnonzero(off & (T12 == k1) & (V == k2)); pp = {}
                for o in OUTS:
                    for d in (1, -1):
                        y = Y[(o, d)][ix]; f = np.isfinite(y)
                        pp[(o, d)] = (np.r_[0.0, np.cumsum(np.where(f, y, 0.0))], np.r_[0, np.cumsum(f)])
                pref[(k1, k2)] = (ix, pp)
        for i in np.flatnonzero(on):
            ix, pp = pref[(int(T12[i]), int(V[i]))]
            lo = np.searchsorted(ix, i + 6); hi = np.searchsorted(ix, i + 252, "right"); d = int(dr[i])
            r_ = [s, fam, lead, fol, i, dates[i], mon[i], per[i], d, int(T12[i])]
            for o in OUTS:
                a, c = pp[(o, d)]
                r_ += [Y[(o, d)][i], a[hi] - a[lo], c[hi] - c[lo]]
            rec.append(r_)
    cols = ["pair", "fam", "lead", "tk", "i", "date", "month", "per", "d", "T12"] + [f"{p}_{o}" for o in OUTS for p in ("e", "s", "n")]
    return pd.DataFrame(rec, columns=cols)


def groups(REC):
    G = [("POOLED", REC)] + [(f"fam:{k}", g) for k, g in REC.groupby("fam")] + [(k, g) for k, g in REC.groupby("pair")]
    return G


def ntrig(X):
    ds = np.array(sorted(set(X.date))); n = 0; last = None
    for d in ds:
        if last is None or np.busday_count(pd.Timestamp(last).date(), pd.Timestamp(d).date()) > 10:
            n += 1
        last = d
    return n


def summarise2(REC, ci=True, outs=("F20", "F60", "PS")):
    out = []
    for g, X in groups(REC):
        cells = [("all", X)] + [(p, X[X.per == p]) for p in PERS] + [("long", X[X.d > 0]), ("short", X[X.d < 0])]
        for cname, Y in cells:
            for o in outs:
                if len(Y) == 0:
                    out.append(dict(grp=g, cell=cname, out=o, n=0, ev=np.nan, ctl=np.nan, lo=np.nan, hi=np.nan, trig=0)); continue
                ev, n, c = ev_of(Y, o)
                lo, hi = boot_ci(Y, o) if ci else (np.nan, np.nan)
                out.append(dict(grp=g, cell=cname, out=o, n=n, ev=ev, ctl=c, lo=lo, hi=hi, trig=ntrig(Y) if o == "F20" else 0))
    return pd.DataFrame(out)
