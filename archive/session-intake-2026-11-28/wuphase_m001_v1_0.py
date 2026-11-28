# =============================================================================================================
# WUPHASE M-001  SHORT-TERM PRICE FORMATION AND CROSS-STOCK TREND DYNAMICS.  ONE FILE for QC Research, one cell.
#
# A market-dynamics investigation, not a trading system. It sends no orders, creates no project, starts no backtest and
# writes nothing to the ObjectStore. CYP is untouched. Every result is printed; everything stays in the notebook (M1).
#
#   A  trajectories: the broad US market (OBS-001 U_broad) every session 1998 to early 2005; weekly observation dates
#      March 1999 to December 2003; realised 63, 189 and 252 session paths after each date (delisted names included)
#   B  short-term composition of each stock's relative gain (what was known at the date): concentration in a few days,
#      overnight against intraday, earnings windows, runs, autocorrelation, variance ratio, volatility clustering,
#      pullbacks, new relative highs, acceleration, volume on up and down days
#   C  relationships: market and sector attribution (robust Kalman), the peer and idiosyncratic energy layers, peer
#      cohesion and decoupling, peer breadth, leadership, downside asymmetry, propagation of strength to peers
#   D  liquidity and pressure: abnormal volume, price impact, a close-location pressure proxy (proxies, not flows)
#   E  comparisons: stocks that looked alike at the same date (emerging, matched on momentum, volatility, size, beta,
#      distance from high and sector) whose later paths differed
#   F  findings: episode record, event-time profiles, conditional outcomes, matched differences, interactions,
#      propagation, decoupling and crowding, regime splits, representative trajectories, reversals and nulls
# Rules: retrospective labels (episodes, outcome classes) use the future only to describe what happened; no state at a
# date uses anything after that date's close. No relationship is fitted or optimised on the outcomes; tercile cut-offs
# are taken within each date's cross-section. Uncertainty from resampling whole months.
# =============================================================================================================

# %% [1] IMPORTS AND ENVIRONMENT
import builtins as _bi
import time as _time
_bi.print(f"WuPhase M-001: cell received, starting at {_time.strftime('%H:%M:%S')} (if this line does not appear, the cell "
          "never ran: check the kernel is alive and restart it)", flush=True)
# memory held by earlier WuPhase cells in this notebook (Build 1 arrays) is released first; nothing stored is touched
for _k in ("B1", "B1_DATA", "B1_TABLE_TXT", "OUT", "M1", "M1_OLD"):
    if _k in globals() and _k != "M1_DATA":
        globals().pop(_k, None)
try:
    import gc as _gc
    _gc.collect()
except Exception:
    pass
IN_QC = False
try:
    from AlgorithmImports import *  # noqa: F401,F403
    IN_QC = True
except Exception:
    pass

import json
import math
import sys as _sys
import time as _time
import traceback
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_rows", 500)

qb = QuantBook() if IN_QC else None
VERSION = "WuPhase M-001 v1.0 (31 Oct 2026)"
T_START = _time.time()
import builtins as _bi


PROGRESS_FILE = "wuphase_m001_progress.txt"     # a plain text copy of everything printed, in the notebook's folder
try:
    open(PROGRESS_FILE, "w").close()
except Exception:
    pass


def print(*a, **k):
    k.setdefault("flush", True)
    _bi.print(*a, **k)
    try:
        with open(PROGRESS_FILE, "a") as _f:
            _f.write(" ".join(str(x) for x in a) + "\n")
    except Exception:
        pass


print(f"{VERSION}: started {datetime.now():%H:%M:%S}. Progress lines follow.")

# %% [2] CONFIG (fixed before running)
DATA_START, DATA_END = datetime(1998, 1, 2), datetime(2005, 3, 1)
OBS_FROM, OBS_TO = "1999-03-01", "2003-12-31"     # weekly observation dates (last session of each week)
OUT_H = (21, 63, 189, 252)                       # realised horizons after each observation (21 for propagation only)
EMERGING_Q = 0.80                                # emerging: top fifth of the date's trailing 63-session relative return
TREND_Q, TREND_DD = 0.80, 0.50                   # trend: top fifth of realised relative return, relative drawdown <= half
SENS_Q = (0.70, 0.80, 0.90)                      # sensitivity of both definitions
MIN_PRICE, MIN_DV = 5.0, 1_000_000.0             # study population: raw price >= 5 dollars, 20-session dollar volume >= 1m
MIN_HIST = 252                                   # sessions of own history before a name is observed
EP_THETA = (2.0, 3.0, 4.0)                       # episode swing threshold in units of sigma x sqrt(21); 3 is the main one
EP_MIN_LEN = 42                                  # a trend episode lasts at least 42 sessions
SEVERE_DD = 0.30                                 # severe drawdown: raw price falls 30% from its running high in the window
BOOT = 200
SEED = 20261031
PEER_N, PEER_WIN, PEER_HL = 10, 126, 63
REL_TOP = 500
EVENT_OFFSETS = (-126, -63, -21, 0, 21, 63, 126)

P = dict(N_entry=100, k_atr_stop=4.0, min_market_cap_usd=500_000_000.0, max_market_cap_usd=15_000_000_000.0,
         min_adv_usd=5_000_000.0, universe_size=300, universe_refresh_days=7, cash=1_000_000.0, continuation_interval=30,
         warmup=272, min_viable=20)
EXCLUDED_SECTORS = {103, 207, 104}
FUND_PROXY_GROUPS = {10601, 10602, 10606}
ALLOWED_EXCH = {"NYS", "NAS", "ASE"}
WARMUP_CALIBRATION = ("1999-01-04", "1997-12-03")
EPOCH = pd.Timestamp("1970-01-01")
PH = dict(BELOW=0, BASE=1, BREAKOUT=2, RUN=3, PULLBACK=4, BROKEN=5)
PH_NAME = {v: k for k, v in PH.items()}
RESULTS, TIMES, MEAS = [], [], {}


class StopRun(Exception):
    pass


def rss_mb():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except Exception:
        return float("nan")


def stage(label):
    class _S:
        def __enter__(s):
            s.t0 = _time.time()
            banner(label)
            print(f"   (memory now {rss_mb():,.0f} MB peak)")
            return s

        def __exit__(s, *a):
            MEAS.setdefault("stages", []).append((label.split("  ")[0], round(_time.time() - s.t0, 1), round(rss_mb())))
            return False
    return _S()




# %% [3] HELPERS, CALENDAR, SNAPSHOTS, BARS, DELISTINGS (from b0-C, unchanged)
def banner(txt):
    print("\n" + "=" * 112 + "\n" + txt + "\n" + "=" * 112, flush=True)
    print(f"[{_time.time() - T_START:.0f}s since start]", flush=True)


def result(test, item, criterion, status, evidence):
    RESULTS.append((test, item, criterion, status, str(evidence)))
    print(f">>> {test} {item}: {status}\n    criterion: {criterion}\n    evidence: {evidence}", flush=True)


def gv(obj, *paths, default=None):
    for p in paths:
        o, ok = obj, True
        for part in p.split("."):
            try:
                o = getattr(o, part)
            except Exception:
                ok = False
                break
            if o is None:
                ok = False
                break
        if ok:
            return o
    return default


def dnum(ts):
    """Calendar day number of a date (float), the unit of every CYP time comparison in this file."""
    return float((pd.Timestamp(ts).normalize() - EPOCH).days)


def ddays(a, b):
    """CYP's (a - b).days for two times given as day numbers with fractions: floor of the difference."""
    return int(math.floor(a - b + 1e-9))


def norm_daily_index(idx):
    idx = pd.DatetimeIndex(idx)
    if idx.tz is not None:
        idx = idx.tz_localize(None)
    midnight = (idx.hour == 0) & (idx.minute == 0)
    return pd.DatetimeIndex(np.where(midnight, idx.normalize() - pd.Timedelta(days=1), idx.normalize()))


def timed(label, fn, *a, **k):
    t0 = _time.time()
    out = fn(*a, **k)
    TIMES.append((label, round(_time.time() - t0, 1)))
    return out


PRE_DATA_HOLIDAYS = ("1997-07-04", "1997-09-01", "1997-11-27", "1997-12-25", "1998-01-01")   # NYSE closures


def calendar():
    """Exchange sessions. QC's US equity data starts on 2 Jan 1998, but LEAN counts warm-up bars on the exchange calendar,
    so the 1999 run's warm-up starts on 3 Dec 1997 (OBS-001). Sessions before the first SPY bar are the NYSE weekdays
    from 1 Jul 1997, holidays removed (as OBS-001's refresh_calls)."""
    spy = qb.add_equity("SPY", Resolution.DAILY).symbol
    h = qb.history(spy, datetime(1997, 6, 1), datetime(2026, 1, 10), Resolution.DAILY,
                   data_normalization_mode=DataNormalizationMode.RAW)
    if isinstance(h.index, pd.MultiIndex):
        h = h.droplevel(list(range(h.index.nlevels - 1)))
    sess = pd.DatetimeIndex(sorted(set(norm_daily_index(h.index))))
    pre = pd.bdate_range("1997-07-01", sess[0] - pd.Timedelta(days=1))
    pre = pre[~pre.isin(pd.to_datetime(list(PRE_DATA_HOLIDAYS)))]
    cal = pre.append(sess)
    print(f"Calendar: {len(pre)} exchange sessions before QC's first SPY bar ({sess[0].date()}), then {len(sess)} SPY "
          f"sessions to {sess[-1].date()}")
    return cal, spy


def warmup_offset(cal):
    """Sessions between the warm-up start and the first session on or after startDate, calibrated on the 1999 run."""
    first = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    w0 = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[1]))))
    if cal[w0] != pd.Timestamp(WARMUP_CALIBRATION[1]):
        raise StopRun(f"calibration session {WARMUP_CALIBRATION[1]} is not in QC's SPY calendar")
    k = first - w0
    print(f"Warm-up offset: {k} sessions (1999-01-04 run starts warm-up at {cal[w0].date()}; SetWarmUp({P['warmup']}))")
    return k


_UNIV = [None]


def univ():
    if _UNIV[0] is None:
        _UNIV[0] = qb.add_universe(lambda fs: [f.symbol for f in fs])
    return _UNIV[0]


_SNAP = {"month": None, "data": {}}


def snapshot(key):
    """Funds of the snapshot keyed exactly `key` (the universe call at key 00:00), or None if QC has no such key.
    QC is asked for one calendar month at a time (b0-B: about 0.1 s per key that way) and the month is kept until a key
    in another month is needed."""
    m = key.to_period("M")
    if _SNAP["month"] != m:
        s, e = m.start_time - pd.Timedelta(days=1), m.end_time.normalize() + pd.Timedelta(days=1)
        try:
            uh = qb.universe_history(univ(), s.to_pydatetime(), e.to_pydatetime(), flatten=False)
        except TypeError:
            uh = qb.universe_history(univ(), s.to_pydatetime(), e.to_pydatetime())
        data = {}
        if uh is not None:
            if isinstance(uh, pd.DataFrame):
                uh = uh.iloc[:, 0] if (uh.shape[1] and len(uh)) else pd.Series(dtype=object)
            for k, funds in uh.items():
                t = pd.Timestamp(k[-1] if isinstance(k, tuple) else k)
                if t.tzinfo is not None:
                    t = t.tz_convert("America/New_York").tz_localize(None)
                data[t.normalize()] = funds
        _SNAP["month"], _SNAP["data"] = m, data
    funds = _SNAP["data"].get(key)
    return None if funds is None else list(funds)


def _a(obj, pascal, snake, default=None):
    try:
        return getattr(obj, pascal)
    except Exception:
        try:
            return getattr(obj, snake)
        except Exception:
            return default


def cyp_extract(funds):
    """FundamentalSelectionFunction's filter loop, field for field (main.py). Returns the passing records in snapshot
    order with the values CYP stores for them, and the block counts. Cache updates and selection happen in the
    simulation because the EPS rotation and the pruning depend on its state."""
    recs, raw = [], 0
    blk = defaultdict(int)
    for f in funds:
        raw += 1
        if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
            blk["nofund"] += 1
            continue
        if float(_a(f, "Price", "price", 0) or 0) <= 15:
            blk["price"] += 1
            continue
        if float(_a(f, "DollarVolume", "dollar_volume", 0) or 0) < P["min_adv_usd"]:
            blk["dv"] += 1
            continue
        mc = float(_a(f, "MarketCap", "market_cap", 0) or 0)
        if not (P["min_market_cap_usd"] <= mc <= P["max_market_cap_usd"]):
            blk["mcap"] += 1
            continue
        ac = _a(f, "AssetClassification", "asset_classification")
        sc = int(_a(ac, "MorningstarSectorCode", "morningstar_sector_code", 0) or 0)
        if sc <= 0 or sc in EXCLUDED_SECTORS:
            blk["sector"] += 1
            continue
        sr = _a(f, "SecurityReference", "security_reference")
        if _a(sr, "IsEtf", "is_etf", None) is True:
            blk["etf"] += 1
            continue
        ig = int(_a(ac, "MorningstarIndustryGroupCode", "morningstar_industry_group_code", 0) or 0)
        if ig in FUND_PROXY_GROUPS:
            blk["fund"] += 1
            continue
        eid = _a(sr, "ExchangeId", "exchange_id", None) if sr else None
        if not eid or eid not in ALLOWED_EXCH:
            blk["exch"] += 1
            continue
        sym = _a(f, "Symbol", "symbol")
        tk = str(sym.Value if hasattr(sym, "Value") else sym.value)
        try:
            eps_c = float(f.EarningReports.BasicEPS.ThreeMonths or 0)
        except Exception:
            try:
                eps_c = float(f.earning_reports.basic_eps.three_months or 0)
            except Exception:
                eps_c = 0.0
        cid = _a(_a(f, "CompanyReference", "company_reference"), "CompanyId", "company_id", None)
        recs.append(dict(sid=str(_a(sym, "ID", "id")), sym=sym, tk=tk, mc=mc, eps=eps_c, sc=sc,
                         dv=float(_a(f, "DollarVolume", "dollar_volume", 0) or 0), cid=cid))
    return recs, raw, dict(blk)


def cyp_select(recs):
    """Dedupe by CompanyId (higher dollar volume), sort by (dollar volume, ticker) descending, top 300 (main.py)."""
    seen, no_id = {}, []
    for r in recs:
        if not r["cid"]:
            no_id.append(r)
            continue
        if r["cid"] not in seen or r["dv"] > seen[r["cid"]]["dv"]:
            seen[r["cid"]] = r
    full = list(seen.values()) + no_id
    full.sort(key=lambda r: (r["dv"], r["tk"]), reverse=True)
    return full[:P["universe_size"]]


