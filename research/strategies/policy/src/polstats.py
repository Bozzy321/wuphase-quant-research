# POLICY-001 reporting helpers (readable, no trading effect). Imported by main_pol.py and main_pre.py.
# eq rows: (date, equity, cumulative fees, cumulative modelled slippage). Gross adds back fees and modelled slippage.
import math
from datetime import date

PERIODS = [("2010-16", date(2010, 1, 1), date(2016, 12, 31)), ("2017-22", date(2017, 1, 1), date(2022, 12, 31)),
           ("2023-26", date(2023, 1, 1), date(2026, 12, 31))]


def _stats(rows, gross=False):
    if len(rows) < 3:
        return None
    v = [r[1] + (r[2] + r[3] if gross else 0.0) for r in rows]
    rets = [v[i] / v[i - 1] - 1.0 for i in range(1, len(v)) if v[i - 1] > 0]
    n = len(rets)
    days = (rows[-1][0] - rows[0][0]).days
    if n < 2 or days <= 0 or v[0] <= 0 or v[-1] <= 0:
        return None
    mu = sum(rets) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in rets) / (n - 1))
    cagr = (v[-1] / v[0]) ** (365.25 / days) - 1.0
    peak, mdd = v[0], 0.0
    for x in v:
        peak = max(peak, x)
        mdd = min(mdd, x / peak - 1.0)
    return dict(cagr=cagr, vol=sd * math.sqrt(252.0), sharpe=(mu / sd * math.sqrt(252.0)) if sd > 0 else 0.0, mdd=mdd,
                calmar=(cagr / abs(mdd)) if mdd < 0 else float("nan"), pnl=v[-1] - v[0], n=n)


def _worst(rows, k):
    v = [r[1] for r in rows]
    w, at = 0.0, None
    for i in range(k, len(v)):
        x = v[i] / v[i - k] - 1.0
        if x < w:
            w, at = x, rows[i][0]
    return w, at


def _fmt(s):
    if s is None:
        return "n/a"
    return (f"CAGR {100 * s['cagr']:+.2f}% vol {100 * s['vol']:.2f}% Sharpe {s['sharpe']:.2f} maxDD {100 * s['mdd']:.1f}% "
            f"Calmar {s['calmar']:.2f} P&L {s['pnl'] / 1e3:+,.0f}k")


def monthly(rows):
    out, last_m, last_v = [], None, (rows[0][1] if rows else None)
    for i, r in enumerate(rows):
        m = (r[0].year, r[0].month)
        nxt = rows[i + 1][0] if i + 1 < len(rows) else None
        if nxt is None or (nxt.year, nxt.month) != m:
            if last_v is not None:
                out.append((f"{m[0]}{m[1]:02d}", r[1] / last_v - 1.0))
            last_v = r[1]
        last_m = m
    return out


def report(eq, stats_from, contracts, orders, extra_lines=()):
    rows = [r for r in eq if r[0] >= stats_from]
    L = []
    if len(rows) < 3:
        return ["no rows"]
    yrs = (rows[-1][0] - rows[0][0]).days / 365.25
    L.append(f"P full net {_fmt(_stats(rows))}")
    L.append(f"P full gross {_fmt(_stats(rows, True))}")
    for name, a, b in PERIODS:
        rr = [r for r in rows if a <= r[0] <= b]
        if len(rr) > 2:
            L.append(f"P {name} net {_fmt(_stats(rr))} | gross {_fmt(_stats(rr, True))}")
    fees = rows[-1][2] - rows[0][2]
    slip = rows[-1][3] - rows[0][3]
    meq = sum(r[1] for r in rows) / len(rows)
    L.append(f"C costs fees {fees:,.0f} modelled slippage {slip:,.0f}; per year {100 * (fees + slip) / yrs / meq:.2f}% of mean "
             f"equity {meq:,.0f}; contracts {contracts:,.0f} ({contracts / yrs:,.0f}/yr); orders {orders:,} ({orders / yrs:,.0f}/yr)")
    w = [_worst(rows, k) for k in (1, 5, 21, 63)]
    L.append("T worst 1/5/21/63 sessions " + " ".join(f"{100 * x:.2f}% ({d})" for x, d in w))
    ms = monthly(rows)
    ms_sorted = sorted(ms, key=lambda x: x[1])[:5]
    L.append("T worst months " + " ".join(f"{k} {100 * v:+.2f}%" for k, v in ms_sorted))
    L.append(f"M from {ms[0][0] if ms else '-'} monthly net %: " + " ".join(f"{100 * v:.2f}" for k, v in ms))
    L.extend(extra_lines)
    return L
