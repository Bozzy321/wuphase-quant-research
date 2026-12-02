# POLICY-001 sleeve for the combined run with CE-M1-R1 (combined-registration.md). Imported by main_cmb.py, which is
# the CE-003 harness main_c3.py (ck 183590917) with five exact replacements (mk_cmb.py). The sleeve uses the CTA
# harness's own contract chain (tgt_sym, same DATAFIX roll rule as the standalone harness) and its own EWMA dollar
# volatility of that chain (61 sessions), sizes exactly as the standalone registration, and nets its contracts with the
# CTA's orders in the same contract (one order per contract per day where both trade).
import math
from collections import Counter
from datetime import date, timedelta

import fomc
from AlgorithmImports import USTreasuryYieldCurveRate, ECBYieldCurve, ECB, Resolution

POL_ARM = "PFD"
A_VOL, MIN_VOBS = 1.0 / 61.0, 60
PFD_SLEEVE_VOL, PFD_HOLD, DIV_VOL = 0.08, 50, 0.10
NOTIONAL_CAP, MARGIN_CAP = 2.0, 0.40
PMKTS = ["ZT", "ZF", "ZN"] if POL_ARM == "PFD" else ["6E"]


def init(a):
    a.pol_q = {tk: 0.0 for tk in PMKTS}        # sleeve contracts held (inside the account position of tk's contract)
    a.pol_d = {}                               # sleeve delta pending today
    a.pol_us, a.pol_ea = {}, {}
    a.pol_var, a.pol_nv, a.pol_last = {}, Counter(), {}
    a.pol_cnt = Counter()
    a.pol_ev = sorted(set(date.fromisoformat(d) for d in fomc.SCHEDULED + fomc.REPLACEMENT))
    a.pol_done, a.pol_sl, a.pol_tgt, a.pol_mo = set(), [], 0.0, None
    a.pol_ust = a.add_data(USTreasuryYieldCurveRate, "USTYCR", Resolution.DAILY).symbol
    a.pol_ecb = a.add_data(ECBYieldCurve, ECB.YieldCurves.AAA_SPOT, Resolution.DAILY).symbol if POL_ARM == "DIV" else None


def _y(a, data, sym, store):
    if sym is None or not data.contains_key(sym):
        return
    y = data[sym]
    for at in ("two_year", "twoyear", "year_2"):
        v = getattr(y, at, None)
        if v is not None:
            try:
                v = float(v)
            except Exception:
                continue
            if v == v and v != 0.0:
                store[y.time.date()] = v
                return


def data(a, d):
    try:
        _y(a, d, a.pol_ust, a.pol_us)
        _y(a, d, a.pol_ecb, a.pol_ea)
    except Exception:
        a.pol_cnt["data_err"] += 1


def _vol(a, tk, sym):
    # EWMA of daily dollar moves of the chain contract (moves measured inside one contract)
    try:
        p = float(a.securities[sym].price)
        m = float(a.securities[sym].symbol_properties.contract_multiplier)
    except Exception:
        return None
    old = a.pol_last.get(tk)
    if old is not None and old[0] == sym and p > 0 and old[1] > 0 and p != old[1]:
        r = (p - old[1]) * m
        v = a.pol_var.get(tk)
        a.pol_var[tk] = r * r if v is None else (1 - A_VOL) * v + A_VOL * r * r
        a.pol_nv[tk] += 1
    elif old is not None and old[0] == sym and p == old[1]:
        pass
    if p > 0:
        a.pol_last[tk] = (sym, p)
    v = a.pol_var.get(tk)
    return math.sqrt(v) if (v and a.pol_nv[tk] >= MIN_VOBS) else None


def _events(a, today):
    ds = sorted(a.pol_us)
    for e in a.pol_ev:
        if e in a.pol_done or e > today:
            continue
        after = [d for d in ds if d >= e]
        if not after:
            continue
        d1 = after[0]
        before = [d for d in ds if d < d1]
        a.pol_done.add(e)
        if not before or (d1 - e).days > 5:
            a.pol_cnt["ev_missing"] += 1
            continue
        dy = a.pol_us[d1] - a.pol_us[before[-1]]
        s = 0 if abs(dy) < 1e-9 else (-1 if dy > 0 else 1)
        if s:
            a.pol_sl.append(dict(s=s, age=0))
            a.pol_cnt["events"] += 1