def parse_bars(h, keymap, cal):
    out = {}
    if h is None or len(h) == 0 or not isinstance(h.index, pd.MultiIndex):
        return out
    for key, g in h.groupby(level=0, sort=False):
        j = None
        for cand in (str(getattr(key, "id", "")), str(getattr(key, "ID", "")), str(key), str(getattr(key, "value", ""))):
            if cand in keymap:
                j = keymap[cand]
                break
        if j is None:
            continue
        g = g.droplevel(list(range(g.index.nlevels - 1)))
        idx = norm_daily_index(g.index)
        keep = ~idx.duplicated(keep="last")
        g, idx = g[keep], idx[keep]
        pos = cal.get_indexer(idx)
        ok = pos >= 0
        cols = {c.lower(): c for c in g.columns}
        out[j] = (pos[ok], {c: g[cols[c]].to_numpy(float)[ok] for c in ("open", "high", "low", "close", "volume") if c in cols})
    return out


def load_bars(syms, sids, cal, s, e, chunk=150):
    """Adjusted daily bars with fill-forward, sessions x names (cal: the calendar of the arrays). REAL marks bars that
    are not fill-forward copies (a copy repeats the previous OHLC with volume 0, LEAN TradeBar.Clone(fillForward))."""
    T, N = len(cal), len(syms)
    A = {k: np.full((T, N), np.nan) for k in ("O", "H", "L", "C", "V")}
    for a in range(0, N, chunk):
        part = syms[a:a + chunk]
        keymap = {}
        for j, sym in enumerate(part):
            keymap[sids[a + j]] = a + j
        for j, sym in enumerate(part):
            keymap.setdefault(str(sym), a + j)
            keymap.setdefault(str(getattr(sym, "value", getattr(sym, "Value", ""))), a + j)
        try:
            h = qb.history(part, s, e, Resolution.DAILY, fill_forward=True,
                           data_normalization_mode=DataNormalizationMode.ADJUSTED)
        except Exception as ex:
            print(f"   history error (names {a} to {a + len(part) - 1}): {type(ex).__name__}: {str(ex)[:150]}")
            continue
        for j, (pos, d) in parse_bars(h, keymap, cal).items():
            for f_, k_ in (("open", "O"), ("high", "H"), ("low", "L"), ("close", "C"), ("volume", "V")):
                if f_ in d:
                    A[k_][pos, j] = d[f_]
    with np.errstate(invalid="ignore"):
        prev = {k: np.vstack([np.full((1, N), np.nan), A[k][:-1]]) for k in ("O", "H", "L", "C")}
        ff = (A["V"] == 0) & np.all([A[k] == prev[k] for k in ("O", "H", "L", "C")], axis=0)
    A["REAL"] = np.isfinite(A["C"]) & ~ff
    return A


def indicators(A):
    """CYP's indicators on each name's fill-forwarded bar sequence (LEAN feeds fill-forward bars to them):
    SMA200 of close including the bar; hh_prev = previous bar's MAX(100, high); ATR(20, simple) of true range;
    avgvol = previous bar's SMA(20, volume). Values exist only once the LEAN indicator would be ready."""
    C, H, L, V = A["C"], A["H"], A["L"], A["V"]
    T, N = C.shape
    out = {k: np.full((T, N), np.nan) for k in ("SMA", "HHP", "ATR", "AVV")}
    for j in range(N):
        rows = np.nonzero(np.isfinite(C[:, j]))[0]
        if len(rows) < 2:
            continue
        c, h, l, v = C[rows, j], H[rows, j], L[rows, j], np.nan_to_num(V[rows, j])
        s = pd.Series(c)
        out["SMA"][rows, j] = s.rolling(200, min_periods=200).mean().to_numpy()
        mx = pd.Series(h).rolling(P["N_entry"], min_periods=P["N_entry"]).max()
        out["HHP"][rows, j] = mx.shift(1).to_numpy()
        pc = np.r_[np.nan, c[:-1]]
        tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
        tr[0] = h[0] - l[0]
        out["ATR"][rows, j] = pd.Series(tr).rolling(20, min_periods=20).mean().to_numpy()
        out["AVV"][rows, j] = pd.Series(v).rolling(20, min_periods=20).mean().shift(1).to_numpy()
    return out


def load_delistings(syms, sids, s, e):
    """QC's Delisting events (security master). Returns {sid: sorted delisting dates}: the 'Delisted' events, else the
    'Warning' events, each dated by the day it belongs to (an id can be delisted, reused and delisted again). The simulation liquidates at 00:00 after the last
    session on or before that date, at the last cached close; the convention is checked against CYP-AS-RUN's 38
    delisting liquidations in PART R (C13). Empty when the request is not supported: the bars-end fallback is then used
    and reported."""
    out, warn = {}, {}
    try:
        cls = Delisting
    except Exception:
        return out, "Delisting type unavailable"
    smap = {}
    for sy, sd in zip(syms, sids):
        smap[sd] = sd
        smap[str(sy)] = sd
    note = "ok"
    for a in range(0, len(syms), 300):
        part = syms[a:a + 300]
        try:
            h = qb.history(cls, part, s, e)
        except Exception as ex:
            try:
                h = qb.history[cls](part, s, e)
            except Exception as ex2:
                return out, f"history(Delisting) failed: {type(ex).__name__}: {str(ex)[:80]} / {type(ex2).__name__}"
        rows = []
        if isinstance(h, pd.DataFrame):
            if len(h) == 0:
                continue
            for idx, r in h.iterrows():
                sym = idx[0] if isinstance(idx, tuple) else r.get("symbol")
                t = idx[-1] if isinstance(idx, tuple) else idx
                typ = None
                for c in ("type", "Type"):
                    if c in r:
                        typ = r[c]
                rows.append((sym, t, typ))
        else:
            try:
                for item in h:
                    vals = item.values() if hasattr(item, "values") else [item]
                    for d in vals:
                        rows.append((d.symbol, d.time, getattr(d, "type", None)))
            except Exception as ex:
                note = f"unparsed Delisting result {type(h).__name__}"
                continue
        for sym, t, typ in rows:
            sd = None
            for cand in (str(getattr(sym, "id", "")), str(getattr(sym, "ID", "")), str(sym)):
                if cand in smap:
                    sd = smap[cand]
                    break
            if sd is None:
                continue
            day = pd.Timestamp(t)
            if day.tzinfo is not None:
                day = day.tz_convert("America/New_York").tz_localize(None)
            ts = str(typ).lower()
            if "delisted" in ts or ts in ("1", "1.0"):
                # LEAN stamps Delisted at DelistingDate + 1 day 00:00: the event belongs to the previous day
                out.setdefault(sd, set()).add(norm_daily_index([day])[0])
            elif "warning" in ts or ts in ("0", "0.0"):
                # Warning is stamped at the delisting date itself
                warn.setdefault(sd, set()).add(day.normalize())
    for sd, d in warn.items():
        out.setdefault(sd, d)
    return {k: sorted(v) for k, v in out.items()}, note



# %% [4] SNAPSHOT RECORDS AND CYP'S REFRESH CHAIN (from Build 1 / OBS-001, unchanged)
KEYREC = globals().get("KEYREC") or {}   # snapshot records survive a re-run in the same notebook session (QC data only)


SYMOF = globals().get("SYMOF") or {}     # sid -> the first Symbol seen (QC returns a new Symbol object in every snapshot)


def u_obs_flag(f):
    """OBS-001's U_broad: classified common primary shares (not depositary receipts) on NYSE, Nasdaq, NYSE American"""
    if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
        return False
    sr = _a(f, "SecurityReference", "security_reference")
    if sr is None:
        return False
    if _a(sr, "IsEtf", "is_etf", None) is True:
        return False
    st = _a(sr, "SecurityType", "security_type", None)
    if st is not None and str(st) != "ST00000001":
        return False
    if _a(sr, "IsPrimaryShare", "is_primary_share", None) is False:
        return False
    if _a(sr, "IsDepositaryReceipt", "is_depositary_receipt", None) is True:
        return False
    return _a(sr, "ExchangeId", "exchange_id", None) in ALLOWED_EXCH


def key_record(key):
    """Everything kept from one snapshot key: U_obs members (sid, Symbol, ticker, sector, raw price, dollar volume),
    the records passing CYP's filters (for its selection) and the counts. None if QC has no such key."""
    if key in KEYREC:
        return KEYREC[key]
    funds = snapshot(key)
    if funds is None:
        KEYREC[key] = None
        return None
    obs = []
    for f in funds:
        if not u_obs_flag(f):
            continue
        sym = _a(f, "Symbol", "symbol")
        ac = _a(f, "AssetClassification", "asset_classification")
        sid = _sys.intern(str(_a(sym, "ID", "id")))
        SYMOF.setdefault(sid, sym)
        obs.append((sid, None, str(_a(sym, "Value", "value")),
                    int(_a(ac, "MorningstarSectorCode", "morningstar_sector_code", 0) or 0),
                    float(_a(f, "Price", "price", 0) or 0), float(_a(f, "DollarVolume", "dollar_volume", 0) or 0)))
    recs, raw, blk = cyp_extract(funds)
    for r in recs:
        SYMOF.setdefault(_sys.intern(r["sid"]), r["sym"])
    rec = dict(obs=obs, cyp=[dict(sid=_sys.intern(r["sid"]), tk=r["tk"], dv=r["dv"], cid=r["cid"], sc=r["sc"])
                             for r in recs], raw=raw)
    KEYREC[key] = rec
    return rec


def chain(cal_f, i_w0, i_end, label):
    """CYP's refreshes for a run whose warm-up starts at session i_w0 of the full calendar (b0-C rule: a universe call
    after every session from the warm-up start; a call refreshes once 7 days have passed since the last refresh; a due
    call without a snapshot is not a refresh). Returns a list of (key date, selected sids, research sids), and the
    min_viable fallback count."""
    out, nxt, last_sel, fb, missing = [], None, [], 0, 0
    t0 = _time.time()
    for i in range(i_w0 + 1, i_end + 1):
        key = cal_f[i - 1] + pd.Timedelta(days=1)
        if nxt is not None and key < nxt:
            continue
        rec = key_record(key)
        if rec is None:
            missing += 1
            continue
        sel = [r["sid"] for r in cyp_select(rec["cyp"])]
        if len(sel) < P["min_viable"] and len(last_sel) >= P["min_viable"]:
            sel, fb = list(last_sel), fb + 1
        elif len(sel) >= P["min_viable"]:
            last_sel = sel
        out.append((key, sel, [r["sid"] for r in rec["cyp"]]))
        nxt = key + pd.Timedelta(days=P["universe_refresh_days"])
        if len(out) % 50 == 0:
            print(f"   {label}: {len(out)} refreshes to {key.date()} ({_time.time() - t0:.0f}s)")
    print(f"   {label}: {len(out)} refreshes {out[0][0].date() if out else '-'} to {out[-1][0].date() if out else '-'}; "
          f"due calls without a snapshot {missing}; min_viable fallbacks {fb}")
    return out


def all_bars(U, cal):
    T, N = len(cal), len(U["sids"])
    A = {k: np.full((T, N), np.nan, np.float32) for k in ("O", "H", "L", "C", "V")}
    A["REAL"] = np.zeros((T, N), bool)
    t0 = _time.time()
    s, e = DATA_START, DATA_END
    nb = 0
    for a in range(0, N, 150):
        part = list(range(a, min(a + 150, N)))
        B = load_bars([U["syms"][j] for j in part], [U["sids"][j] for j in part], cal, s, e)
        for k in ("O", "H", "L", "C", "V"):
            A[k][:, part] = B[k]
        A["REAL"][:, part] = B["REAL"]
        nb += int(np.isfinite(B["C"]).any(0).sum())
        if (a // 150) % 5 == 0:
            print(f"   bars: names {part[-1] + 1:,}/{N:,} ({_time.time() - t0:.0f}s, peak memory {rss_mb():,.0f} MB)")
    miss = N - nb
    print(f"Bars loaded for {nb:,} of {N:,} names in {_time.time() - t0:.0f}s ({miss} names without any bar)")
    MEAS["data_gaps"] = dict(names_without_bars=int(miss), real_bar_share=float(A["REAL"].sum() / max(np.isfinite(A["C"]).sum(), 1)))
    return A

# %% [5] POPULATIONS: broad observation (U_broad), relationship (U_rel), executable (CYP's U_trade, flagged only)
def universes(cal_f, cal, k_off):
    """CYP's full-run refresh chain (warm-up from 1997-12-03, as CYP-AS-RUN): every refresh gives U_broad (OBS-001
    classification), U_research and U_trade (CYP's exact selection). U_rel per refresh: the top REL_TOP U_broad names by
    dollar volume plus U_research and U_trade. Names: every U_broad member or CYP selection of any refresh."""
    i1999 = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    i_endf = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(cal[-1]))))
    ch = chain(cal_f, i1999 - k_off, i_endf, "refresh chain")
    syms, tk = {}, {}
    for key, sel, res in ch:
        rec = KEYREC[key]
        for o in rec["obs"]:
            syms.setdefault(o[0], SYMOF[o[0]])
            tk.setdefault(o[0], o[2])
        for r in rec["cyp"]:
            syms.setdefault(r["sid"], SYMOF[r["sid"]])
            tk.setdefault(r["sid"], r["tk"])
    sids = sorted(syms)
    col = {s: j for j, s in enumerate(sids)}
    N = len(sids)
    nR = len(ch)
    OBS = np.zeros((nR, N), bool)
    SEC = np.zeros((nR, N), np.int16)
    PRC = np.full((nR, N), np.nan, np.float32)
    DV = np.full((nR, N), np.nan, np.float32)
    RES = np.zeros((nR, N), bool)
    TRD = np.zeros((nR, N), bool)
    for k, (key, sel, res) in enumerate(ch):
        rec = KEYREC[key]
        for o in rec["obs"]:
            j = col[o[0]]
            OBS[k, j], SEC[k, j], PRC[k, j], DV[k, j] = True, o[3], o[4], o[5]
        for r in rec["cyp"]:
            j = col[r["sid"]]
            RES[k, j] = True
            if SEC[k, j] == 0:
                SEC[k, j] = r["sc"]
        TRD[k, [col[s] for s in sel]] = True
    REL = RES | TRD
    for k in range(nR):
        dv = np.where(OBS[k], np.nan_to_num(DV[k], nan=0.0), -1.0)
        top = np.argsort(-dv)[:REL_TOP]
        REL[k, top[dv[top] > 0]] = True
    dn = np.array([dnum(x) for x in cal])
    kt = np.array([dnum(k) for k, _, _ in ch])
    rk = np.searchsorted(kt, dn + 1e-9, side="right") - 1        # refresh in force during session t (keyed on or before)
    UF = dict(OBS=OBS, SEC=SEC, PRC=PRC, DV=DV, RES=RES, TRD=TRD, REL=REL)
    print(f"Names: {N:,}. Per refresh, mean U_broad {OBS.sum(1).mean():,.0f}, U_rel {REL.sum(1).mean():,.0f}, CYP U_trade "
          f"{TRD.sum(1).mean():,.0f}; U_rel ever {int(REL.any(0).sum()):,}")
    MEAS["names"] = dict(all=N, U_broad_mean=float(OBS.sum(1).mean()), U_rel_mean=float(REL.sum(1).mean()),
                         U_rel_ever=int(REL.any(0).sum()), refreshes=nR)
    return dict(sids=sids, col=col, syms=[syms[s] for s in sids], tk=[tk[s] for s in sids], UF=UF, ch_full=ch, rk_state=rk)


