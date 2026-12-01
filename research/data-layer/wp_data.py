# WuPhase research data layer (DI-001, 2026-12-01). QC data only; no Object Store; nothing leaves QC but result tables.
#
# One loader, load(tk), returns a clean daily signal series per market built from INDIVIDUAL QC contracts with the same
# roll rule the executable harnesses use (DATAFIX): hold the nearest contract whose month is in CYCLE[tk] until
# ROLL_BDAYS business days before its last trade date (financials, energy) or before first notice (ags, metals, rates:
# the business day before the contract month); every daily change (open, high, low, close) is measured inside one
# contract against that contract's own previous bar, so no roll ever enters a return. The series is the additive
# back-adjusted chain of those changes (ends at the last real close, so its last value is a real price), plus a
# multiplicative chain (close_r) for log-return work, plus a per-day defect mask.
#
# Returned dict (compatible with MOVES-001 MDAT and ENTRY-001 EDAT):
#   df: index = session date; columns open high low close (additive chain), close_r (ratio chain), lr (log return
#       inside one contract), dc (close change inside one contract), c_raw (held contract's own close), held (expiry),
#       roll (held changed today), gap (the held contract had no bar on the root's previous session, so today's change
#       spans more than one session; a day on which the held contract has no bar is absent), vol (held contract volume), volsh (held volume / all contracts of the root that
#       day), stale (volume 0 and close unchanged), qout (quote mid at the open outside the bar's traded range by more
#       than 1%), wide (quoted open spread above 1% of price), limit (inside a documented QC data limit window),
#       bad (stale or limit), oi and spr (NaN, kept for MDAT compatibility)
#   tick, mult (QC symbol properties), spec_mult (exchange specification), sym (canonical symbol)
# The pure part (build) is plain pandas and is unit tested locally (test_wp_data.py) on synthetic panels.
import numpy as np, pandas as pd

MK20 = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
MICROS = ["MES", "MNQ", "M2K", "M6E", "MJY", "M6B", "M6A", "MGC", "SIL", "MCL"]
EXTRA_FX = ["6C", "6S", "6M", "6N"]
GROUP = {**{t: "equity" for t in ("ES", "NQ", "RTY", "NKD", "MES", "MNQ", "M2K")},
         **{t: "rates" for t in ("ZT", "ZF", "ZN", "ZB")},
         **{t: "fx" for t in ("6E", "6J", "6B", "6A", "6C", "6S", "6M", "6N", "M6E", "MJY", "M6B", "M6A")},
         **{t: "metals" for t in ("GC", "SI", "HG", "MGC", "SIL")},
         **{t: "energy" for t in ("CL", "NG", "MCL")},
         **{t: "ags" for t in ("ZW", "ZC", "ZS")}}
PHYSICAL = {"ags", "metals", "rates"}
NEXT_MONTH = {"CL", "NG", "MCL"}
Q = (3, 6, 9, 12)
CYCLE = {t: Q for t in GROUP if GROUP[t] in ("equity", "rates", "fx")}
CYCLE.update({"GC": (2, 4, 6, 8, 10, 12), "MGC": (2, 4, 6, 8, 10, 12), "SI": (3, 5, 7, 9, 12), "SIL": (3, 5, 7, 9, 12),
              "HG": (3, 5, 7, 9, 12), "CL": tuple(range(1, 13)), "NG": tuple(range(1, 13)), "MCL": tuple(range(1, 13)),
              "ZW": (3, 5, 7, 9, 12), "ZC": (3, 5, 7, 9, 12), "ZS": (1, 3, 5, 7, 11)})