def _div(a, today):
    first = date(today.year, today.month, 1)
    m1 = first - timedelta(days=1)
    m2 = date(m1.year, m1.month, 1) - timedelta(days=1)

    def gap(asof):
        du = [d for d in a.pol_us if d <= asof and (asof - d).days <= 7]
        de = [d for d in a.pol_ea if d <= asof and (asof - d).days <= 7]
        return (a.pol_us[max(du)] - a.pol_ea[max(de)]) if (du and de) else None
    g1, g2 = gap(m1), gap(m2)
    if g1 is None or g2 is None:
        return None
    dg = g1 - g2
    return 0 if abs(dg) < 1e-9 else (-1 if dg > 0 else 1)


def day(a, tgt_sym, tpv):
    """Called once per decision after the CTA targets; sets a.pol_d (sleeve contract deltas for today)."""
    a.pol_d = {}
    today = a.time.date()
    sd = {tk: (_vol(a, tk, tgt_sym[tk]) if tgt_sym.get(tk) is not None else None) for tk in PMKTS}
    want = {}
    if POL_ARM == "PFD":
        for x in a.pol_sl:
            x["age"] += 1
        a.pol_sl = [x for x in a.pol_sl if x["age"] < PFD_HOLD]
        _events(a, today)
        net = sum(x["s"] for x in a.pol_sl)
        for tk in PMKTS:
            want[tk] = net * PFD_SLEEVE_VOL / len(PMKTS) * tpv / math.sqrt(252.0) / sd[tk] if sd[tk] else 0.0
    else:
        mo = (today.year, today.month)
        if mo == a.pol_mo:
            return
        a.pol_mo = mo
        s = _div(a, today)
        want["6E"] = (s * DIV_VOL * tpv / math.sqrt(252.0) / sd["6E"]) if (s is not None and sd["6E"]) else 0.0
    f = 1.0
    try:
        mu = float(a.portfolio.total_margin_used)
        if tpv > 0 and mu > MARGIN_CAP * tpv:
            f = MARGIN_CAP * tpv / mu
            a.pol_cnt["margin_scale"] += 1
    except Exception:
        pass
    for tk in PMKTS:
        sym = tgt_sym.get(tk)
        if sym is None or not a._priced(sym):
            continue
        hs = a.held.get(tk)
        if hs is not None and hs != sym:
            continue
        pn = abs(float(a.securities[sym].price)) * a._m(sym)
        n = want.get(tk, 0.0) * f
        if pn > 0 and abs(n) * pn > NOTIONAL_CAP * tpv:
            n = math.copysign(NOTIONAL_CAP * tpv / pn, n)
            a.pol_cnt["notional_cap"] += 1
        w = float(round(n))
        cur = a.pol_q[tk]
        if w == cur:
            continue
        if POL_ARM == "DIV" or abs(n - cur) > max(0.10 * abs(n), 0.5) or (w > 0) != (cur > 0) or w == 0:
            a.pol_d[tk] = w - cur


def take(a, tk):
    """Sleeve delta to net into the CTA's order for tk today (and mark it done)."""
    d = a.pol_d.pop(tk, 0.0)
    if d:
        a.pol_q[tk] += d
        a.pol_cnt["netted_orders"] += 1
    return d


def rest(a, tgt_sym):
    """Orders for sleeve deltas the CTA did not trade today; keeps the harness's held map in step."""
    for tk, d in list(a.pol_d.items()):
        sym = tgt_sym.get(tk)
        if not d or sym is None:
            continue
        o = a.market_order(sym, d, tag=f"POL {tk}")
        try:
            a.order_ref[o.order_id] = float(a.securities[sym].price)
        except Exception:
            pass
        a.pol_q[tk] += d
        a.pol_cnt["own_orders"] += 1
    a.pol_d = {}
    for tk in PMKTS:
        sym = tgt_sym.get(tk)
        if sym is not None and float(a.portfolio[sym].quantity) != 0 and a.held.get(tk) is None:
            a.held[tk] = sym


def cta_cur(a, tk, q):
    """Account quantity minus the sleeve's contracts: the CTA's own position."""
    return q - a.pol_q.get(tk, 0.0) if tk in a.pol_q else q


def report(a):
    try:
        a.log("POL sleeve " + POL_ARM + " counts " + ", ".join(f"{k} {v}" for k, v in sorted(a.pol_cnt.items())))
    except Exception:
        pass