def load_earnings(U, cal):
    """Earnings report dates (EODHD upcoming-earnings data, as b0-B): a date counts only if a listing dated 0 to 3 days
    before it still shows it (a date announced and later moved does not count). Window: report date - 1 to + 2
    sessions; a window is usable at t only once it has ended (window end <= t). Returns a sessions x names array of the
    window's end session (-1 outside windows) and the coverage."""
    T, N = len(cal), len(U["sids"])
    EW = np.full((T, N), -1, np.int16)                # for each window day: the session its window ends (-1: none)
    try:
        sym = qb.add_data(EODHDUpcomingEarnings, "earnings").symbol
    except Exception as ex:
        print(f"   earnings data not available here ({type(ex).__name__}: {str(ex)[:100]}): earnings windows not measured")
        return EW, dict(status="not available", names_with_reports=0)
    raw = []
    for q in pd.period_range(DATA_START, DATA_END, freq="Q"):
        try:
            h = qb.history(EODHDUpcomingEarnings, sym, q.start_time.to_pydatetime(), (q.end_time + pd.Timedelta(days=1)).to_pydatetime())
        except Exception:
            continue
        if h is None or not len(h):
            continue
        h = h.reset_index()
        cols = {c.lower(): c for c in h.columns}
        if "reportdate" not in cols or "symbol" not in cols:
            continue
        rd = pd.to_datetime(h[cols["reportdate"]], errors="coerce")
        ft = pd.to_datetime(h[cols["time"]], errors="coerce") if "time" in cols else pd.Series(pd.NaT, index=h.index)
        try:
            rd = rd.dt.tz_localize(None)
        except Exception:
            pass
        try:
            ft = ft.dt.tz_localize(None)
        except Exception:
            pass
        raw.append(pd.DataFrame(dict(sid=[str(getattr(s, "id", getattr(s, "ID", s))) for s in h[cols["symbol"]]],
                                     rd=rd.dt.normalize(), ft=ft.dt.normalize())))
    if not raw:
        print("   earnings data returned nothing: earnings windows not measured")
        return EW, dict(status="none returned", names_with_reports=0)
    R = pd.concat(raw)
    R = R[R["rd"].notna()]
    if R["ft"].notna().any():                         # a listing without its own date cannot be checked: dropped
        R = R[R["ft"].notna() & ((R["rd"] - R["ft"]).dt.days.between(0, 3))]
    R = R.drop_duplicates(["sid", "rd"])
    cv = cal.values
    n_hit = 0
    names = set()
    for s, d in zip(R["sid"], R["rd"]):
        j = U["col"].get(s)
        if j is None:
            continue
        i = int(np.searchsorted(cv, np.datetime64(d), side="left"))
        if i <= 0 or i >= T:
            continue
        a_, b_ = max(i - 1, 0), min(i + 3, T)
        EW[a_:b_, j] = np.maximum(EW[a_:b_, j], min(i + 2, T - 1))
        n_hit += 1
        names.add(j)
    cov = dict(status="ok", reports=int(n_hit), names_with_reports=len(names), share_of_names=len(names) / max(N, 1))
    print(f"   earnings report dates matched: {n_hit:,} reports on {len(names):,} of {N:,} names")
    return EW, cov


# %% [7] STATES (Build 1 Part A layer, reused): factors, loadings, energy layers, peers, drift, market state, liquidity,
# phases; extended for M-001: every U_broad name gets states, peers come from U_rel, peer cohesion, overnight split
K = dict(kf_delta=0.995, kf_huber=3.0, kf_var_hl=63, clip=4.0, drift_delta=0.99, dlm_delta=0.98, dlm_var_beta=0.99,
         dlm_grid=(0.995, 0.98, 0.95, 0.90, 0.80), dma_alpha=0.999, speedup_ratio=1.5, dlm_warm=60)
MKT_OBS = ("r_ew21", "volew_l", "abv200", "nhnl252", "disp_l", "corr_l", "jump21", "dv_tr")
def kf_step(th, Pm, Vv, x, r, delta, lam_v):
    """b0-B S1: one robust Kalman update of r = a + b f_M + c f_S per name (vectorised)"""
    Pp = Pm / delta
    Px = np.einsum("nij,nj->ni", Pp, x)
    s = np.einsum("ni,ni->n", x, Px)
    e = r - np.einsum("ni,ni->n", x, th)
    z = e / np.sqrt(s + Vv)
    w = np.where(np.abs(z) > K["kf_huber"], K["kf_huber"] / np.maximum(np.abs(z), 1e-12), 1.0)
    Kg = Px / (s + Vv / (w * w))[:, None]
    th2 = th + Kg * e[:, None]
    P2 = Pp - Kg[:, :, None] * Px[:, None, :]
    P2 = 0.5 * (P2 + np.transpose(P2, (0, 2, 1)))
    sv = np.sqrt(Vv)
    ec = np.clip(e, -K["clip"] * sv, K["clip"] * sv)
    return th2, P2, np.maximum(lam_v * Vv + (1 - lam_v) * ec * ec, 1e-10)


def ewm_mean(x, hl, minp=20):
    return pd.DataFrame(x).ewm(halflife=hl, min_periods=minp, ignore_na=True).mean().to_numpy()