ROLL_BDAYS = 5
# Exchange specifications (CME Group contract specs) in QC's price units: QC quotes grains in USD per bushel (5,000 bushels,
# tick 0.0025 = 1/4 cent); Treasury ticks ZT 1/8, ZF 1/4, ZN 1/2 of 1/32, ZB 1/32. All 34 QC multipliers and ticks match.
SPEC = {"ES": (50, 0.25), "NQ": (20, 0.25), "RTY": (50, 0.1), "NKD": (5, 5.0), "ZT": (2000, 0.00390625),
        "ZF": (1000, 0.0078125), "ZN": (1000, 0.015625), "ZB": (1000, 0.03125), "6E": (125000, 0.00005),
        "6J": (12500000, 0.0000005), "6B": (62500, 0.0001), "6A": (100000, 0.00005), "6C": (100000, 0.00005),
        "6S": (125000, 0.00005), "6M": (500000, 0.00001), "6N": (100000, 0.00005), "GC": (100, 0.1),
        "SI": (5000, 0.005), "HG": (25000, 0.0005), "CL": (1000, 0.01), "NG": (10000, 0.001), "ZW": (5000, 0.0025),
        "ZC": (5000, 0.0025), "ZS": (5000, 0.0025), "MES": (5, 0.25), "MNQ": (2, 0.25), "M2K": (5, 0.1), "M6E": (12500, 0.0001),
        "MJY": (1250000, 0.000001), "M6B": (6250, 0.0001), "M6A": (10000, 0.0001), "MGC": (10, 0.1),
        "SIL": (1000, 0.005), "MCL": (100, 0.01)}
# Documented QC limits that no loader can repair (masked as limit = True inside the window).
LIMITS = {"GE": [("2023-06-16", "2100-01-01", "stale after the SOFR conversion; rows continue unchanged")],
          "MJY": [("2008-01-01", "2011-02-01", "first bars broken (zero and jumping prices, DI-001)")]}
QOUT_PCT, WIDE_PCT = 0.01, 0.01