def states(U, A, cal):
    T, N = A["C"].shape
    S = {}
    UF = U["UF"]
    rk = U["rk_state"]
    valid_rk = rk >= 0
    OBS = np.zeros((T, N), bool)
    OBS[valid_rk] = UF["OBS"][rk[valid_rk]]
    SEC = np.zeros((T, N), np.int16)
    SEC[valid_rk] = UF["SEC"][rk[valid_rk]]
    SEC = pd.DataFrame(np.where(SEC > 0, SEC, np.nan)).ffill().fillna(0).to_numpy().astype(np.int16)
    REL = np.zeros((T, N), bool)
    REL[valid_rk] = UF["REL"][rk[valid_rk]]
    TRD = np.zeros((T, N), bool)
    TRD[valid_rk] = UF["TRD"][rk[valid_rk]]
    PRC = np.full((T, N), np.nan, np.float32)
    PRC[valid_rk] = UF["PRC"][rk[valid_rk]]
    S.update(SEC=SEC, REL=REL, TRD=TRD, OBS=OBS, PRC=PRC)
    # ---- returns on traded bars with the gap rule (b0-B): a gap's return goes to the next traded session
    AC = np.where(A["REAL"], A["C"], np.nan).astype(np.float64)
    AO = np.where(A["REAL"], A["O"], np.nan).astype(np.float64)
    lr = np.full((T, N), np.nan)
    lr_on = np.full((T, N), np.nan)
    gap = np.zeros((T, N), np.int32)
    last = np.full(N, -1)
    for t in range(T):
        jj = np.nonzero(np.isfinite(AC[t]) & (last >= 0))[0]
        lr[t, jj] = np.log(AC[t, jj] / AC[last[jj], jj])
        with np.errstate(all="ignore"):
            lr_on[t, jj] = np.log(AO[t, jj] / AC[last[jj], jj])
        gap[t, jj] = t - last[jj]
        last[np.isfinite(AC[t])] = t
    # ---- factors: equal-weight U_obs mean of consecutive-session log returns; sector equal-weight minus f_M
    mem = OBS & (gap == 1) & np.isfinite(lr)
    cnt = mem.sum(1)
    fM = np.where(cnt >= 30, np.where(mem, lr, 0).sum(1) / np.maximum(cnt, 1), np.nan)
    memo = mem & np.isfinite(lr_on)
    fM_on = np.where(memo.sum(1) >= 30, np.where(memo, lr_on, 0).sum(1) / np.maximum(memo.sum(1), 1), np.nan)
    codes = sorted(int(c) for c in np.unique(SEC) if c > 0)
    FSEC = np.zeros((T, max(codes) + 1 if codes else 1))
    FS = np.zeros((T, N))
    for c in codes:
        ms = mem & (SEC == c)
        n_ = ms.sum(1)
        sm = np.where(ms, lr, 0).sum(1)
        FSEC[:, c] = np.where(n_ >= 3, sm / np.maximum(n_, 1) - fM, 0.0)
        own = ms.astype(float)
        with np.errstate(all="ignore"):
            loo = (sm[:, None] - np.where(ms, lr, 0)) / (n_[:, None] - own)
        ok = (SEC == c) & ((n_[:, None] - own) >= 3)
        FS = np.where(ok, loo - fM[:, None], FS)
    FS = np.nan_to_num(FS)
    FSEC = np.nan_to_num(FSEC)
    S.update(fM=fM, fM_on=fM_on, FSEC=FSEC, lr=lr.astype(np.float32), codes=codes)
    print(f"   factors: f_M on {int(np.isfinite(fM).sum())} sessions (median {int(np.median(cnt[cnt > 0]))} names), "
          f"{len(codes)} sectors {codes}")
    # ---- columns that get full states: U_rel ever, either chain's U_trade
    relc = np.nonzero(OBS.any(0) | REL.any(0) | TRD.any(0))[0]   # every broad name gets states (M-001)
    S["relc"] = relc
    Nr = len(relc)
    pos = np.full(N, -1)
    pos[relc] = np.arange(Nr)
    S["relpos"] = pos
    # ---- S1 robust single-speed Kalman loadings (predictive), own return z^MS (intercept kept), sigma, jump split
    lam_v = 0.5 ** (1 / K["kf_var_hl"])
    th = np.tile([0.0, 1.0, 0.0], (Nr, 1))
    Pm = np.tile(np.diag([1e-6, 0.5, 0.5]), (Nr, 1, 1))
    Vv = np.full(Nr, 4e-4)
    cfM = np.cumsum(np.nan_to_num(fM))
    cFS = np.cumsum(FS[:, relc], axis=0)
    z, sig, bL, cL = (np.full((T, Nr), np.nan, np.float32) for _ in range(4))
    age = np.zeros(Nr, np.int32)
    lrr = lr[:, relc]
    gr = gap[:, relc]
    for t in range(T):
        r = lrr[t]
        act = np.nonzero(np.isfinite(r) & np.isfinite(fM[t]))[0]
        if not len(act):
            continue
        g = gr[t, act]
        fm_g = cfM[t] - cfM[np.maximum(t - g, 0)]
        fs_g = cFS[t, act] - cFS[np.maximum(t - g, 0), act]
        x = np.column_stack([np.ones(len(act)), fm_g, fs_g])
        bL[t, act], cL[t, act] = th[act, 1], th[act, 2]
        z[t, act] = r[act] - th[act, 1] * fm_g - th[act, 2] * fs_g
        sig[t, act] = np.sqrt(Vv[act] * g)
        th[act], Pm[act], Vv[act] = kf_step(th[act], Pm[act], Vv[act], x, r[act], K["kf_delta"], lam_v)
        age[act] += 1
    with np.errstate(all="ignore"):
        z_on = np.where(gr == 1, lr_on[:, relc] - bL * fM_on[:, None], np.nan)
    young = np.zeros((T, Nr), bool)
    cnt_obs = np.cumsum(np.isfinite(z), axis=0)
    young = cnt_obs < 40                                       # burn-in: loadings not yet informative
    z[young], sig[young] = np.nan, np.nan
    with np.errstate(all="ignore"):
        s_raw = z / sig
        s_ms = np.clip(s_raw, -K["clip"], K["clip"])           # robust standardised own return (4-sigma clip)
        jump = np.abs(s_raw) > K["clip"]
    z_on[young] = np.nan
    S.update(z=z, sig=sig, beta=bL, cload=cL, s_ms=s_ms.astype(np.float32), jump=jump, z_on=z_on.astype(np.float32),
             gap=gr)
    print(f"   loadings: {Nr:,} names; median beta {np.nanmedian(bL[-300:]):.2f}; jump share {np.nanmean(jump[np.isfinite(s_raw)]):.4f}")
    # ---- peers (weekly) and the peer layer f_P; lambda by EWMA regression; idiosyncratic layer u
    wk_last = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    fP = np.full((T, Nr), np.nan, np.float32)
    peer_of = np.full((Nr, PEER_N), -1, np.int32)
    lam_w = 0.5 ** (1 / PEER_HL)
    wts = lam_w ** np.arange(PEER_WIN - 1, -1, -1)
    REL_r = REL[:, relc]
    peer_log = []
    COH_W, PEER_W = [], []                                        # weekly peer cohesion and peer sets (point in time)
    next_wk = 0
    sm0 = np.nan_to_num(s_ms)
    fin = np.isfinite(s_ms)
    for t in range(T):
        if t > 0:
            ok = (peer_of >= 0)
            vals = np.where(ok, sm0[t][np.maximum(peer_of, 0)], 0.0)
            fn = np.where(ok, fin[t][np.maximum(peer_of, 0)], False)
            nn = fn.sum(1)
            fP[t] = np.where(nn >= 5, (vals * fn).sum(1) / np.maximum(nn, 1), np.nan)
        if next_wk < len(wk_last) and t == wk_last[next_wk]:
            next_wk += 1
            if t >= PEER_WIN:
                okw = fin[t - PEER_WIN + 1:t + 1].sum(0) >= 80
                pool = np.nonzero(REL_r[t] & okw)[0]              # candidate peers: the relationship universe
                rows = np.nonzero(okw)[0]                         # every name with enough history gets peers
                if len(pool) > PEER_N + 1 and len(rows):
                    sw = np.sqrt(wts)[:, None]
                    Xr = sm0[t - PEER_WIN + 1:t + 1, rows] * sw
                    Xp = sm0[t - PEER_WIN + 1:t + 1, pool] * sw
                    num = Xr.T @ Xp
                    ssr = np.sqrt(np.maximum((Xr * Xr).sum(0), 1e-12))
                    ssp = np.sqrt(np.maximum((Xp * Xp).sum(0), 1e-12))
                    nc = fin[t - PEER_WIN + 1:t + 1, rows].astype(float).T @ fin[t - PEER_WIN + 1:t + 1, pool].astype(float)
                    rho = num / np.outer(ssr, ssp) * (nc / (nc + 30.0))
                    rho[nc < 60] = -np.inf
                    rho[rows[:, None] == pool[None, :]] = -np.inf       # never one's own peer
                    top = np.argsort(-rho, axis=1)[:, :PEER_N]
                    rt = np.take_along_axis(rho, top, 1)
                    new = np.full((Nr, PEER_N), -1, np.int32)
                    new[rows] = np.where(np.isfinite(rt), pool[top], -1)
                    peer_of = new
                    coh_now = np.full(Nr, np.nan)
                    coh_now[rows] = np.where(np.isfinite(rt), rt, np.nan).mean(1)
                    COH_W.append((t, coh_now.astype(np.float32)))
                    PEER_W.append((t, peer_of.copy()))
                    peer_log.append((t, len(pool), float(np.nanmean(coh_now))))
    S["fP"] = fP
    S["peer_of_last"] = peer_of
    # cohesion and the peer set in force at each session: the last weekly update on or before it
    COH = np.full((T, Nr), np.nan, np.float32)
    wt = np.array([w[0] for w in COH_W], int)
    for k, (tw, cv_) in enumerate(COH_W):
        t_end = wt[k + 1] if k + 1 < len(wt) else T
        COH[tw:t_end] = cv_
    S["COH"], S["PEER_T"], S["PEER_SETS"] = COH, wt, [w[1] for w in PEER_W]
    # lambda: EWMA regression of s_ms on f_P, used one session later (predictive)
    a = 0.5 ** (1 / 63)
    cxy, cxx = 0.0 * np.zeros(Nr), np.zeros(Nr)
    lam = np.zeros(Nr)
    u = np.full((T, Nr), np.nan, np.float32)
    lam_rec = np.full((T, Nr), np.nan, np.float32)
    for t in range(T):
        x_, y_ = fP[t], s_ms[t]
        ok = np.isfinite(x_) & np.isfinite(y_)
        u[t, ok] = y_[ok] - lam[ok] * x_[ok]
        lam_rec[t, ok] = lam[ok]
        cxy[ok] = a * cxy[ok] + (1 - a) * x_[ok] * y_[ok]
        cxx[ok] = a * cxx[ok] + (1 - a) * x_[ok] * x_[ok]
        lam[ok] = np.where(cxx[ok] > 1e-6, np.clip(cxy[ok] / np.maximum(cxx[ok], 1e-6), -1.0, 3.0), 0.0)
    S.update(u=u, lam=lam_rec)
    if peer_log:
        print(f"   peers: {len(peer_log)} weekly updates; candidate pool (U_rel) {int(np.mean([p[1] for p in peer_log]))} names; "
              f"mean cohesion (shrunk correlation with the 10 peers) {np.mean([p[2] for p in peer_log]):.3f}; mean lambda "
              f"{np.nanmean(lam_rec[-250:]):.2f}")
    # ---- energies: cumulative sums of each layer standardised by its own EWMA scale; drift filters (local level 0.99)
    with np.errstate(all="ignore"):
        sdP = np.sqrt(ewm_mean(np.asarray(fP, float) ** 2, 63))
        sdU = np.sqrt(ewm_mean(np.asarray(u, float) ** 2, 63))
    layers = dict(MS=np.asarray(s_ms, float), P=np.asarray(fP, float) / np.where(sdP > 1e-6, sdP, np.nan),
                  U=np.asarray(u, float) / np.where(sdU > 1e-6, sdU, np.nan))
    for nm, x in layers.items():
        S["CS_" + nm] = np.cumsum(np.nan_to_num(x), axis=0)
        S["CN_" + nm] = np.cumsum(np.isfinite(x), axis=0).astype(np.int32)
        mu_, C_ = np.zeros(Nr), np.full(Nr, 0.05)
        tst = np.full((T, Nr), np.nan, np.float32)
        mpred = np.full((T, Nr), np.nan, np.float32)
        for t in range(T):
            ok = np.isfinite(x[t])
            mpred[t, ok] = mu_[ok]
            R_ = C_[ok] / K["drift_delta"]
            Q_ = R_ + 1.0
            mu_[ok] = mu_[ok] + (R_ / Q_) * (np.clip(x[t, ok], -K["clip"], K["clip"]) - mu_[ok])
            C_[ok] = R_ / Q_
            tst[t, ok] = mu_[ok] / np.sqrt(C_[ok])
        S["t" + nm] = tst
        if nm == "MS":
            S["mu_pred_MS"] = mpred
    # ---- market observables from U_obs stocks and their local linear trend state (OBS-001, adaptive)
    Cff = A["C"].astype(np.float64)
    with np.errstate(all="ignore"):
        sma200 = pd.DataFrame(Cff).rolling(200, min_periods=180).mean().to_numpy()
        hh = pd.DataFrame(A["H"]).rolling(252, min_periods=200).max().shift(1).to_numpy()
        ll = pd.DataFrame(A["L"]).rolling(252, min_periods=200).min().shift(1).to_numpy()
        tr_ok = OBS & A["REAL"]
        ab = tr_ok & np.isfinite(sma200)
        M = {}
        M["r_ew21"] = pd.Series(fM).rolling(21, min_periods=18).sum().to_numpy()
        M["volew_l"] = np.log(np.sqrt(252 * ewm_mean(fM ** 2, 21)[:, 0]))
        M["abv200"] = np.where(ab.sum(1) >= 50, (ab & (Cff > sma200)).sum(1) / np.maximum(ab.sum(1), 1), np.nan)
        hk = tr_ok & np.isfinite(hh) & np.isfinite(ll)
        M["nhnl252"] = np.where(hk.sum(1) >= 50, ((hk & (Cff > hh)).sum(1) - (hk & (Cff < ll)).sum(1)) / np.maximum(hk.sum(1), 1), np.nan)
        X = np.where(mem, lr, np.nan)
        med = np.nanmedian(X, axis=1)
        M["disp_l"] = np.log(np.where(cnt >= 50, np.nanmedian(np.abs(X - med[:, None]), axis=1), np.nan))
        v63 = pd.DataFrame(X).rolling(63, min_periods=50).var().to_numpy()
        M["corr_l"] = np.log(pd.Series(fM).rolling(63, min_periods=50).var().to_numpy() / np.nanmean(v63, axis=1))
        s2 = ewm_mean(np.where(mem, lr, np.nan) ** 2, 63)
        zz = np.abs(X) / np.sqrt(np.vstack([np.full((1, N), np.nan), s2[:-1]]))
        js = np.where(cnt >= 50, (zz > 4).sum(1) / np.maximum(np.isfinite(zz).sum(1), 1), np.nan)
        M["jump21"] = pd.Series(js).rolling(21, min_periods=18).mean().to_numpy()
        dv = np.where(tr_ok, Cff * A["V"], np.nan)
        dvs = np.nansum(dv, axis=1)
        M["dv_tr"] = np.log(pd.Series(dvs).rolling(20, min_periods=15).mean() / pd.Series(dvs).rolling(120, min_periods=90).mean()).to_numpy()
    del hh, ll, X, v63, s2, zz
    Y = np.column_stack([M[k] for k in MKT_OBS])
    ADA = dlm_run(Y, adaptive=True)
    lev = ADA["level"]
    S["m_level"] = lev
    S["m_sd"] = np.sqrt(pd.DataFrame(lev).expanding(min_periods=250).var().to_numpy())     # point-in-time scale
    S["M"] = M
    print(f"   market state: {len(MKT_OBS)} observables, local linear trend (fixed discount 0.98); first session with all levels "
          f"{cal[int(np.argmax(np.isfinite(lev).all(1)))].date()}")
    # ---- liquidity and pressure proxy (rel columns)
    Cr, Hr, Lr, Vr = (A[k][:, relc].astype(np.float64) for k in ("C", "H", "L", "V"))
    Rr = A["REAL"][:, relc]
    with np.errstate(all="ignore"):
        dvr = np.where(Rr, Cr * Vr, np.nan)
        ami = np.where(Rr & (dvr > 0), np.abs(lr[:, relc]) / (dvr / 1e6), np.nan)
        S["amihud_l"] = np.log(pd.DataFrame(ami).rolling(20, min_periods=15).mean().to_numpy()).astype(np.float32)
        S["dv_ratio_l"] = np.log(pd.DataFrame(dvr).rolling(20, min_periods=15).mean().to_numpy() /
                                 pd.DataFrame(dvr).rolling(120, min_periods=90).mean().to_numpy()).astype(np.float32)
        clv = np.where(Rr & (Hr > Lr), ((Cr - Lr) - (Hr - Cr)) / (Hr - Lr), np.nan)
        S["pressure"] = (pd.DataFrame(np.nan_to_num(clv) * np.nan_to_num(Vr)).rolling(21, min_periods=15).sum().to_numpy() /
                         pd.DataFrame(np.where(np.isfinite(clv), Vr, 0)).rolling(21, min_periods=15).sum().to_numpy()).astype(np.float32)
        S["jumps63"] = pd.DataFrame(jump.astype(float)).rolling(63, min_periods=20).sum().to_numpy().astype(np.float32)
    # ---- CYP indicators on the fill-forwarded sequences (as LEAN feeds them) and lifecycle phases (b0-B S8)
    IND = indicators({k: A[k][:, relc].astype(np.float64) for k in ("C", "H", "L", "V")})
    S["IND"] = IND
    C_, s_, h_, a_ = Cr, IND["SMA"], IND["HHP"], IND["ATR"]
    ph = np.full((T, Nr), -1, np.int8)
    inph = np.zeros((T, Nr), np.int16)
    in_tr, thigh = np.zeros(Nr, bool), np.full(Nr, np.nan)
    cur, cp = np.full(Nr, -1), np.zeros(Nr)
    for t in range(T):
        c0, sm, hp, at = C_[t], s_[t], h_[t], a_[t]
        ok = np.isfinite(c0) & np.isfinite(sm) & np.isfinite(hp) & np.isfinite(at)
        p_ = np.full(Nr, -1)
        below = ok & (c0 <= sm)
        bo = ok & ~below & (c0 > hp)
        p_[below] = PH["BELOW"]
        in_tr[below] = False
        p_[bo] = PH["BREAKOUT"]
        thigh[bo] = np.where(in_tr[bo], np.fmax(thigh[bo], c0[bo]), c0[bo])
        in_tr[bo] = True
        rest = ok & ~below & ~bo
        tr_on = rest & in_tr
        thigh[tr_on] = np.fmax(thigh[tr_on], c0[tr_on])
        broken = tr_on & (c0 < thigh - 4.0 * at)
        p_[broken] = PH["BROKEN"]
        in_tr[broken] = False
        runm = tr_on & ~broken & (c0 >= thigh - 1.0 * at)
        p_[runm] = PH["RUN"]
        p_[tr_on & ~broken & ~runm] = PH["PULLBACK"]
        p_[rest & ~tr_on] = PH["BASE"]
        cp = np.where((p_ == cur) & (p_ >= 0), cp + 1, 1)
        cur = p_
        ph[t] = p_
        inph[t] = np.where(p_ >= 0, np.minimum(cp, 30000), 0)
    S.update(phase=ph, inph=inph)
    share = {PH_NAME[k]: float((ph[-260:] == k).mean()) for k in range(6)}
    print("   phases (last year, share of name-sessions): " + ", ".join(f"{k} {v:.2f}" for k, v in share.items()))
    return S


def energy(S, nm, h, t, cols):
    """sum of the last h standardised values of layer nm / sqrt(h); NaN if fewer than 80% of them exist"""
    if t - h < 0:
        return np.full(len(cols), np.nan)
    cs, cn = S["CS_" + nm], S["CN_" + nm]
    n_ = cn[t, cols] - cn[t - h, cols]
    v = (cs[t, cols] - cs[t - h, cols]) / np.sqrt(h)
    return np.where(n_ >= 0.8 * h, v, np.nan)




# %% [7b] MARKET STATE FILTER (OBS-001 _dlm_pass, unchanged)
def _dlm_pass(Y, delta, t_end):
    """Discount local linear trend (level, slope) with an unknown, slowly varying observation variance (West and
    Harrison), one discount for every observable. Innovations beyond K['clip'] standard deviations are clipped for
    the update and recorded as events. Missing values: prediction only. Filtered forward, never smoothed."""
    n, M_ = Y.shape
    m0, m1 = np.full(M_, np.nan), np.zeros(M_)
    C00, C01, C11 = np.zeros(M_), np.zeros(M_), np.zeros(M_)
    S, nS = np.zeros(M_), np.zeros(M_)
    out = {k: np.full((n, M_), np.nan) for k in ("f", "Q", "e", "z", "level", "slope", "sd")}
    out["event"] = np.zeros((n, M_), bool)
    beta, clip = K["dlm_var_beta"], K["clip"]
    for t in range(t_end + 1):
        y = Y[t]
        fin = np.isfinite(y)
        new = fin & ~np.isfinite(m0)
        if new.any():
            a_ = np.abs(y[new])
            m0[new], m1[new] = y[new], 0.0
            C00[new], C01[new], C11[new] = (a_ * 0.5 + 1e-6) ** 2, 0.0, (a_ * 0.05 + 1e-7) ** 2
            S[new], nS[new] = (a_ * 0.05 + 1e-6) ** 2, 1.0
        live = np.isfinite(m0)
        a0, a1 = m0 + m1, m1.copy()
        R00 = (C00 + 2 * C01 + C11) / delta
        R01 = (C01 + C11) / delta
        R11 = C11 / delta
        upd = fin & live & ~new
        Q = R00 + S
        e = y - a0
        with np.errstate(all="ignore"):
            z = e / np.sqrt(Q)
        out["f"][t] = np.where(live & ~new, a0, np.nan)
        out["Q"][t] = np.where(live & ~new, Q, np.nan)
        out["e"][t] = np.where(upd, e, np.nan)
        out["z"][t] = np.where(upd, z, np.nan)
        out["event"][t] = upd & (np.abs(z) > clip)
        u = np.nonzero(upd)[0]
        if len(u):
            sq = np.sqrt(Q[u])
            ec = np.clip(e[u], -clip * sq, clip * sq)
            nS[u] = beta * nS[u] + 1
            Snew = np.maximum(S[u] + (S[u] / nS[u]) * (ec * ec / Q[u] - 1), 1e-16)
            A0, A1 = R00[u] / Q[u], R01[u] / Q[u]
            r = Snew / S[u]
            m0[u] = a0[u] + A0 * ec
            m1[u] = a1[u] + A1 * ec
            C00[u] = r * (R00[u] - A0 * A0 * Q[u])
            C01[u] = r * (R01[u] - A0 * A1 * Q[u])
            C11[u] = r * (R11[u] - A1 * A1 * Q[u])
            S[u] = Snew
        rest = live & ~upd & ~new
        m0[rest], m1[rest] = a0[rest], a1[rest]
        C00[rest], C01[rest], C11[rest] = R00[rest], R01[rest], R11[rest]
        out["level"][t], out["slope"][t] = m0, m1
        out["sd"][t] = np.sqrt(np.maximum(C00, 0))
    return out


def dlm_run(Y, adaptive=False):
    """market state: the filtered level of each observable (fixed discount K['dlm_delta'] = 0.98; OBS-001's adaptive
    average over speeds is not used in the pilot)"""
    return _dlm_pass(Y, K["dlm_delta"], len(Y) - 1)