def contract_month(tk, exp):
    exp = pd.Timestamp(exp)
    if tk in NEXT_MONTH:
        return (exp.year + exp.month // 12, exp.month % 12 + 1)
    return (exp.year, exp.month)


def roll_date(tk, exp):
    """Harness rule (main_c3.py _roll_date): the held contract is left on this date."""
    y, m = contract_month(tk, exp)
    if GROUP.get(tk) in PHYSICAL:
        first = np.datetime64(f"{y:04d}-{m:02d}-01")
        fnd = np.busday_offset(first, -1, roll="forward")
        return pd.Timestamp(np.busday_offset(fnd, -ROLL_BDAYS, roll="backward"))
    return pd.Timestamp(np.busday_offset(np.datetime64(pd.Timestamp(exp).date()), -ROLL_BDAYS, roll="backward"))


def build(P, tk, limits=None):
    """P: one row per (expiry, d) with columns expiry, d, open, high, low, close and optionally volume, askopen, bidopen.
    Returns the clean series DataFrame described at the top. Pure pandas."""
    P = P.copy()
    P["expiry"] = pd.to_datetime(P["expiry"]).dt.normalize(); P["d"] = pd.to_datetime(P["d"]).dt.normalize()
    for c in ("volume", "askopen", "bidopen"):
        if c not in P:
            P[c] = np.nan
    P = P.dropna(subset=["close"])
    P = P[P.close > 0]
    P = P.groupby(["expiry", "d"], as_index=False).last().sort_values(["expiry", "d"])
    P["pc"] = P.groupby("expiry")["close"].shift(1)
    P["pd"] = P.groupby("expiry")["d"].shift(1)
    totv = P.groupby("d")["volume"].sum(min_count=1)
    cyc = CYCLE[tk]
    exps = sorted(e for e in P.expiry.unique() if contract_month(tk, e)[1] in cyc)
    rd = {e: roll_date(tk, e) for e in exps}
    W = {e: g.set_index("d") for e, g in P[P.expiry.isin(exps)].groupby("expiry")}
    days = pd.DatetimeIndex(sorted(P.d.unique()))
    rows, held = [], None
    for d in days:
        tgt = None
        for e in exps:
            if rd[e] > d and e >= d:
                tgt = e
                break
        cand = []
        if tgt is not None:
            cand.append(tgt)
        if held is not None and held != tgt and held >= d:
            cand.append(held)
        use = None
        for e in cand:
            g = W[e]
            if d in g.index and np.isfinite(g.at[d, "pc"]):
                use = e
                break
        if use is None:
            continue
        r = W[use].loc[d]
        rows.append((d, use, r.open, r.high, r.low, r.close, r.pc, r["pd"], r.volume, r.askopen, r.bidopen))
        held = use
    R = pd.DataFrame(rows, columns=["d", "held", "o", "h", "l", "c", "pc", "pdate", "vol", "ao", "bo"]).set_index("d")
    if R.empty:
        return R
    R["dc"] = R.c - R.pc
    R["lr"] = np.log(R.c / R.pc)
    C = R.dc.cumsum(); C = C - C.iloc[-1] + R.c.iloc[-1]; Cp = C - R.dc
    Lr = R.lr.cumsum(); Cr = np.exp(Lr - Lr.iloc[-1]) * R.c.iloc[-1]
    out = pd.DataFrame(index=R.index)
    out["open"] = Cp + (R.o - R.pc); out["high"] = Cp + (R.h - R.pc); out["low"] = Cp + (R.l - R.pc); out["close"] = C
    out["high"] = np.maximum.reduce([out.high.values, out.open.values, out.close.values])
    out["low"] = np.minimum.reduce([out.low.values, out.open.values, out.close.values])
    out["close_r"] = Cr; out["lr"] = R.lr; out["dc"] = R.dc; out["c_raw"] = R.c; out["held"] = R.held
    out["roll"] = (R.held != R.held.shift(1)).values; out.iloc[0, out.columns.get_loc("roll")] = False
    prev_root = pd.Series(days, index=days).shift(1).reindex(R.index)     # previous session with any bar of the root
    out["gap"] = (R.pdate != prev_root).values & prev_root.notna().values
    out["vol"] = R.vol; out["volsh"] = R.vol / totv.reindex(R.index)
    out["stale"] = ((R.vol.fillna(0) <= 0) & (R.dc == 0)).values
    mid = (R.ao + R.bo) / 2
    okq = (R.ao > 0) & (R.bo > 0)
    out["qout"] = (okq & ((mid > R.h * (1 + QOUT_PCT)) | (mid < R.l * (1 - QOUT_PCT)))).values
    out["wide"] = (okq & ((R.ao - R.bo) > WIDE_PCT * R.c)).values
    lim = np.zeros(len(out), bool)
    for a, b, _ in (limits if limits is not None else LIMITS.get(tk, [])):
        lim |= (out.index >= pd.Timestamp(a)) & (out.index < pd.Timestamp(b))
    out["limit"] = lim
    out["bad"] = out.stale | out.limit
    out["oi"] = np.nan; out["spr"] = np.nan
    return out


# ---------------- QC-specific part (needs qb = QuantBook()) ----------------
def panel(tk, start=None, end=None, span=400, extra=None):
    """All listed contracts of tk with their own daily bars (yearly chunks keep memory small)."""
    from datetime import datetime, timedelta
    from AlgorithmImports import Resolution
    start = start or datetime(2008, 1, 1); end = end or datetime(2026, 11, 1)
    f = qb.add_future(tk, Resolution.DAILY)
    f.set_filter(timedelta(0), timedelta(span))
    parts = []
    y0 = start.year
    while y0 <= end.year:
        a = max(start, datetime(y0, 1, 1)); b = min(end, datetime(y0 + 1, 1, 1))
        if a < b:
            h = qb.future_history(f.symbol, a, b, Resolution.DAILY)
            df = h.data_frame if hasattr(h, "data_frame") else h
            if df is not None and len(df):
                x = df.reset_index()
                keep = [c for c in ("expiry", "time", "open", "high", "low", "close", "volume", "askopen", "bidopen", "askclose", "bidclose") if c in x.columns]
                x = x[keep]
                parts.append(x)
        y0 += 1
    X = pd.concat(parts, ignore_index=True)
    X["d"] = pd.to_datetime(X["time"]).dt.normalize(); X = X.drop(columns=["time"])
    X["expiry"] = pd.to_datetime(X["expiry"]).dt.normalize()
    num = [c for c in X.columns if c not in ("expiry", "d")]
    X[num] = X[num].astype(float)
    X = X.groupby(["expiry", "d"], as_index=False).last()
    sp = qb.securities[f.symbol].symbol_properties
    return X, f.symbol, float(sp.minimum_price_variation), float(sp.contract_multiplier)


def load(tk, start=None, end=None):
    P, sym, tick, mult = panel(tk, start, end)
    df = build(P, tk)
    return dict(df=df, tick=tick, mult=mult, spec_mult=SPEC.get(tk, (np.nan, np.nan))[0], sym=sym)


def mdat_view(D):
    """MOVES-001 / ENTRY-001 view: open high low close plus roll vol oi spr (and tend for ENTRY-001)."""
    df = D["df"][["open", "high", "low", "close", "roll", "vol", "oi", "spr"]].copy()
    df["tend"] = df.index
    return dict(df=df, tick=D["tick"], mult=D["mult"], sym=D.get("sym"))