# %% [8] OBSERVATION RECORD: what was known at each date (B, C, D), and what happened afterwards (A)
# Label of every variable: O observed, D derived mathematically from observations, M model-dependent estimate, X proxy
VARS = {
    # starting conditions (matching covariates)
    "E63": ("D", "63-session own relative energy (market and sector removed, robust standardised sum / sqrt 63)"),
    "vol": ("M", "log annualised residual volatility (robust Kalman)"),
    "size": ("O", "log 20-session average dollar volume"),
    "beta": ("M", "market loading (robust Kalman, predictive)"),
    "dist_high": ("O", "log close / 252-session highest close"),
    # composition of the recent relative gain
    "conc5_63": ("D", "share of the 63-session positive relative return earned on its 5 largest days"),
    "on_63": ("D", "overnight relative return over 63 sessions / (sigma sqrt 63)"),
    "id_63": ("D", "intraday relative return over 63 sessions / (sigma sqrt 63)"),
    "earn_63": ("D", "relative return on earnings-window days over 63 sessions / (sigma sqrt 63)"),
    "upfrac_63": ("D", "share of the 63 sessions with a positive relative return"),
    "run_63": ("D", "mean length of runs of positive relative returns (63 sessions)"),
    "ac1_126": ("D", "lag-1 autocorrelation of relative returns (126 sessions)"),
    "vr5_252": ("D", "variance ratio of 5-session relative returns (252 sessions)"),
    "clust_126": ("D", "volatility clustering: correlation of |relative return| with the previous day's (126)"),
    "dd_126": ("D", "largest relative pullback in 126 sessions, in units of sigma sqrt 21"),
    "newhigh_126": ("D", "share of the 126 sessions closing at a new relative high"),
    "since_high": ("D", "sessions since the 126-session relative high / 126"),
    "accel": ("D", "relative drift of the last 21 sessions minus the 42 before, in sigma per session"),
    "updvol_63": ("O", "log mean volume on positive relative days / on negative relative days (63)"),
    # energy layers and relationships
    "E21": ("D", "21-session own relative energy"), "E126": ("D", "126-session own relative energy"),
    "E252": ("D", "252-session own relative energy"),
    "EP63": ("M", "63-session peer-layer energy (mean standardised move of the 10 peers)"),
    "EU63": ("M", "63-session idiosyncratic energy (own move after the peer layer)"),
    "tMS": ("M", "drift filter t-statistic of the own relative move (local level, discount 0.99)"),
    "coh": ("M", "peer cohesion: mean shrunk correlation with the 10 peers (126 sessions)"),
    "dcoh63": ("M", "change in peer cohesion over 63 sessions (negative: decoupling)"),
    "peer_breadth": ("D", "share of the 10 peers with positive 63-session own energy"),
    "lead_gap": ("D", "own 63-session energy minus the peers' mean (positive: the stock leads its group)"),
    "peers_prior": ("D", "peers' mean 21-session energy 21 sessions ago (did the group move first?)"),
    "dn_asym": ("D", "market loading on market-down days minus on up days (252 sessions)"),
    # liquidity and pressure (proxies, never verified flows)
    "abvol": ("X", "log 20 / 120-session dollar volume (abnormal activity)"),
    "amihud": ("X", "log Amihud price impact, 20 sessions"),
    "press": ("X", "close-location value weighted by volume, 21 sessions (buying/selling pressure proxy)"),
    "jumps63": ("D", "number of 4-sigma relative moves in 63 sessions"),
}
MECH = [v for v in VARS if v not in ("E63", "vol", "size", "beta", "dist_high")]
CORE = ["conc5_63", "on_63", "earn_63", "newhigh_126", "dd_126", "accel", "updvol_63", "E126", "EP63", "EU63", "coh",
        "dcoh63", "peer_breadth", "lead_gap", "abvol", "press"]


def _cum(x):
    return np.nancumsum(x, axis=0)


def obs_features(S, A, EW, t, cols):
    """state of the rel columns `cols` at session t from data up to and including t (dict of arrays)"""
    relc = S["relc"]
    J = relc[cols]
    n = len(cols)
    sig = S["sig_ff"][t, cols]
    f = {}
    with np.errstate(all="ignore"):
        f["E63"] = energy(S, "MS", 63, t, cols)
        for h in (21, 126, 252):
            f[f"E{h}"] = energy(S, "MS", h, t, cols)
        f["EP63"], f["EU63"] = energy(S, "P", 63, t, cols), energy(S, "U", 63, t, cols)
        f["tMS"] = S["tMS"][t, cols]
        f["vol"] = np.log(sig * np.sqrt(252))
        c = A["C"][max(0, t - 251):t + 1, J].astype(float)
        f["dist_high"] = np.log(c[-1] / np.nanmax(c, axis=0))
        v = np.where(A["REAL"][max(0, t - 19):t + 1, J], A["C"][max(0, t - 19):t + 1, J] * A["V"][max(0, t - 19):t + 1, J], np.nan)
        f["size"] = np.log(np.nanmean(v, axis=0))
        f["beta"] = S["beta_ff"][t, cols]
        z = S["z"].astype(float)
        Z63 = z[t - 62:t + 1, cols]
        Zf = np.nan_to_num(Z63)
        pos = np.where(Zf > 0, Zf, 0.0)
        top5 = -np.sort(-pos, axis=0)[:5].sum(0)
        f["conc5_63"] = np.where(pos.sum(0) > 0, top5 / np.maximum(pos.sum(0), 1e-12), np.nan)
        zon = np.nan_to_num(S["z_on"][t - 62:t + 1, cols].astype(float))
        sc = sig * np.sqrt(63)
        f["on_63"] = zon.sum(0) / sc
        f["id_63"] = (Zf.sum(0) - zon.sum(0)) / sc
        we = EW[t - 62:t + 1, J]
        ew = (we >= 0) & (we <= t)                          # only earnings windows that had ended by the close of t
        f["earn_63"] = np.where(ew.any(0), (Zf * ew).sum(0) / sc, 0.0) if S.get("EW_ok") else np.full(n, np.nan)
        fin = np.isfinite(Z63)
        f["upfrac_63"] = np.where(fin.sum(0) >= 40, (Z63 > 0).sum(0) / np.maximum(fin.sum(0), 1), np.nan)
        up = (Zf > 0).astype(int)
        starts = np.vstack([up[:1], (up[1:] == 1) & (up[:-1] == 0)]).sum(0)
        f["run_63"] = np.where(starts > 0, up.sum(0) / np.maximum(starts, 1), 0.0)
        Z126 = np.nan_to_num(z[t - 125:t + 1, cols])
        a, b = Z126[1:], Z126[:-1]
        am, bm = a - a.mean(0), b - b.mean(0)
        f["ac1_126"] = (am * bm).sum(0) / np.sqrt((am * am).sum(0) * (bm * bm).sum(0))
        aa, ab_ = np.abs(a) - np.abs(a).mean(0), np.abs(b) - np.abs(b).mean(0)
        f["clust_126"] = (aa * ab_).sum(0) / np.sqrt((aa * aa).sum(0) * (ab_ * ab_).sum(0))
        X = np.cumsum(Z126, axis=0)
        runmax = np.maximum.accumulate(X, axis=0)
        f["dd_126"] = (runmax - X).max(0) / (sig * np.sqrt(21))
        f["newhigh_126"] = (X >= runmax - 1e-12).mean(0)
        f["since_high"] = (125 - np.argmax(X, axis=0)) / 126.0
        f["accel"] = (Z126[-21:].mean(0) - Z126[-63:-21].mean(0)) / sig
        Z252 = np.nan_to_num(z[t - 251:t + 1, cols])
        s5 = pd.DataFrame(Z252).rolling(5).sum().to_numpy()[4:]
        f["vr5_252"] = np.nanvar(s5, axis=0) / (5 * np.var(Z252, axis=0))
        vv = np.where(A["REAL"][t - 62:t + 1, J], A["V"][t - 62:t + 1, J].astype(float), np.nan)
        upv = np.nanmean(np.where(Z63 > 0, vv, np.nan), axis=0)
        dnv = np.nanmean(np.where(Z63 < 0, vv, np.nan), axis=0)
        f["updvol_63"] = np.log(upv / dnv)
        coh = S["COH"]
        f["coh"] = coh[t, cols].astype(float)
        f["dcoh63"] = coh[t, cols].astype(float) - coh[t - 63, cols].astype(float)
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        e63_all = energy(S, "MS", 63, t, np.arange(len(relc)))
        e21_prev = energy(S, "MS", 21, t - 21, np.arange(len(relc)))
        if k >= 0:
            pe = S["PEER_SETS"][k][cols]                       # peers in force at t (decided at the last weekly update)
            okp = pe >= 0
            pv = np.where(okp, e63_all[np.maximum(pe, 0)], np.nan)
            f["peer_breadth"] = np.where(okp.sum(1) >= 5, np.nansum(pv > 0, axis=1) / np.maximum(np.isfinite(pv).sum(1), 1), np.nan)
            f["lead_gap"] = f["E63"] - np.nanmean(pv, axis=1)
            pp = np.where(okp, e21_prev[np.maximum(pe, 0)], np.nan)
            f["peers_prior"] = np.nanmean(pp, axis=1)
        else:
            f["peer_breadth"] = f["lead_gap"] = f["peers_prior"] = np.full(n, np.nan)
        lr = S["lr"][t - 251:t + 1, J].astype(float)
        fm = S["fM"][t - 251:t + 1]
        dn, upm = (fm < 0) & np.isfinite(fm), (fm > 0) & np.isfinite(fm)
        lrn = np.nan_to_num(lr)
        bd = (lrn[dn] * fm[dn][:, None]).sum(0) / max((fm[dn] ** 2).sum(), 1e-12)
        bu = (lrn[upm] * fm[upm][:, None]).sum(0) / max((fm[upm] ** 2).sum(), 1e-12)
        f["dn_asym"] = bd - bu
        f["abvol"], f["amihud"] = S["dv_ratio_l"][t, cols].astype(float), S["amihud_l"][t, cols].astype(float)
        f["press"], f["jumps63"] = S["pressure"][t, cols].astype(float), S["jumps63"][t, cols].astype(float)
    return f


def outcomes(S, A, cal, t, cols):
    """realised paths after t (sessions t+1..t+h) for each horizon: relative return with the loadings fixed at t,
    raw return, relative drawdown, best and worst relative excursion, raw drawdown, delisting; complete flag"""
    relc = S["relc"]
    J = relc[cols]
    T = len(cal)
    H = max(OUT_H)
    hi = min(t + H, T - 1)
    L = np.log(A["C"][t:hi + 1, J].astype(float))
    fin = np.isfinite(L)
    last = np.where(fin.any(0), fin.shape[0] - 1 - np.argmax(fin[::-1], axis=0), 0)
    dl = S.get("DLROW")
    if dl is not None:                                  # a QC delisting event inside the window ends the path there
        ev = dl[J]
        evk = np.where((ev > t) & (ev <= hi), ev - t, 10 ** 6)
        last = np.minimum(last, evk)
        L = np.where(np.arange(L.shape[0])[:, None] <= last[None, :], L, np.nan)
    Lf = pd.DataFrame(L).ffill().to_numpy()
    cfm = np.cumsum(np.nan_to_num(S["fM"]))
    cfs = np.cumsum(S["FSEC"], axis=0)
    sec = S["SEC"][t, J].astype(int)
    b, c = np.nan_to_num(S["beta_ff"][t, cols], nan=1.0), np.nan_to_num(S["cload_ff"][t, cols])
    rr = np.minimum(np.arange(hi - t + 1)[:, None], last[None, :])      # factor paths stop when the name stops trading
    fmp = cfm[t + rr] - cfm[t]
    fsp = cfs[t + rr, sec[None, :]] - cfs[t, sec][None, :]
    rel = (Lf - Lf[0]) - b * fmp - c * fsp
    raw = Lf - Lf[0]
    out = {}
    for h in OUT_H:
        k = min(h, hi - t)
        seg_rel, seg_raw = rel[:k + 1], raw[:k + 1]
        rm = np.maximum.accumulate(seg_rel, axis=0)
        rpm = np.maximum.accumulate(seg_raw, axis=0)
        ended = last < k                                       # the name stopped trading inside the window
        complete = (t + h <= T - 1) | ended
        out[h] = dict(rel=seg_rel[-1], raw=seg_raw[-1], reldd=(rm - seg_rel).max(0), mfe=seg_rel.max(0), mae=seg_rel.min(0),
                      rawdd=1 - np.exp(-(rpm - seg_raw).max(0)), delisted=ended, complete=complete)
    return out


def observation_record(S, A, U, cal, EW):
    """one row per (weekly observation date, study-population name): states at the date and realised outcomes"""
    relc = S["relc"]
    T = len(cal)
    wk = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    lo, hi = pd.Timestamp(OBS_FROM), pd.Timestamp(OBS_TO)
    dates = [int(t) for t in wk if lo <= cal[t] <= hi and t >= 260]
    cnt_obs = np.cumsum(np.isfinite(S["z"]), axis=0)
    rows = []
    t0 = _time.time()
    for n_d, t in enumerate(dates):
        J = relc
        with np.errstate(all="ignore"):
            dv20 = np.nanmean(np.where(A["REAL"][t - 19:t + 1, J], A["C"][t - 19:t + 1, J] * A["V"][t - 19:t + 1, J], np.nan), axis=0)
        ok = (S["OBS"][t, J] & (S["PRC"][t, J] >= MIN_PRICE) & (dv20 >= MIN_DV) & (cnt_obs[t] >= MIN_HIST) &
              np.isfinite(S["sig_ff"][t]) & np.isfinite(A["C"][t, J]))
        cols = np.nonzero(ok)[0]
        if not len(cols):
            continue
        f = obs_features(S, A, EW, t, cols)
        o = outcomes(S, A, cal, t, cols)
        D = pd.DataFrame(f)
        D.insert(0, "col", cols)
        D.insert(0, "t", t)
        D["sector"] = S["SEC"][t, relc[cols]]
        D["in_rel"] = S["REL"][t, relc[cols]]
        D["in_trade"] = S["TRD"][t, relc[cols]]
        D["rel63_past"] = np.nansum(S["z"][t - 62:t + 1, cols].astype(float), axis=0)
        D["sig_t"] = S["sig_ff"][t, cols]
        for h, d in o.items():
            for k_, v_ in d.items():
                D[f"{k_}_{h}"] = v_
        rows.append(D)
        if n_d % 26 == 0:
            el = _time.time() - t0
            print(f"   {cal[t].date()}: {len(cols):,} names observed ({el:.0f}s, about {el / (n_d + 1) * (len(dates) - n_d - 1):.0f}s left)")
    R = pd.concat(rows, ignore_index=True)
    R["date"] = cal[R["t"].to_numpy()]
    R["month"] = R["date"].dt.to_period("M").astype(str)
    R["period"] = np.where(R["date"].dt.year <= 2000, "1999-2000", np.where(R["date"].dt.year <= 2002, "2001-2002", "2003"))
    lev, sd = S["m_level"], None
    for nm, k in (("m_vol", 1), ("m_breadth", 2), ("m_corr", 5)):
        x = pd.Series(lev[:, k])
        q1 = x.expanding(min_periods=250).quantile(1 / 3).to_numpy()
        q2 = x.expanding(min_periods=250).quantile(2 / 3).to_numpy()
        tt = R["t"].to_numpy()
        lab = np.where(lev[tt, k] <= q1[tt], "low", np.where(lev[tt, k] <= q2[tt], "mid", "high")).astype(object)
        lab[~(np.isfinite(q1[tt]) & np.isfinite(q2[tt]) & np.isfinite(lev[tt, k]))] = None   # not enough history yet
        R[nm] = lab
    print(f"Observation record: {len(R):,} rows on {R['t'].nunique()} weekly dates; {R['col'].nunique():,} names; complete "
          f"252-session outcomes {R['complete_252'].mean():.3f}; delisted within 252 sessions {R['delisted_252'].mean():.4f}")
    return R


# %% [9] RETROSPECTIVE TREND-EPISODE RECORD (describes what happened; never an input to a state)
def episodes(S, A, cal, theta):
    """Swings of each stock's cumulative relative path X (sum of the robust-Kalman relative returns) with a reversal
    threshold of theta x sigma x sqrt(21) (sigma: the stock's own residual volatility at the extreme). An upswing runs from
    a confirmed trough to the peak before a confirmed reversal. Trend episode: at least EP_MIN_LEN sessions and a gain of at
    least two thresholds; otherwise a failed start. Phases inside a trend episode (21-session slope against the
    episode's average slope): acceleration (>1.5x), consolidation (|slope| < 0.25x), pullback (more than one 21-session
    sigma below the episode's running peak), advance (the rest); deterioration: the decline from the peak to confirmation."""
    z = np.nan_to_num(S["z"].astype(float))
    sig = S["sig_ff"]
    T, Nr = z.shape
    X = np.cumsum(z, axis=0)
    rows = []
    for j in range(Nr):
        valid = np.nonzero(np.isfinite(sig[:, j]) & np.isfinite(S["z"][:, j]))[0]
        if len(valid) < 300:
            continue
        a0 = valid[0]
        x, s = X[:, j], sig[:, j]
        mode, ext_i, ext_v = 0, a0, x[a0]
        trough_i = a0
        for t in range(a0 + 1, valid[-1] + 1):
            if not np.isfinite(s[t]):
                continue
            thr = theta * s[ext_i] * np.sqrt(21) if np.isfinite(s[ext_i]) else theta * s[t] * np.sqrt(21)
            if mode >= 0:                                   # in an upswing (or undecided): track the peak
                if x[t] > ext_v:
                    ext_i, ext_v = t, x[t]
                elif ext_v - x[t] >= thr:                   # reversal confirmed: the upswing trough_i -> ext_i is complete
                    if mode == 1:
                        rows.append((j, trough_i, ext_i, t, x[ext_i] - x[trough_i], thr))
                    mode, trough_i, ext_i, ext_v = -1, t, t, x[t]
            if mode == -1:                                  # in a downswing: track the trough
                if x[t] < ext_v:
                    ext_i, ext_v = t, x[t]
                elif x[t] - ext_v >= thr:
                    mode, trough_i = 1, ext_i
                    ext_i, ext_v = t, x[t]
            if mode == 0 and x[t] - x[a0] >= thr:
                mode, trough_i = 1, a0
        if mode == 1:                                       # an upswing still running when the data (or the name) ends
            rows.append((j, trough_i, ext_i, -1, x[ext_i] - x[trough_i], theta * s[ext_i] * np.sqrt(21)))
    E = pd.DataFrame(rows, columns=["col", "start", "peak", "confirm", "gain", "thr"])
    E["open"] = E["confirm"] < 0
    E.loc[E["open"], "confirm"] = E.loc[E["open"], "peak"]
    if not len(E):
        return E
    E["dur"] = E["peak"] - E["start"]
    E["trend"] = (E["dur"] >= EP_MIN_LEN) & (E["gain"] >= 2 * E["thr"])
    C = A["C"][:, S["relc"]].astype(float)
    acc, con, pb, adv, npb, mpb, rawr = ([] for _ in range(7))
    for r in E.itertuples():
        seg = X[r.start:r.peak + 1, r.col]
        L = len(seg)
        rawr.append(np.log(C[r.peak, r.col] / C[r.start, r.col]) if C[r.start, r.col] > 0 else np.nan)
        if L < 22:
            acc.append(np.nan); con.append(np.nan); pb.append(np.nan); adv.append(np.nan); npb.append(0); mpb.append(np.nan)
            continue
        avg = (seg[-1] - seg[0]) / (L - 1)
        sl = np.r_[np.full(21, np.nan), (seg[21:] - seg[:-21]) / 21]
        s21 = sig[r.start:r.peak + 1, r.col] * np.sqrt(21)
        dd = np.maximum.accumulate(seg) - seg
        is_pb = dd > s21
        is_acc = ~is_pb & (sl > 1.5 * avg)
        is_con = ~is_pb & ~is_acc & (np.abs(sl) < 0.25 * abs(avg))
        okk = np.isfinite(sl)
        acc.append(is_acc[okk].mean()); con.append(is_con[okk].mean()); pb.append(is_pb[okk].mean())
        adv.append(1 - acc[-1] - con[-1] - pb[-1])
        npb.append(int(((is_pb[1:]) & (~is_pb[:-1])).sum()))
        mpb.append(float((dd / s21).max()))
    E["raw"], E["acc"], E["cons"], E["pullback"], E["advance"] = rawr, acc, con, pb, adv
    E["n_pullbacks"], E["max_pullback_sig"] = npb, mpb
    E["deterioration"] = E["confirm"] - E["peak"]
    E["theta"] = theta
    return E


# %% [10] OUTCOME CLASSES, UNCERTAINTY, COMPARISONS
def classify(R, q_em=EMERGING_Q, q_tr=TREND_Q):
    """within each observation date, on returns in units of each stock's own sigma (so the labels do not simply pick
    volatile stocks): emerging = top (1 - q_em) of the trailing 63-session relative return; for each horizon, trend =
    realised relative return in the top (1 - q_tr) with a relative drawdown of at most TREND_DD of the gain; fail =
    below the median. Ranks use complete outcomes only. Severe drawdown stays in raw price terms (a 30% loss)."""
    sc = R["sig_t"]                                         # every rank uses returns in units of the stock's own sigma
    e = R["rel63_past"] / (sc * np.sqrt(63))
    em = e >= e.groupby(R["t"]).transform(lambda x: x.quantile(q_em))
    out = {"emerging": em.to_numpy()}
    for h in (63, 189, 252):
        ok = R[f"complete_{h}"].to_numpy(bool)
        v = (R[f"rel_{h}"] / (sc * np.sqrt(h))).where(ok)
        gq = v.groupby(R["t"])
        hi = gq.transform(lambda x: x.quantile(q_tr))
        md = gq.transform("median")
        tr = (v >= hi) & (R[f"reldd_{h}"] <= TREND_DD * R[f"rel_{h}"].clip(lower=0))
        out[f"trend_{h}"] = np.where(ok, tr.to_numpy(), np.nan)
        out[f"fail_{h}"] = np.where(ok, (v < md).to_numpy(), np.nan)
        out[f"severe_{h}"] = np.where(ok, (R[f"rawdd_{h}"] >= SEVERE_DD).to_numpy(), np.nan)
    return out


def within_date_tercile(R, var, mask, by_vol=True):
    """L (0) / M (1) / H (2) of var within each date among rows in mask, and (by_vol) within each date's volatility
    tercile, so a variable that merely tracks volatility cannot create a difference. A variable where more than 30% of
    the rows share one value (mostly zero) is split into L = that value and H = above it instead."""
    x = R[var].where(mask)
    keys = [R["t"]]
    if by_vol:
        vt = R["vol"].where(mask).groupby(R["t"]).rank(pct=True)
        keys.append(np.where(vt.isna(), -1, np.minimum((vt * 3).astype(float).fillna(0).astype(int), 2)))
    xv = x.dropna()
    if len(xv) and xv.value_counts().iloc[0] > 0.3 * len(xv):
        mode_v = xv.value_counts().index[0]
        return np.where(x.isna(), np.nan, np.where(x <= mode_v, 0, 2))
    pr = x.groupby(keys).rank(pct=True)
    return np.where(pr.isna(), np.nan, np.where(pr <= 1 / 3, 0, np.where(pr <= 2 / 3, 1, 2)))


def boot_means(month, groups, y, B=BOOT, seed=SEED, block=1):
    """means of y per group; bootstrap by moving blocks of `block` consecutive calendar months (set to at least the
    outcome horizon, so overlapping outcome windows are resampled together). Returns (groups, means, counts, replicate
    means); a replicate without rows for a group gives NaN, never 0."""
    ok = np.isfinite(y) & pd.notna(groups)
    mo, gr, yy = np.asarray(month)[ok], np.asarray(groups)[ok], np.asarray(y, float)[ok]
    if not len(yy):
        return np.array([]), np.array([]), np.array([]), np.zeros((B, 0))
    um, im = np.unique(mo, return_inverse=True)
    ug, ig = np.unique(gr, return_inverse=True)
    Sm = np.zeros((len(um), len(ug)))
    Nm = np.zeros((len(um), len(ug)))
    np.add.at(Sm, (im, ig), yy)
    np.add.at(Nm, (im, ig), 1)
    mean = Sm.sum(0) / np.maximum(Nm.sum(0), 1)
    rng = np.random.default_rng(seed)
    # calendar position of each month present, so blocks are consecutive months (circular over the sample)
    per = pd.PeriodIndex(um, freq="M")
    pos = (per.year * 12 + per.month).to_numpy()
    pos = pos - pos.min()
    span = int(pos.max()) + 1
    L = max(1, min(int(block), span))
    nb = int(np.ceil(span / L))
    W = np.zeros((B, len(um)))
    pidx = {p: k for k, p in enumerate(pos)}
    for b in range(B):
        for st in rng.integers(0, span, nb):
            for p in range(st, st + L):
                k = pidx.get(p % span)
                if k is not None:
                    W[b, k] += 1
    den = W @ Nm
    with np.errstate(invalid="ignore", divide="ignore"):
        bm = np.where(den > 0, (W @ Sm) / np.where(den > 0, den, 1), np.nan)
    return ug, mean, Nm.sum(0), bm


def diff_ci(ug, bm, mean, a, b):
    """mean[b] - mean[a] and its 90% month-bootstrap interval"""
    ia, ib = list(ug).index(a), list(ug).index(b)
    d = bm[:, ib] - bm[:, ia]
    return mean[ib] - mean[ia], np.nanquantile(d, 0.05), np.nanquantile(d, 0.95)


def fmt_ci(d, lo, hi, pct=False):
    if not np.isfinite(d):
        return ""
    f = (lambda v: f"{v * 100:+.1f}") if pct else (lambda v: f"{v:+.3f}")
    star = "*" if (lo > 0 or hi < 0) else " "
    return f"{f(d)} [{f(lo)},{f(hi)}]{star}"


def t_conditional(R, C):
    """T4: conditional 3, 9 and 12 month outcomes of emerging stocks by each mechanism (within-date terciles)"""
    banner("T4  CONDITIONAL OUTCOMES OF EMERGING STOCKS BY MECHANISM (terciles L / H within each date and volatility tercile; 90% "
           "intervals from blocks of consecutive months as long as the horizon; * interval excludes 0)")
    em = C["emerging"].astype(bool)
    rows, sign_rows = [], []
    for v in MECH:
        g = within_date_tercile(R, v, em)
        if np.isfinite(g).sum() < 300:
            continue
        r = dict(variable=v, kind=VARS[v][0], n=int(np.isfinite(g).sum()))
        for h in (63, 189, 252):
            ug, m, n_, bm = boot_means(R["month"], g, C[f"trend_{h}"], block=h // 21)
            if 0 in ug and 2 in ug:
                r[f"P(trend{h}) L"] = m[list(ug).index(0)]
                r[f"P(trend{h}) H"] = m[list(ug).index(2)]
                r[f"H-L trend{h} (pp)"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)
        for key, lab, pct in (("fail_252", "H-L fail252 (pp)", True), ("severe_252", "H-L severe dd252 (pp)", True)):
            ug, m, n_, bm = boot_means(R["month"], g, C[key], block=12)
            if 0 in ug and 2 in ug:
                r[lab] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=pct)
        ok = R["complete_252"].to_numpy(bool)
        ug, m, n_, bm = boot_means(R["month"], np.where(ok, g, np.nan), R["rel_252"].to_numpy(), block=12)
        if 0 in ug and 2 in ug:
            r["mean rel252 L"], r["mean rel252 H"] = m[list(ug).index(0)], m[list(ug).index(2)]
            r["H-L rel252"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2))
        rows.append(r)
        sr = dict(variable=v)
        for p in ("1999-2000", "2001-2002", "2003"):
            msk = (R["period"] == p).to_numpy()
            ug, m, n_, bm = boot_means(R["month"][msk], g[msk], C["trend_189"][msk], block=9)
            if 0 in ug and 2 in ug:
                d, lo, hi = diff_ci(ug, bm, m, 0, 2)
                sr[p] = fmt_ci(d, lo, hi, pct=True)
                sr[p + "_d"], sr[p + "_sig"] = d, (lo > 0 or hi < 0)
        sign_rows.append(sr)
    T = pd.DataFrame(rows).set_index("variable")
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    S_ = pd.DataFrame(sign_rows).set_index("variable")
    print("\nH-L difference in P(trend over 189 sessions) by period (percentage points):")
    print(S_[[c for c in ("1999-2000", "2001-2002", "2003") if c in S_.columns]].to_string())
    return T, S_


def matched_pairs(R, C, h):
    """each trend-h emerging row matched to the nearest fail-h emerging row on the same date (same sector when one is
    within the caliper), on the standardised starting conditions E63, vol, size, beta, dist_high (Euclidean, caliper 1.0)"""
    em = C["emerging"].astype(bool)
    tr, fl = C[f"trend_{h}"] == 1, C[f"fail_{h}"] == 1
    cov = ["E63", "vol", "size", "beta", "dist_high"]
    pairs = []
    for t, idx in R.index[em].groupby(R["t"][em]).items():
        sub = R.loc[idx, cov]
        mu, sd = sub.mean(), sub.std().replace(0, np.nan)
        Zs = ((sub - mu) / sd).to_numpy()
        ti = np.array([i for k, i in enumerate(idx) if tr[i]])
        fi = np.array([i for k, i in enumerate(idx) if fl[i]])
        if not len(ti) or not len(fi):
            continue
        pos = {i: k for k, i in enumerate(idx)}
        Zt, Zf = Zs[[pos[i] for i in ti]], Zs[[pos[i] for i in fi]]
        okt, okf = np.isfinite(Zt).all(1), np.isfinite(Zf).all(1)
        ti, Zt, fi, Zf = ti[okt], Zt[okt], fi[okf], Zf[okf]
        if not len(ti) or not len(fi):
            continue
        D = np.sqrt(((Zt[:, None, :] - Zf[None, :, :]) ** 2).sum(2))
        st, sf = R["sector"].to_numpy()[ti], R["sector"].to_numpy()[fi]
        same = st[:, None] == sf[None, :]
        Dsame = np.where(same, D, np.inf)
        for a in range(len(ti)):
            k = int(np.argmin(Dsame[a]))
            if Dsame[a, k] <= 1.0:
                pairs.append((ti[a], fi[k], 1))
                continue
            k = int(np.argmin(D[a]))
            if D[a, k] <= 1.0:
                pairs.append((ti[a], fi[k], 0))
    return pd.DataFrame(pairs, columns=["i_trend", "i_fail", "same_sector"]), cov


def t_matched(R, C):
    """T5: what differed between matched trend and fail stocks that looked alike at the same date"""
    banner("T5  MATCHED COMPARISON: emerging stocks alike at the same date (momentum, volatility, size, beta, distance from "
           "high, sector) that later trended against those that failed")
    em = C["emerging"].astype(bool)
    out = {}
    for h in (63, 189, 252):
        Pp, cov = matched_pairs(R, C, h)
        if len(Pp) < 50:
            print(f"h={h}: only {len(Pp)} pairs; skipped")
            continue
        sd_all = R.loc[em, MECH + cov].std()
        bal = {c: ((R.loc[Pp["i_trend"], c].to_numpy() - R.loc[Pp["i_fail"], c].to_numpy()).mean() / sd_all[c]) for c in cov}
        rows = []
        mo = R["month"].to_numpy()[Pp["i_trend"].to_numpy()]
        for v in MECH:
            d = (R.loc[Pp["i_trend"], v].to_numpy() - R.loc[Pp["i_fail"], v].to_numpy()) / sd_all[v]
            ug, m, n_, bm = boot_means(mo, np.zeros(len(d)), d, block=h // 21)
            if not len(m):
                continue
            row = dict(variable=v, kind=VARS[v][0], pairs=int(n_[0]), std_diff=fmt_ci(m[0], np.nanquantile(bm[:, 0], 0.05),
                                                                                    np.nanquantile(bm[:, 0], 0.95)))
            for p in ("1999-2000", "2001-2002", "2003"):
                msk = R["period"].to_numpy()[Pp["i_trend"].to_numpy()] == p
                row[p] = np.nanmean(d[msk]) if msk.sum() >= 20 else np.nan
            row["_d"], row["_lo"], row["_hi"] = m[0], np.nanquantile(bm[:, 0], 0.05), np.nanquantile(bm[:, 0], 0.95)
            rows.append(row)
        T = pd.DataFrame(rows).set_index("variable").sort_values("_d")
        print(f"\nHorizon {h} sessions: {len(Pp):,} pairs ({Pp['same_sector'].mean():.0%} same sector). Balance after matching "
              f"(standardised trend minus fail): " + ", ".join(f"{k} {v:+.2f}" for k, v in bal.items()))
        print(T.drop(columns=["_d", "_lo", "_hi"]).to_string(float_format=lambda x: f"{x:+.3f}"))
        out[h] = T
    print("\nstd_diff: trend minus fail in units of the variable's standard deviation among emerging stocks, 90% month-bootstrap "
          "interval. A difference here is what separated alike stocks before their paths diverged; it is not yet a "
          "trading signal (no costs, no timing test beyond the observation date).")
    return out


INTERACTIONS = [("conc5_63", "press", "gain concentration x pressure"), ("newhigh_126", "abvol", "steady new highs x abnormal activity"),
                ("E126", "peer_breadth", "own energy x peer breadth"), ("EU63", "EP63", "idiosyncratic x peer energy"),
                ("earn_63", "newhigh_126", "earnings-driven gain x steady accumulation"), ("dd_126", "dcoh63", "pullback depth x decoupling"),
                ("lead_gap", "peers_prior", "leading the group x group moved first")]


def t_interactions(R, C):
    banner("T6  INTERACTIONS among emerging stocks: P(trend over 189 sessions) in the four corners (within-date terciles L/H); "
           "interaction = (HH - HL) - (LH - LL)")
    em = C["emerging"].astype(bool)
    rows = []
    for a, b, lab in INTERACTIONS:
        ga, gb = within_date_tercile(R, a, em), within_date_tercile(R, b, em)
        cell = np.where((ga == 0) & (gb == 0), "LL", np.where((ga == 0) & (gb == 2), "LH", np.where((ga == 2) & (gb == 0), "HL",
                        np.where((ga == 2) & (gb == 2), "HH", None))))
        cell = np.where(pd.isna(cell), None, cell)
        ug, m, n_, bm = boot_means(R["month"], cell, C["trend_189"], block=9)
        if len(ug) < 4:
            continue
        ix = {k: list(ug).index(k) for k in ug}
        inter = (bm[:, ix["HH"]] - bm[:, ix["HL"]]) - (bm[:, ix["LH"]] - bm[:, ix["LL"]])
        val = (m[ix["HH"]] - m[ix["HL"]]) - (m[ix["LH"]] - m[ix["LL"]])
        rows.append(dict(interaction=lab, A=a, B=b, LL=m[ix["LL"]], LH=m[ix["LH"]], HL=m[ix["HL"]], HH=m[ix["HH"]],
                         n_min=int(n_.min()), interaction_pp=fmt_ci(val, np.nanquantile(inter, 0.05), np.nanquantile(inter, 0.95), pct=True)))
    T = pd.DataFrame(rows)
    print(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    # regime x energy
    rr = []
    for v in ("E126", "EU63", "peer_breadth", "newhigh_126", "press"):
        g = within_date_tercile(R, v, em)
        for reg in ("m_vol", "m_breadth", "m_corr"):
            for lv in ("low", "mid", "high"):
                msk = (R[reg] == lv).to_numpy()
                ug, m, n_, bm = boot_means(R["month"][msk], g[msk], C["trend_189"][msk], block=9)
                if 0 in ug and 2 in ug:
                    rr.append(dict(variable=v, regime=reg, level=lv, n=int(n_.sum()), H_minus_L_pp=fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)))
    print("\nThe same mechanism under different market conditions (OBS-001 market state, point-in-time terciles): H-L in P(trend189)")
    print(pd.DataFrame(rr).pivot_table(index=["variable", "regime"], columns="level", values="H_minus_L_pp", aggfunc="first").to_string())
    base = []
    for reg in ("m_vol", "m_breadth", "m_corr"):
        for lv in ("low", "mid", "high"):
            msk = em & (R[reg] == lv).to_numpy()
            base.append(dict(regime=reg, level=lv, emerging_rows=int(msk.sum()), P_trend189=np.nanmean(C["trend_189"][msk]),
                             P_fail252=np.nanmean(C["fail_252"][msk]), P_severe252=np.nanmean(C["severe_252"][msk])))
    print("\nBase rates of emerging stocks by market condition:")
    print(pd.DataFrame(base).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    return T


def t_propagation(R, S, cal):
    """T7: does an impulse in one stock reach its peers? Impulse: top-decile 21-session own energy in U_rel on a date.
    Followers: its current peers that are not impulses themselves. Their realised relative return over the next 21 and 63
    sessions is compared with placebo followers drawn at random from U_rel on the same date, from the follower's own size
    tercile and own 21-session energy tercile, never an impulse name (so short-term reversal cannot create the gap)."""
    banner("T7  PROPAGATION: realised relative return of an impulse stock's peers against placebo names of the same size and "
           "recent energy")
    rng = np.random.default_rng(SEED + 5)
    rows = []
    for t, D in R.groupby("t"):
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        if k < 0:
            continue
        peers = S["PEER_SETS"][k]
        q = D["E21"].quantile(0.9)
        imp = D[(D["E21"] >= q) & D["in_rel"]]
        if not len(imp):
            continue
        pos = dict(zip(D["col"], D.index))
        imp_cols = set(imp["col"])
        def terc(x):
            pr = x.rank(pct=True)
            return np.where(pr.isna(), -1, np.minimum((pr * 3).fillna(0).astype(int), 2))
        size_t, e21_t = terc(D["size"]), terc(D["E21"])
        size_of = dict(zip(D["col"], size_t))
        e21_of = dict(zip(D["col"], e21_t))
        not_imp = ~D["col"].isin(imp["col"]).to_numpy()
        pool_by = {(s_, e_): D.index[(size_t == s_) & (e21_t == e_) & D["in_rel"].to_numpy() & not_imp].to_numpy()
                   for s_ in range(3) for e_ in range(3)}
        for r in imp.itertuples():
            fol = [p for p in peers[r.col] if p >= 0 and p in pos and p not in imp_cols]
            for p in fol:
                ip = pos[p]
                if size_of[p] < 0 or e21_of[p] < 0:
                    continue
                pl = pool_by[(size_of[p], e21_of[p])]
                pl = pl[pl != ip]
                if not len(pl):
                    continue
                ic = rng.choice(pl)
                rows.append((t, r.col, p, R.at[ip, "rel_21"], R.at[ip, "rel_63"], R.at[ic, "rel_21"], R.at[ic, "rel_63"],
                             size_of.get(r.col, 1), size_of[p], R.at[ip, "size"], R.at[ip, "complete_63"]))
    P_ = pd.DataFrame(rows, columns=["t", "leader", "follower", "f21", "f63", "p21", "p63", "lead_size", "fol_size", "fol_dv", "complete"])
    if not len(P_):
        print("no impulse events")
        return P_
    P_ = P_[P_["complete"].astype(bool)]
    P_["month"] = cal[P_["t"].to_numpy()].to_period("M").astype(str)
    out = []
    for lab, msk in (("all", np.ones(len(P_), bool)), ("large leader, smaller follower", (P_["lead_size"] == 2) & (P_["fol_size"] < 2)),
                     ("follower in the most liquid third (stale-pricing control)", P_["fol_size"] == 2),
                     ("follower in the least liquid third", P_["fol_size"] == 0)):
        sub = P_[msk.to_numpy() if hasattr(msk, "to_numpy") else msk]
        if len(sub) < 50:
            continue
        for hh in (21, 63):
            d = (sub[f"f{hh}"] - sub[f"p{hh}"]).to_numpy()
            ug, m, n_, bm = boot_means(sub["month"], np.zeros(len(d)), d, block=max(1, hh // 21))
            out.append(dict(subset=lab, horizon=hh, events=int(n_[0]), follower=sub[f"f{hh}"].mean(), placebo=sub[f"p{hh}"].mean(),
                            excess=fmt_ci(m[0], np.nanquantile(bm[:, 0], 0.05), np.nanquantile(bm[:, 0], 0.95))))
    print(pd.DataFrame(out).to_string(index=False, float_format=lambda x: f"{x:+.4f}"))
    print("excess: follower minus placebo realised relative log return (market and sector removed with loadings fixed at the "
          "date). Peers are chosen from co-movement up to the date, so a positive excess is lead-lag in residual returns; it is "
          "not proof of causation, and the stale-pricing control row should show whether illiquidity explains it.")
    return P_


def t_decoupling(R, C):
    """T8: decoupling (falling cohesion) and crowding (high cohesion, high market correlation)"""
    banner("T8  DECOUPLING AND CROWDING")
    allm = np.ones(len(R), bool)
    Cf = classify_full(R)
    g = within_date_tercile(R, "dcoh63", allm)
    ge = within_date_tercile(R, "EU63", allm)
    rows = []
    for a in (0, 1, 2):
        for b in (0, 2):
            msk = (g == a) & (ge == b)
            rows.append(dict(decoupling_tercile=["decoupled (cohesion fell most)", "middle", "converging"][a],
                             idiosyncratic_energy=["low", "high"][b // 2], rows=int(msk.sum()),
                             P_trend252_all_stocks=np.nanmean(Cf["trend_252"][msk]), mean_rel252=np.nanmean(R["rel_252"].where(R["complete_252"])[msk])))
    print("All observed stocks (not only emerging): later 12-month trend by decoupling and idiosyncratic energy")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    em = C["emerging"].astype(bool)
    gc = within_date_tercile(R, "coh", em)
    rows = []
    for a in (0, 2):
        for reg in ("low", "high"):
            msk = (gc == a) & (R["m_corr"] == reg).to_numpy()
            rows.append(dict(cohesion=["low", "high"][a // 2], market_correlation=reg, rows=int(msk.sum()),
                             P_fail252=np.nanmean(C["fail_252"][msk]), P_severe252=np.nanmean(C["severe_252"][msk]),
                             P_trend189=np.nanmean(C["trend_189"][msk])))
    print("\nEmerging stocks: crowding (cohesion with peers) under low and high market-wide correlation")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))


def classify_full(R, q_tr=TREND_Q):
    out = {}
    for h in (63, 189, 252):
        ok = R[f"complete_{h}"].to_numpy(bool)
        v = (R[f"rel_{h}"] / (R["sig_t"] * np.sqrt(h))).where(ok)
        hi = v.groupby(R["t"]).transform(lambda x: x.quantile(q_tr))
        out[f"trend_{h}"] = np.where(ok, ((v >= hi) & (R[f"reldd_{h}"] <= TREND_DD * R[f"rel_{h}"].clip(lower=0))).to_numpy(), np.nan)
    return out


def t_sensitivity(R):
    banner("T9  SENSITIVITY OF THE DEFINITIONS (emerging and trend thresholds): base rates and the direction of the core "
           "differences (trend minus fail among emerging, demeaned within date, in standard deviations)")
    rows = []
    for q in SENS_Q:
        C = classify(R, q, q)
        em = C["emerging"].astype(bool)
        r = dict(threshold=q, emerging_rows=int(em.sum()), P_trend189=np.nanmean(C["trend_189"][em]),
                 P_fail189=np.nanmean(C["fail_189"][em]))
        for v in CORE:
            x = R[v].where(em)
            xd = x - x.groupby(R["t"]).transform("mean")
            sd = x.std()
            tr, fl = C["trend_189"] == 1, C["fail_189"] == 1
            r[v] = (np.nanmean(xd[em & tr]) - np.nanmean(xd[em & fl])) / sd if sd > 0 else np.nan
        rows.append(r)
    print(pd.DataFrame(rows).set_index("threshold").T.to_string(float_format=lambda x: f"{x:+.3f}"))


# %% [11] EPISODES AND EVENT TIME
def t_episodes(EPS, cal):
    banner("T2  RETROSPECTIVE TREND-EPISODE RECORD (swings of the relative path; descriptive, uses the future)")
    rows = []
    for th, E in EPS.items():
        if not len(E):
            continue
        st = cal[np.minimum(E["start"].to_numpy(), len(cal) - 1)]
        E = E.assign(year=st.year)
        tr = E[E["trend"]]
        rows.append(dict(theta=th, upswings=len(E), trend_episodes=len(tr), trend_share=len(tr) / len(E),
                         median_duration=tr["dur"].median(), median_rel_gain=tr["gain"].median(), median_raw_return=tr["raw"].median(),
                         acceleration=tr["acc"].mean(), consolidation=tr["cons"].mean(), pullback=tr["pullback"].mean(),
                         advance=tr["advance"].mean(), pullbacks_per_episode=tr["n_pullbacks"].mean(),
                         max_pullback_sigma=tr["max_pullback_sig"].median(), deterioration_sessions=tr["deterioration"].median()))
    print(pd.DataFrame(rows).set_index("theta").T.to_string(float_format=lambda x: f"{x:.3f}"))
    print("theta: reversal threshold in units of the stock's own 21-session residual sigma. Phase shares are shares of the "
          "episode's sessions. A good definition should give similar phase structure across theta; large changes mean the "
          "episode description depends on an arbitrary threshold.")


def t_event_time(EPS, S, A, EW, cal, theta=3.0, cap=3000):
    banner(f"T3  EVENT TIME: states around the start of trend episodes against failed starts (theta {theta}); which "
           "differences appear before the start, and which only once the trend is obvious")
    E = EPS.get(theta)
    if E is None or not len(E):
        return None
    lo, hi = pd.Timestamp(OBS_FROM), pd.Timestamp(OBS_TO)
    st = cal[np.minimum(E["start"].to_numpy(), len(cal) - 1)]
    E = E[(st >= lo) & (st <= hi)].copy()
    E = E[(E["start"] + min(EVENT_OFFSETS) >= 260) & (E["start"] + max(EVENT_OFFSETS) < len(cal))]
    rng = np.random.default_rng(SEED + 9)
    parts = []
    for flag in (True, False):
        sub = E[E["trend"] == flag]
        if len(sub) > cap:
            sub = sub.iloc[np.sort(rng.choice(len(sub), cap, replace=False))]
        parts.append(sub)
    E = pd.concat(parts)
    recs = []
    for off in EVENT_OFFSETS:
        tt = (E["start"] + off).to_numpy()
        for t in np.unique(tt):
            m = tt == t
            cols = E["col"].to_numpy()[m]
            f = obs_features(S, A, EW, int(t), cols)
            for k in range(len(cols)):
                recs.append(dict(off=off, trend=bool(E["trend"].to_numpy()[m][k]),
                                 month=str(cal[E["start"].to_numpy()[m][k]].to_period("M")),
                                 **{v: f[v][k] for v in ["E63"] + CORE}))
    D = pd.DataFrame(recs)
    rows = []
    for v in ["E63"] + CORE:
        sd = D.loc[D["off"] == min(EVENT_OFFSETS), v].std()
        r = dict(variable=v)
        first = None
        for off in EVENT_OFFSETS:
            sub = D[D["off"] == off]
            ug, m, n_, bm = boot_means(sub["month"], sub["trend"].astype(int), sub[v].to_numpy(), block=3)
            if 0 in ug and 1 in ug:
                d, l, h = diff_ci(ug, bm, m, 0, 1)
                r[f"{off:+d}"] = fmt_ci(d / sd, l / sd, h / sd)
                if first is None and (l > 0 or h < 0):
                    first = off
        r["first separation"] = "" if first is None else f"{first:+d}"
        rows.append(r)
    T = pd.DataFrame(rows).set_index("variable")
    print(f"{int(E['trend'].sum()):,} trend episodes and {int((~E['trend']).sum()):,} failed starts (each capped at {cap}). Cells: "
          "trend minus failed, in standard deviations of the variable at the earliest offset, 90% interval by start month.")
    print(T.to_string())
    print("Offsets in sessions from the retrospective start (the trough). The start is only known afterwards: a separation at "
          "-21 or earlier is information that existed before the trend began; one that appears only at +21 or later is the trend "
          "itself becoming visible.")
    try:
        import matplotlib.pyplot as plt
        show = ["E63", "newhigh_126", "conc5_63", "peer_breadth", "dcoh63", "abvol"]
        fig, axes = plt.subplots(2, 3, figsize=(15, 7))
        for ax, v in zip(axes.ravel(), show):
            for flag, lab in ((True, "trend episodes"), (False, "failed starts")):
                g = D[D["trend"] == flag].groupby("off")[v].mean()
                ax.plot(g.index, g.values, marker="o", label=lab)
            ax.axvline(0, color="grey", lw=0.8)
            ax.set_title(f"{v}  ({VARS[v][0]})")
            ax.legend(fontsize=8)
        plt.suptitle("M-001: states around trend starts (sessions from the retrospective trough)")
        plt.tight_layout()
        plt.show()
    except Exception as ex:
        print(f"(figure not drawn: {type(ex).__name__})")
    return T


# %% [12] INSPECTION: individual stocks and representative trajectories
def find_col(S, U, name):
    relc = S["relc"]
    for k, j in enumerate(relc):
        if U["sids"][j] == name or U["tk"][j] == name:
            return k
    return None


def show_stock(name, date, steps=21, span=252, B=None):
    """print a stock's states every `steps` sessions from date - span to date + span, its realised path after the date,
    and its peers at the date. Usage after the run: show_stock("AAPL", "2003-06-30")."""
    B = B or M1
    S, A, U, cal, EW = B["S"], B["A"], B["U"], B["cal"], B["EW"]
    c = find_col(S, U, name)
    if c is None:
        print(f"{name}: not in the record")
        return
    t0 = int(np.searchsorted(cal.values, np.datetime64(pd.Timestamp(date)), side="right")) - 1
    j = S["relc"][c]
    rows = []
    for t in range(max(260, t0 - span), min(len(cal) - 1, t0 + span) + 1, steps):
        f = obs_features(S, A, EW, t, np.array([c]))
        r = dict(date=cal[t].date(), close=float(A["C"][t, j]), phase=PH_NAME.get(int(S["phase"][t, c]), "-"))
        r.update({v: float(f[v][0]) for v in ["E21", "E63", "E126", "EP63", "EU63", "conc5_63", "newhigh_126", "dd_126", "coh",
                                              "dcoh63", "peer_breadth", "abvol", "press"]})
        rows.append(r)
    print(f"{U['tk'][j]} ({U['sids'][j]}) around {cal[t0].date()}, every {steps} sessions:")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:+.2f}"))
    k = int(np.searchsorted(S["PEER_T"], t0, side="right")) - 1
    if k >= 0:
        pe = [p for p in S["PEER_SETS"][k][c] if p >= 0]
        e63 = energy(S, "MS", 63, t0, np.array(pe)) if pe else []
        print("peers at the date (from co-movement up to it): " + ", ".join(f"{U['tk'][S['relc'][p]]} ({e:+.2f})" for p, e in zip(pe, e63)))


def t_representative(R, C, n=3):
    banner("T10  REPRESENTATIVE TRAJECTORIES: emerging stocks that became 12-month trends and alike ones that failed")
    em = C["emerging"].astype(bool) & R["complete_252"].to_numpy(bool)
    D = R[em].assign(tr=C["trend_252"][em], fl=C["fail_252"][em])
    picks = []
    for flag, asc in (("tr", False), ("fl", True)):
        sub = D[D[flag] == 1].sort_values("rel_252", ascending=asc)
        used = set()
        for r in sub.itertuples():
            y = r.date.year
            if y in used:
                continue
            used.add(y)
            picks.append((flag, r))
            if len(used) >= n:
                break
    for flag, r in picks:
        print(f"\n{'TREND' if flag == 'tr' else 'FAILED'}: observed {r.date.date()}, realised relative return 63 / 189 / 252 sessions "
              f"{r.rel_63:+.2f} / {r.rel_189:+.2f} / {r.rel_252:+.2f}, relative drawdown {r.reldd_252:.2f}")
        show_stock(M1["U"]["sids"][M1["S"]["relc"][r.col]], str(r.date.date()), steps=42, span=210)


def t_findings(T4s, T5, legend=True):
    banner("T11  RELATIONSHIPS THAT HELD, REVERSED OR WERE NOT FOUND (from T4 by period and T5 at 189 sessions)")
    rows = []
    for v in MECH:
        r = dict(variable=v, kind=VARS[v][0])
        if v in T4s.index:
            pr = [(T4s.at[v, p + "_d"], T4s.at[v, p + "_sig"]) for p in ("1999-2000", "2001-2002", "2003")
                  if p + "_d" in T4s.columns]
            pr = [(d, sg is True or sg == 1.0) for d, sg in pr if isinstance(d, (int, float)) and np.isfinite(d)]
            if pr:
                pos_, neg_ = sum(d > 0 for d, _ in pr), sum(d < 0 for d, _ in pr)
                sp, sn = sum(d > 0 and sg for d, sg in pr), sum(d < 0 and sg for d, sg in pr)
                r["periods_+/-"] = f"{pos_}/{neg_}"
                r["significant_periods"] = sp + sn
                r["status"] = ("reversed between periods" if sp and sn else
                               "consistent and significant" if (pos_ == len(pr) or neg_ == len(pr)) and sp + sn >= 2 else
                               "not found" if sp + sn == 0 else "weak or unstable")
        if 189 in T5 and v in T5[189].index:
            lo, hi = T5[189].at[v, "_lo"], T5[189].at[v, "_hi"]
            r["matched_189"] = "separates" if (lo > 0 or hi < 0) else "no separation"
        rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False))
    if legend:
        print("\nLEGEND (kind): O observed, D derived from observations, M model-dependent estimate, X proxy (never a verified flow)")
        for v, (k, d) in VARS.items():
            print(f"   {v:13s} {k}  {d}")


# %% [13] MAIN
def t_coverage(R, C, EWcov, DL, U):
    banner("T1  COVERAGE: populations, observation rows, outcomes, delisted names, earnings dates")
    em = C["emerging"].astype(bool)
    D = R.assign(emerging=em, trend189=C["trend_189"], fail189=C["fail_189"], year=R["date"].dt.year)
    g = D.groupby("year")
    T = pd.DataFrame({"weekly_dates": g["t"].nunique(), "rows": g.size(), "names": g["col"].nunique(),
                      "in_U_rel": g["in_rel"].mean(), "in_CYP_U_trade": g["in_trade"].mean(),
                      "emerging_rows": g["emerging"].sum(), "P_trend189_emerging": g.apply(lambda x: np.nanmean(x["trend189"][x["emerging"]])),
                      "P_fail189_emerging": g.apply(lambda x: np.nanmean(x["fail189"][x["emerging"]])),
                      "complete_252": g["complete_252"].mean(), "stopped_trading_252": g["delisted_252"].mean(),
                      "rows_with_earnings_in_63": g["earn_63"].apply(lambda x: float((x.notna() & (x != 0)).mean()))})
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    print(f"Earnings dates: {EWcov}. QC delisting events for {len(DL)} securities; names that stop trading inside an outcome "
          "window keep their last price (no assumed loss) and are flagged. Intraday data are not used in M-001 (daily first).")
    MEAS["coverage"] = dict(rows=len(R), names=int(R["col"].nunique()), emerging=int(em.sum()), earnings=EWcov)


def measurements(t_total):
    banner("MEASUREMENTS")
    for lab, s, m in MEAS.get("stages", []):
        print(f"   {lab:40s} {s:9,.1f} s   {m:8,.0f} MB")
    print(f"   total {t_total:,.0f} s; peak memory {rss_mb():,.0f} MB")
    for k in ("names", "data_gaps", "coverage"):
        if k in MEAS:
            print(f"{k}: {MEAS[k]}")


def _safe(label, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception:
        print(f"{label} FAILED (reported; the other tables continue):\n" + traceback.format_exc())
        return None


def main():
    global M1
    print(f"{VERSION}\nobservation dates {OBS_FROM} to {OBS_TO} (weekly); horizons {OUT_H}; emerging q {EMERGING_Q}; trend q "
          f"{TREND_Q} with relative drawdown <= {TREND_DD} of the gain; study population: U_broad, price >= {MIN_PRICE}, dollar "
          f"volume >= {MIN_DV:,.0f}, {MIN_HIST} sessions of history")
    t_main = _time.time()
    MEAS.clear()
    with stage("CALENDAR AND POPULATIONS  snapshots, U_broad, U_rel, CYP U_trade"):
        cal_f, spy = calendar()
        k_off = warmup_offset(cal_f)
        cal = cal_f[(cal_f >= pd.Timestamp(DATA_START)) & (cal_f <= pd.Timestamp(DATA_END))]
        U = universes(cal_f, cal, k_off)
    with stage("BARS  adjusted daily bars, delisting events, earnings dates"):
        D0 = globals().get("M1_DATA") or {}
        dkey = (str(DATA_START), str(DATA_END), tuple(U["sids"]))
        if D0.get("key") == dkey:
            A, DL, EW, EWcov = D0["A"], D0["DL"], D0["EW"], D0["EWcov"]
            MEAS["data_gaps"] = D0["gaps"]
            print("   bars, delisting events and earnings dates reused from this notebook session")
        else:
            A = all_bars(U, cal)
            DL, note = load_delistings(U["syms"], U["sids"], DATA_START, DATA_END)
            MEAS["data_gaps"]["delisting_events"] = f"{len(DL)} securities ({note})"
            EW, EWcov = load_earnings(U, cal)
            globals()["M1_DATA"] = dict(key=dkey, A=A, DL=DL, EW=EW, EWcov=EWcov, gaps=MEAS["data_gaps"])
    with stage("STATES  factors, loadings, energy layers, peers and cohesion, market state, liquidity, phases"):
        S = states(U, A, cal)
        S["EW_ok"] = bool((EW >= 0).any())
        dlrow = np.full(len(U["sids"]), 10 ** 6)
        for sid, ds in DL.items():
            j = U["col"].get(sid)
            if j is not None and len(ds):
                dlrow[j] = int(np.searchsorted(cal.values, np.datetime64(ds[0]), side="right")) - 1
        S["DLROW"] = dlrow
        S["sig_ff"] = pd.DataFrame(S["sig"]).ffill().to_numpy()
        S["beta_ff"] = pd.DataFrame(S["beta"]).ffill().to_numpy()
        S["cload_ff"] = pd.DataFrame(S["cload"]).ffill().to_numpy()
    with stage("RECORDS  weekly observation record and the retrospective episode record"):
        R = observation_record(S, A, U, cal, EW)
        EPS = {}
        for th in EP_THETA:
            t0 = _time.time()
            EPS[th] = episodes(S, A, cal, th)
            print(f"   episodes theta {th}: {len(EPS[th]):,} upswings, {int(EPS[th]['trend'].sum()) if len(EPS[th]) else 0:,} trend "
                  f"episodes ({_time.time() - t0:.0f}s)")
    M1 = dict(cal=cal, U=U, A=A, S=S, EW=EW, R=R, EPS=EPS, DL=DL)
    with stage("FINDINGS  tables and figures"):
        C = classify(R)
        M1["C"] = C
        _safe("T1", t_coverage, R, C, EWcov, DL, U)
        _safe("T2", t_episodes, EPS, cal)
        M1["T3"] = _safe("T3", t_event_time, EPS, S, A, EW, cal)
        res4 = _safe("T4", t_conditional, R, C)
        M1["T5"] = _safe("T5", t_matched, R, C) or {}
        M1["T6"] = _safe("T6", t_interactions, R, C)
        M1["T7"] = _safe("T7", t_propagation, R, S, cal)
        _safe("T8", t_decoupling, R, C)
        _safe("T9", t_sensitivity, R)
        _safe("T10", t_representative, R, C)
        if res4 is not None:
            M1["T4"] = res4[0]
            _safe("T11", t_findings, res4[1], M1["T5"])
    measurements(_time.time() - t_main)
    print("\nEverything stays in this notebook as M1 (R: observation record, EPS: episodes, S: states). Inspect any stock with "
          "show_stock(\"TICKER\", \"YYYY-MM-DD\"). Nothing was written anywhere.")
    return M1


M1 = {}
if IN_QC:
    try:
        M1 = main()
    except StopRun as e_:
        print("M-001 STOPPED: " + str(e_))
