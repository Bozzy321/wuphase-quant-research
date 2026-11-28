# =============================================================================================================
# WUPHASE M-001 v1.1  SHORT-TERM PRICE FORMATION AND CROSS-STOCK TREND DYNAMICS.  ONE FILE for QC Research, one cell.
#
# A market-dynamics investigation, not a trading system. It sends no orders, creates no project, starts no backtest and
# writes nothing to the ObjectStore. CYP is untouched. Every result is printed; everything stays in the notebook (M1).
#
# v1.1 = v1.0 (preserved unchanged as wuphase_m001_v1_0.py) with four targeted measurement corrections, each printed
# next to the original v1.0 measurement so both can be compared, plus focused dynamics investigations:
#   K1 identity: every security id is reconciled against the tickers QC's own snapshot objects carried at each date,
#      the bar join is audited (id, never an ambiguous ticker) and every name's adjusted bars are checked against the
#      raw prices in QC's snapshots; displays show the ticker in force at the date
#   K2 attribution: overnight and intraday relative returns both remove the market AND the sector with the same
#      loadings, overnight factors from the same stocks; overnight + intraday = total relative return exactly
#   K3 earnings: no vendor coverage (missing) is kept apart from covered with no report (zero)
#   K4 stopped trading and dollar volume: outcome paths end at the last real trade (fill-forward copies never move a
#      path); nothing is assumed after it: complete-case results with bounds; dollar volume from raw bars
#   D  dynamics: what changes first around actionable onsets and retrospective starts; leaders, followers and
#      independent movers; transmission to peers with controls and placebo peers; cohesion change by regime;
#      composition of the gain; liquidity lead-lag; absolute and relative outcomes kept separate
#   Two market environments: 1999-2003 (as v1.0) and 2004-2008, each run end to end with point-in-time states.
# Rules: retrospective labels (episodes, outcome classes) use the future only to describe what happened; no state at a
# date uses anything after that date's close. No relationship is fitted or optimised on the outcomes; tercile cut-offs
# are taken within each date's cross-section; definitions and thresholds are the v1.0 ones (fixed before results).
# Uncertainty from resampling whole months. A confidence interval that excludes zero is a measured association, not a
# mechanism; lead-lag is not causation.
# =============================================================================================================

# %% [1] IMPORTS AND ENVIRONMENT
import builtins as _bi
import time as _time
_bi.print(f"WuPhase M-001 v1.1: cell received, starting at {_time.strftime('%H:%M:%S')} (if this line does not appear, the cell "
          "never ran: check the kernel is alive and restart it)", flush=True)
# memory held by earlier WuPhase cells in this notebook (Build 1 arrays) is released first; nothing stored is touched
for _k in ("B1", "B1_DATA", "B1_TABLE_TXT", "OUT", "M1", "M1_OLD", "M1_DATA"):
    if _k in globals():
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
VERSION = "WuPhase M-001 v1.1 (1 Nov 2026)"
T_START = _time.time()


PROGRESS_FILE = "wuphase_m001_v11_progress.txt"     # a plain text copy of everything printed, in the notebook's folder
try:
    open(PROGRESS_FILE, "w").close()
except Exception:
    pass


QUIET = [False]                                  # the null-market pass runs silently; its numbers are printed side by side
CHANCE = []                                      # (table, intervals excluding 0, intervals) for every table, real and null


def print(*a, **k):
    if QUIET[0]:
        return
    k.setdefault("flush", True)
    _bi.print(*a, **k)
    try:
        with open(PROGRESS_FILE, "a") as _f:
            _f.write(" ".join(str(x) for x in a) + "\n")
    except Exception:
        pass


print(f"{VERSION}: started {datetime.now():%H:%M:%S}. Progress lines follow.")

# %% [2] CONFIG (fixed before running; the v1.0 values, unchanged)
# two market environments, each run end to end (its own data window, warm-up, states and observation dates)
PERIODS = {
    "1999-2003": dict(data=("1998-01-02", "2005-03-01"), obs=("1999-03-01", "2003-12-31"),
                      sub=(("1999-2000", 1999, 2000), ("2001-2002", 2001, 2002), ("2003", 2003, 2003))),
    "2004-2008": dict(data=("2002-06-03", "2009-01-30"), obs=("2004-01-02", "2007-12-31"),
                      sub=(("2004-2005", 2004, 2005), ("2006", 2006, 2006), ("2007", 2007, 2007))),
}
RUN_PERIODS = ("1999-2003", "2004-2008")          # set to ("1999-2003",) to run one environment only
DATA_START, DATA_END = datetime(1998, 1, 2), datetime(2005, 3, 1)      # set per period by main()
OBS_FROM, OBS_TO = "1999-03-01", "2003-12-31"
SUBP = PERIODS["1999-2003"]["sub"]
SUBP_LABELS = [s[0] for s in SUBP]
OBS_KEEP = (pd.Timestamp("1900-01-01"), pd.Timestamp("2100-01-01"))   # snapshot keys whose member lists are kept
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
STALE_MAX = 5                                    # v1.1: a name is observed only if it really traded in the last 5 sessions
ID_TOL, ID_BAD_SHARE = 0.05, 0.5                 # v1.1: snapshot raw price vs raw bar close; a name is doubtful when more than
                                                 # half its comparisons differ by more than 5%
COV_SESSIONS = 130                               # v1.1: earnings coverage = a vendor listing for the name in the last 130 sessions
W_OFF = (-26, -13, -8, -4, -2, -1, 0, 1, 2, 4, 8, 13, 26, 39, 52)   # weekly offsets of the dynamics profiles
ONSET_GAP = 13                                   # an onset: emerging now, not emerging in the previous 13 weekly dates
NULL_RUN = True                                  # also run every test on a NULL MARKET built from the same stocks and dates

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


# %% [3] HELPERS, CALENDAR, SNAPSHOTS, BARS, DELISTINGS (from b0-C; v1.1: the bar join is audited, raw bars added)
_BAN = ["", ""]                                  # current period tag and table label (for the chance tally)


def banner(txt):
    _BAN[1] = txt.split()[0] if txt else ""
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


JOIN = Counter()                      # v1.1 bar-join audit: how each history group was matched to a security id


def parse_bars(h, keymap, cal, tick_ok=None):
    """groups of a QC history frame -> columns. v1.1: a group is matched by its security id; a plain string key is
    accepted only if it is the full id string, and a ticker only if exactly one security in the request carries it.
    Two groups landing on one column (a collision) are both dropped and counted (never silently overwritten)."""
    out = {}
    if h is None or len(h) == 0 or not isinstance(h.index, pd.MultiIndex):
        return out
    bad = set()
    for key, g in h.groupby(level=0, sort=False):
        j, how = None, None
        sid_k = str(getattr(key, "id", getattr(key, "ID", "")) or "")
        if sid_k and sid_k in keymap:
            j, how = keymap[sid_k], "id"
        elif str(key) in keymap and " " in str(key):
            j, how = keymap[str(key)], "id string"
        else:
            tkk = str(getattr(key, "value", getattr(key, "Value", key)))
            if tick_ok is not None and tkk in tick_ok:
                j, how = tick_ok[tkk], "unique ticker"
        if j is None:
            JOIN["unmatched group"] += 1
            continue
        if j in out:
            bad.add(j)
            JOIN["collision"] += 1
            continue
        JOIN[how] += 1
        g = g.droplevel(list(range(g.index.nlevels - 1)))
        idx = norm_daily_index(g.index)
        keep = ~idx.duplicated(keep="last")
        g, idx = g[keep], idx[keep]
        pos = cal.get_indexer(idx)
        ok = pos >= 0
        cols = {c.lower(): c for c in g.columns}
        out[j] = (pos[ok], {c: g[cols[c]].to_numpy(float)[ok] for c in ("open", "high", "low", "close", "volume") if c in cols})
    for j in bad:
        out.pop(j, None)
        JOIN["columns dropped (collision)"] += 1
    return out


def load_bars(syms, sids, cal, s, e, chunk=150, raw=False):
    """Adjusted daily bars with fill-forward (raw=False), or raw bars without fill-forward (raw=True), sessions x
    names. REAL marks bars that are not fill-forward copies (a copy repeats the previous OHLC with volume 0)."""
    T, N = len(cal), len(syms)
    A = {k: np.full((T, N), np.nan) for k in ("O", "H", "L", "C", "V")}
    for a in range(0, N, chunk):
        part = syms[a:a + chunk]
        keymap = {}
        for j, sym in enumerate(part):
            keymap[sids[a + j]] = a + j
        tks = [str(getattr(sym, "value", getattr(sym, "Value", ""))) for sym in part]
        cnt = Counter(tks)
        tick_ok = {tk: a + j for j, tk in enumerate(tks) if tk and cnt[tk] == 1}
        try:
            if raw:
                h = qb.history(part, s, e, Resolution.DAILY, fill_forward=False,
                               data_normalization_mode=DataNormalizationMode.RAW)
            else:
                h = qb.history(part, s, e, Resolution.DAILY, fill_forward=True,
                               data_normalization_mode=DataNormalizationMode.ADJUSTED)
        except Exception as ex:
            print(f"   history error (names {a} to {a + len(part) - 1}{', raw' if raw else ''}): {type(ex).__name__}: {str(ex)[:150]}")
            JOIN["history errors"] += 1
            continue
        for j, (pos, d) in parse_bars(h, keymap, cal, tick_ok).items():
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
        smap[sd] = sd                                     # v1.1: the full id only (a reused ticker cannot attach an event)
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
            for cand in (str(getattr(sym, "id", "")), str(getattr(sym, "ID", "")), str(sym) if " " in str(sym) else ""):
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
    """Everything kept from one snapshot key: CYP's selection (always), and inside OBS_KEEP the U_obs members (sid,
    Symbol, ticker, sector, raw price, dollar volume) and the records passing CYP's filters. None if QC has no such key.
    A cached record without members is fetched again when a later period needs them."""
    need = OBS_KEEP[0] <= key <= OBS_KEEP[1]
    if key in KEYREC:
        rec = KEYREC[key]
        if rec is None:
            return None
        if "sel" in rec and (rec.get("obs") is not None or not need):
            return rec
    funds = snapshot(key)
    if funds is None:
        KEYREC[key] = None
        return None
    recs, raw, blk = cyp_extract(funds)
    sel = [_sys.intern(r["sid"]) for r in cyp_select(recs)]
    obs, cyp = None, None
    if need:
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
        for r in recs:
            SYMOF.setdefault(_sys.intern(r["sid"]), r["sym"])
        cyp = [dict(sid=_sys.intern(r["sid"]), tk=r["tk"], dv=r["dv"], cid=r["cid"], sc=r["sc"]) for r in recs]
    rec = dict(obs=obs, cyp=cyp, sel=sel, raw=raw)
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
        sel = list(rec["sel"])
        if len(sel) < P["min_viable"] and len(last_sel) >= P["min_viable"]:
            sel, fb = list(last_sel), fb + 1
        elif len(sel) >= P["min_viable"]:
            last_sel = sel
        out.append((key, sel, [r["sid"] for r in (rec["cyp"] or [])]))
        nxt = key + pd.Timedelta(days=P["universe_refresh_days"])
        if len(out) % 50 == 0:
            print(f"   {label}: {len(out)} refreshes to {key.date()} ({_time.time() - t0:.0f}s)")
    print(f"   {label}: {len(out)} refreshes {out[0][0].date() if out else '-'} to {out[-1][0].date() if out else '-'}; "
          f"due calls without a snapshot {missing}; min_viable fallbacks {fb}")
    return out


def all_bars(U, cal):
    """adjusted bars with fill-forward (states, returns) and raw bars without fill-forward (v1.1: dollar volume,
    identity check against QC's snapshot prices)"""
    T, N = len(cal), len(U["sids"])
    A = {k: np.full((T, N), np.nan, np.float32) for k in ("O", "H", "L", "C", "V", "CR", "VR")}
    A["REAL"] = np.zeros((T, N), bool)
    t0 = _time.time()
    s, e = DATA_START, DATA_END
    nb, nr = 0, 0
    JOIN.clear()
    for a in range(0, N, 150):
        part = list(range(a, min(a + 150, N)))
        sy, sd = [U["syms"][j] for j in part], [U["sids"][j] for j in part]
        B = load_bars(sy, sd, cal, s, e)
        for k in ("O", "H", "L", "C", "V"):
            A[k][:, part] = B[k]
        A["REAL"][:, part] = B["REAL"]
        nb += int(np.isfinite(B["C"]).any(0).sum())
        del B
        Br = load_bars(sy, sd, cal, s, e, raw=True)
        A["CR"][:, part], A["VR"][:, part] = Br["C"], Br["V"]
        nr += int(np.isfinite(Br["C"]).any(0).sum())
        del Br
        if (a // 150) % 5 == 0:
            print(f"   bars: names {part[-1] + 1:,}/{N:,} ({_time.time() - t0:.0f}s, peak memory {rss_mb():,.0f} MB)")
    miss = N - nb
    print(f"Bars loaded for {nb:,} of {N:,} names (raw bars for {nr:,}) in {_time.time() - t0:.0f}s ({miss} names without any bar)")
    print(f"   bar join (adjusted and raw requests together): " + ", ".join(f"{k} {v:,}" for k, v in sorted(JOIN.items())))
    MEAS["data_gaps"] = dict(names_without_bars=int(miss), names_without_raw_bars=int(N - nr),
                             real_bar_share=float(A["REAL"].sum() / max(np.isfinite(A["C"]).sum(), 1)), join=dict(JOIN))
    return A


# %% [5] POPULATIONS: broad observation (U_broad), relationship (U_rel), executable (CYP's U_trade, flagged only)
def universes(cal_f, cal, k_off):
    """CYP's full-run refresh chain (warm-up from 1997-12-03, as CYP-AS-RUN): every refresh gives U_broad (OBS-001
    classification), U_research and U_trade (CYP's exact selection). U_rel per refresh: the top REL_TOP U_broad names by
    dollar volume plus U_research and U_trade. Names: every U_broad member or CYP selection of any refresh."""
    i1999 = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(WARMUP_CALIBRATION[0]))))
    i_endf = int(np.searchsorted(cal_f.values, np.datetime64(pd.Timestamp(cal[-1]))))
    ch_all = chain(cal_f, i1999 - k_off, i_endf, "refresh chain")
    ch = [c for c in ch_all if OBS_KEEP[0] <= c[0] <= OBS_KEEP[1]]      # v1.1: the refreshes of this period's data window
    syms, tk = {}, {}
    TKH = defaultdict(list)                     # v1.1: every ticker each security id carried in QC's snapshots, by date
    for key, sel, res in ch:
        rec = KEYREC[key]
        seen = {}
        for o in rec["obs"]:
            syms.setdefault(o[0], SYMOF[o[0]])
            tk.setdefault(o[0], o[2])
            seen[o[0]] = o[2]
        for r in rec["cyp"]:
            syms.setdefault(r["sid"], SYMOF[r["sid"]])
            tk.setdefault(r["sid"], r["tk"])
            seen.setdefault(r["sid"], r["tk"])
        for s_, t_ in seen.items():
            if not TKH[s_] or TKH[s_][-1][1] != t_:
                TKH[s_].append((key, t_))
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
    return dict(sids=sids, col=col, syms=[syms[s] for s in sids], tk=[tk[s] for s in sids], UF=UF, ch_full=ch, rk_state=rk,
                TKH={s: TKH[s] for s in sids}, keys=[k for k, _, _ in ch])


def tk_at(U, j, date):
    """the ticker security j carried in QC's snapshots on the last refresh on or before `date` (point in time)"""
    h = U["TKH"].get(U["sids"][j]) or []
    d = pd.Timestamp(date)
    out = h[0][1] if h else U["tk"][j]
    for k, t_ in h:
        if k <= d + pd.Timedelta(days=1):
            out = t_
    return out


def tk_label(U, j, date):
    """ticker at the date, full security id, and the other tickers the id carried in the period"""
    h = U["TKH"].get(U["sids"][j]) or []
    others = sorted({t_ for _, t_ in h} - {tk_at(U, j, date)})
    return f"{tk_at(U, j, date)} [id {U['sids'][j]}" + (f"; also traded as {', '.join(others)}" if others else "") + "]"


def id_audit(U, A, cal):
    """K1: security identity. (a) tickers per id over the period (ticker changes), (b) one ticker on two ids at the same
    refresh (a true conflict), (c) one ticker on different ids at different times (reuse), (d) the id's own embedded
    ticker against the snapshot ticker, (e) the shared identifier suffix, (f) bar join, (g) every name's raw bar close
    against the raw price in QC's snapshot at each refresh (the snapshot's Price is the previous session's close).
    Returns the columns whose identity is doubtful (more than ID_BAD_SHARE of their comparisons differ by > ID_TOL)."""
    banner("K1  SECURITY IDENTITY: ids, tickers and bars reconciled against QC's own snapshot objects")
    sids, TKH = U["sids"], U["TKH"]
    N = len(sids)
    multi = [s for s in sids if len({t for _, t in TKH.get(s, [])}) > 1]
    print(f"{N:,} security ids. Ids that carried more than one ticker in the period (ticker changes, same security): {len(multi):,}")
    for s in multi[:8]:
        print("   " + s + ": " + " -> ".join(f"{t} (from {k.date()})" for k, t in TKH[s]))
    conflict, by_tk = Counter(), defaultdict(set)
    for key, sel, res in U["ch_full"]:
        rec = KEYREC[key]
        cnt = defaultdict(set)
        for o in rec["obs"]:
            cnt[o[2]].add(o[0])
            by_tk[o[2]].add(o[0])
        for t_, ss in cnt.items():
            if len(ss) > 1:
                conflict[(t_, tuple(sorted(ss)))] += 1
    print(f"One ticker on two or more ids at the same refresh (a true identity conflict): {len(conflict):,}"
          + ("" if not conflict else ": " + "; ".join(f"{t} on {', '.join(ss)} ({n} refreshes)" for (t, ss), n in list(conflict.items())[:6])))
    reuse = {t: ss for t, ss in by_tk.items() if len(ss) > 1}
    print(f"Tickers used by different ids at different times in the period (reuse; the id keeps them apart): {len(reuse):,}"
          + ("" if not reuse else ", e.g. " + "; ".join(f"{t}: {', '.join(sorted(ss))}" for t, ss in list(reuse.items())[:5])))
    emb = [s for s in sids if " " in s and s.split(" ")[0] != U["tk"][U["col"][s]]]
    print(f"Ids whose embedded ticker (the ticker on the security's first QC date) differs from its first ticker in this "
          f"period: {len(emb):,} (expected for renamed companies)")
    suf = Counter(s.split(" ")[-1] for s in sids if " " in s)
    top = suf.most_common(1)
    if top:
        print(f"Identifier suffixes: {len(suf):,} distinct among {N:,} ids; the most common, {top[0][0]}, is shared by {top[0][1]:,} ids. "
              "QC's identifier is ticker + suffix, and the suffix encodes the security's first date and market, so every "
              "equity whose QC history starts on the same date shares it. The suffix alone is not an identity; the full "
              "id string is, and every join in this file uses the full string.")
    j = MEAS.get("data_gaps", {}).get("join", {})
    print(f"Bar join: {j}. 'id' and 'id string' are joins on the full security id; 'unique ticker' is a fallback used only "
          "when QC returned no id and one requested security carried that ticker; collisions are dropped, never merged.")
    # (g) raw price check
    UF, rk = U["UF"], U["rk_state"]
    kd = np.array([dnum(k) for k in U["keys"]])
    sess = np.searchsorted(cal.values, np.array([np.datetime64(k - pd.Timedelta(days=1)) for k in U["keys"]]), side="right") - 1
    n_cmp = np.zeros(N)
    n_bad = np.zeros(N)
    worst = []
    for k in range(len(U["keys"])):
        t = sess[k]
        if t < 0 or t >= len(cal):
            continue
        p_snap = UF["PRC"][k].astype(float)
        p_bar = A["CR"][t].astype(float)
        ok = UF["OBS"][k] & np.isfinite(p_snap) & (p_snap > 0) & np.isfinite(p_bar) & (p_bar > 0)
        with np.errstate(all="ignore"):
            d = np.abs(np.log(p_bar / p_snap))
        n_cmp[ok] += 1
        bad = ok & (d > ID_TOL)
        n_bad[bad] += 1
    share = np.where(n_cmp > 0, n_bad / np.maximum(n_cmp, 1), np.nan)
    doubt = np.nonzero((n_cmp >= 4) & (share > ID_BAD_SHARE))[0]
    tot_c, tot_b = int(n_cmp.sum()), int(n_bad.sum())
    print(f"Raw bar close against QC's snapshot raw price at each refresh: {tot_c:,} comparisons on {int((n_cmp > 0).sum()):,} names; "
          f"{tot_b:,} differ by more than {ID_TOL:.0%} ({tot_b / max(tot_c, 1):.3%}). Names where more than {ID_BAD_SHARE:.0%} of the "
          f"comparisons differ (identity doubtful, excluded from the v1.1 study population and from peer pools): {len(doubt):,}"
          + ("" if not len(doubt) else ": " + ", ".join(f"{U['tk'][j_]} [{sids[j_]}] {share[j_]:.0%} of {int(n_cmp[j_])}" for j_ in doubt[:10])))
    no_raw = int(((n_cmp == 0) & UF["OBS"].any(0)).sum())
    print(f"U_broad names with no comparison possible (no raw bar on the refresh sessions): {no_raw:,}")
    MEAS["identity"] = dict(ids=N, multi_ticker=len(multi), conflicts=len(conflict), reuse=len(reuse), compared=tot_c,
                            differing=tot_b, doubtful=int(len(doubt)), join=j)
    return doubt



def load_earnings(U, cal):
    """Earnings report dates (EODHD upcoming-earnings data, as b0-B): a date counts only if a listing dated 0 to 3 days
    before it still shows it (a date announced and later moved does not count). Window: report date - 1 to + 2
    sessions; a window is usable at t only once it has ended (window end <= t). Returns a sessions x names array of the
    window's end session (-1 outside windows), the coverage array (v1.1: the last session on or before t at which the
    vendor listed any upcoming report for the name, -1 never; a name is covered at t when that session is within
    COV_SESSIONS) and the coverage summary."""
    T, N = len(cal), len(U["sids"])
    EW = np.full((T, N), -1, np.int16)                # for each window day: the session its window ends (-1: none)
    EL = np.full((T, N), -1, np.int16)                # v1.1: last vendor sighting session up to t (-1: none yet)
    try:
        sym = qb.add_data(EODHDUpcomingEarnings, "earnings").symbol
    except Exception as ex:
        print(f"   earnings data not available here ({type(ex).__name__}: {str(ex)[:100]}): earnings windows not measured")
        return EW, EL, dict(status="not available", names_with_reports=0)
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
        return EW, EL, dict(status="none returned", names_with_reports=0)
    R = pd.concat(raw)
    cv = cal.values
    # v1.1 coverage: every vendor listing (before the moved-date filter) is a sighting on the day it was known
    seen = R["ft"].where(R["ft"].notna(), R["rd"])
    n_sight = 0
    for s, d in zip(R["sid"], seen):
        j = U["col"].get(s)
        if j is None or pd.isna(d):
            continue
        i = int(np.searchsorted(cv, np.datetime64(d), side="left"))
        if 0 <= i < T:
            EL[i, j] = i
            n_sight += 1
    EL = pd.DataFrame(np.where(EL >= 0, EL, np.nan)).ffill().fillna(-1).to_numpy().astype(np.int16)
    R = R[R["rd"].notna()]
    if R["ft"].notna().any():                         # a listing without its own date cannot be checked: dropped
        R = R[R["ft"].notna() & ((R["rd"] - R["ft"]).dt.days.between(0, 3))]
    R = R.drop_duplicates(["sid", "rd"])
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
    cov = dict(status="ok", reports=int(n_hit), names_with_reports=len(names), share_of_names=len(names) / max(N, 1),
               vendor_sightings=int(n_sight), names_ever_listed=int((EL[-1] >= 0).sum()))
    print(f"   earnings report dates matched: {n_hit:,} reports on {len(names):,} of {N:,} names; vendor listings (coverage) on "
          f"{cov['names_ever_listed']:,} names")
    return EW, EL, cov


# %% [7] STATES (Build 1 Part A layer, reused): factors, loadings, energy layers, peers, drift, market state, liquidity,
# phases; extended for M-001: every U_broad name gets states, peers come from U_rel, peer cohesion, overnight split.
# v1.1 (K2): overnight market AND sector factors from the same stocks and the same loadings as the total, so overnight +
# intraday = total relative return; (K4) liquidity from raw dollar volume; (K1) doubtful ids never enter peer pools.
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


def states(U, A, cal, doubt=()):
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
    with np.errstate(all="ignore"):
        fM_memo = np.where(memo.sum(1) >= 30, np.where(memo, lr, 0).sum(1) / np.maximum(memo.sum(1), 1), np.nan)
    codes = sorted(int(c) for c in np.unique(SEC) if c > 0)
    FSEC = np.zeros((T, max(codes) + 1 if codes else 1))
    FS = np.zeros((T, N))
    FS_on = np.zeros((T, N))                     # v1.1: leave-one-out sector overnight factor (minus the market's)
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
        mso = memo & (SEC == c)
        no_ = mso.sum(1)
        smo = np.where(mso, lr_on, 0).sum(1)
        owno = mso.astype(float)
        with np.errstate(all="ignore"):
            looo = (smo[:, None] - np.where(mso, lr_on, 0)) / (no_[:, None] - owno)
        oko = (SEC == c) & ((no_[:, None] - owno) >= 3)
        FS_on = np.where(ok, np.where(oko, looo - fM_on[:, None], np.nan), FS_on)   # NaN: total sector factor exists, overnight not
        del loo, looo
    FS = np.nan_to_num(FS)
    FSEC = np.nan_to_num(FSEC)
    S.update(fM=fM, fM_on=fM_on, FSEC=FSEC, lr=lr.astype(np.float32), codes=codes)
    with np.errstate(all="ignore"):
        MEAS["attribution"] = dict(set_gap=float(np.nanmean(np.abs(fM - fM_memo))), fM_sd=float(np.nanstd(fM)),
                                   share_no_open=float(1 - memo.sum() / max(mem.sum(), 1)))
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
    z_on = np.full((T, Nr), np.nan, np.float32)            # v1.1 overnight relative return (same loadings, market + sector)
    age = np.zeros(Nr, np.int32)
    lrr = lr[:, relc]
    lro = lr_on[:, relc]
    FSo = FS_on[:, relc]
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
        # overnight: last traded close -> today's open = the untraded sessions in between (whole days) + today's night
        tm1 = max(t - 1, 0)
        fm_on_g = (cfM[tm1] - cfM[np.maximum(t - g, 0)]) + fM_on[t]
        fs_on_g = (cFS[tm1, act] - cFS[np.maximum(t - g, 0), act]) + FSo[t, act]
        with np.errstate(all="ignore"):
            z_on[t, act] = lro[t, act] - th[act, 1] * fm_on_g - th[act, 2] * fs_on_g
        sig[t, act] = np.sqrt(Vv[act] * g)
        th[act], Pm[act], Vv[act] = kf_step(th[act], Pm[act], Vv[act], x, r[act], K["kf_delta"], lam_v)
        age[act] += 1
    del lro, FSo, FS_on
    with np.errstate(all="ignore"):
        z_on_v10 = np.where(gr == 1, lr_on[:, relc] - bL * fM_on[:, None], np.nan)     # v1.0 (market only), for comparison
    young = np.zeros((T, Nr), bool)
    cnt_obs = np.cumsum(np.isfinite(z), axis=0)
    young = cnt_obs < 40                                       # burn-in: loadings not yet informative
    z[young], sig[young] = np.nan, np.nan
    with np.errstate(all="ignore"):
        s_raw = z / sig
        s_ms = np.clip(s_raw, -K["clip"], K["clip"])           # robust standardised own return (4-sigma clip)
        jump = np.abs(s_raw) > K["clip"]
    z_on[young] = np.nan
    z_on_v10[young] = np.nan
    z_on[~np.isfinite(z)] = np.nan
    z_id = (z - z_on).astype(np.float32)                    # v1.1 intraday = total - overnight (exact by construction)
    with np.errstate(all="ignore"):
        fin_ = np.isfinite(z) & np.isfinite(z_on)
        err = np.abs(z.astype(np.float64) - (z_on.astype(np.float64) + z_id.astype(np.float64)))[fin_]
        MEAS["attribution"].update(rows_split=int(fin_.sum()), rows_total=int(np.isfinite(z).sum()),
                                   max_sum_error=float(err.max()) if len(err) else float("nan"))
    S.update(z=z, sig=sig, beta=bL, cload=cL, s_ms=s_ms.astype(np.float32), jump=jump, z_on=z_on.astype(np.float32),
             z_id=z_id, z_on_v10=z_on_v10.astype(np.float32), gap=gr)
    del z_on_v10
    print(f"   loadings: {Nr:,} names; median beta {np.nanmedian(bL[-300:]):.2f}; jump share {np.nanmean(jump[np.isfinite(s_raw)]):.4f}")
    # ---- peers (weekly) and the peer layer f_P; lambda by EWMA regression; idiosyncratic layer u
    wk_last = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    fP = np.full((T, Nr), np.nan, np.float32)
    peer_of = np.full((Nr, PEER_N), -1, np.int32)
    lam_w = 0.5 ** (1 / PEER_HL)
    wts = lam_w ** np.arange(PEER_WIN - 1, -1, -1)
    REL_r = REL[:, relc].copy()
    dpos = [int(pos[j]) for j in doubt if pos[j] >= 0]
    if dpos:
        REL_r[:, dpos] = False                                    # v1.1 K1: a doubtful id is never anyone's peer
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
                okw2 = okw.copy()
                okw2[dpos] = False
                rows = np.nonzero(okw2)[0]                        # every name with enough history gets peers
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
        DVraw = A["CR"].astype(np.float64) * A["VR"] if "CR" in A else Cff * A["V"]
        dv = np.where(tr_ok, DVraw, np.nan)                     # v1.1: raw close x raw volume
        dvs = np.nansum(dv, axis=1)
        M["dv_tr"] = np.log(pd.Series(dvs).rolling(20, min_periods=15).mean() / pd.Series(dvs).rolling(120, min_periods=90).mean()).to_numpy()
    del hh, ll, X, v63, s2, zz, DVraw, dv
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
        # v1.1 K4: dollar volume = raw close x raw volume on real trading days (adjusted close x volume understates
        # early history by the later split and dividend factors); a split cannot move a dollar-volume ratio
        if "CR" in A:
            dvr = np.where(Rr, A["CR"][:, relc].astype(np.float64) * A["VR"][:, relc], np.nan)
        else:
            dvr = np.where(Rr, Cr * Vr, np.nan)
        dvr[~(dvr > 0)] = np.nan
        S["dv_raw"] = dvr.astype(np.float32)
        ami = np.where(Rr & (dvr > 0), np.abs(lr[:, relc]) / (dvr / 1e6), np.nan)
        S["amihud_l"] = np.log(pd.DataFrame(ami).rolling(20, min_periods=15).mean().to_numpy()).astype(np.float32)
        S["dv_ratio_l"] = np.log(pd.DataFrame(dvr).rolling(20, min_periods=15).mean().to_numpy() /
                                 pd.DataFrame(dvr).rolling(120, min_periods=90).mean().to_numpy()).astype(np.float32)
        clv = np.where(Rr & (Hr > Lr), ((Cr - Lr) - (Hr - Cr)) / (Hr - Lr), np.nan)
        wv = np.where(np.isfinite(clv) & np.isfinite(dvr), dvr, 0.0)
        S["pressure"] = (pd.DataFrame(np.nan_to_num(clv) * wv).rolling(21, min_periods=15).sum().to_numpy() /
                         pd.DataFrame(wv).rolling(21, min_periods=15).sum().to_numpy()).astype(np.float32)
        del wv, ami
        # v1.0 definitions (adjusted close x adjusted volume), kept for the comparison
        dva = np.where(Rr, Cr * Vr, np.nan)
        ami = np.where(Rr & (dva > 0), np.abs(lr[:, relc]) / (dva / 1e6), np.nan)
        S["amihud_l_v10"] = np.log(pd.DataFrame(ami).rolling(20, min_periods=15).mean().to_numpy()).astype(np.float32)
        S["dv_ratio_l_v10"] = np.log(pd.DataFrame(dva).rolling(20, min_periods=15).mean().to_numpy() /
                                     pd.DataFrame(dva).rolling(120, min_periods=90).mean().to_numpy()).astype(np.float32)
        S["pressure_v10"] = (pd.DataFrame(np.nan_to_num(clv) * np.nan_to_num(Vr)).rolling(21, min_periods=15).sum().to_numpy() /
                             pd.DataFrame(np.where(np.isfinite(clv), Vr, 0)).rolling(21, min_periods=15).sum().to_numpy()).astype(np.float32)
        r_ = (dva / dvr)[np.isfinite(dva / dvr)]
        MEAS["dollar_volume"] = dict(median_adj_over_raw=float(np.median(r_)) if len(r_) else float("nan"),
                                     share_off_5pct=float(np.mean(np.abs(np.log(r_)) > 0.05)) if len(r_) else float("nan"),
                                     q10=float(np.quantile(r_, 0.1)) if len(r_) else float("nan"),
                                     q90=float(np.quantile(r_, 0.9)) if len(r_) else float("nan"))
        del dva, ami, clv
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
    "size": ("O", "log 20-session average dollar volume (v1.1: raw close x raw volume)"),
    "beta": ("M", "market loading (robust Kalman, predictive)"),
    "dist_high": ("O", "log close / 252-session highest close"),
    # composition of the recent relative gain
    "conc5_63": ("D", "share of the 63-session positive relative return earned on its 5 largest days"),
    "on_63": ("D", "overnight relative return over 63 sessions / (sigma sqrt 63) (v1.1: market and sector removed, same loadings)"),
    "id_63": ("D", "intraday relative return (v1.1: total minus overnight day by day; on_63 + id_63 = the total over days with "
                   "an opening price; days without one are in c_miss; missing below 80% coverage)"),
    "earn_63": ("D", "relative return on earnings-window days over 63 sessions / (sigma sqrt 63) (v1.1: missing without coverage)"),
    "upfrac_63": ("D", "share of the 63 sessions with a positive relative return"),
    "run_63": ("D", "mean length of runs of positive relative returns (63 sessions)"),
    "ac1_126": ("D", "lag-1 autocorrelation of relative returns (126 sessions)"),
    "vr5_252": ("D", "variance ratio of 5-session relative returns (252 sessions)"),
    "clust_126": ("D", "volatility clustering: correlation of |relative return| with the previous day's (126)"),
    "dd_126": ("D", "largest relative pullback in 126 sessions, in units of sigma sqrt 21"),
    "newhigh_126": ("D", "share of the 126 sessions closing at a new relative high"),
    "since_high": ("D", "sessions since the 126-session relative high / 126"),
    "accel": ("D", "relative drift of the last 21 sessions minus the 42 before, in sigma per session"),
    "updvol_63": ("O", "log mean dollar volume on positive relative days / on negative relative days (63)"),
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
    "abvol": ("X", "log 20 / 120-session dollar volume (abnormal activity; never a verified inflow)"),
    "amihud": ("X", "log Amihud price impact, 20 sessions (raw dollar volume)"),
    "press": ("X", "close-location value weighted by dollar volume, 21 sessions (pressure proxy, not a flow)"),
    "jumps63": ("D", "number of 4-sigma relative moves in 63 sessions"),
}
MECH = [v for v in VARS if v not in ("E63", "vol", "size", "beta", "dist_high")]
VARS_EXTRA = {   # v1.1 dynamics variables (not in the v1.0 tables)
    "peerE21": ("D", "peers' mean 21-session own relative energy (peers in force at the date)"),
    "peerE63": ("D", "peers' mean 63-session own relative energy"),
    "E63_lag21": ("D", "own 63-session energy 21 sessions earlier"),
    "peerE63_lag21": ("D", "the same peers' mean 63-session energy 21 sessions earlier"),
    "c_earn": ("D", "relative return on earnings-window days (63 sessions, sigma sqrt 63; only with coverage)"),
    "c_jump": ("D", "relative return on non-earnings 4-sigma days"),
    "c_on": ("D", "overnight relative return on the other days"),
    "c_id": ("D", "intraday relative return on the other days"),
    "c_miss": ("D", "relative return on days without an opening price (split unknown)"),
}
V10_VARS = ("on_63", "id_63", "earn_63", "size", "abvol", "amihud", "press", "updvol_63")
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
        f["size_v10"] = np.log(np.nanmean(v, axis=0))
        f["size"] = np.log(np.nanmean(S["dv_raw"][max(0, t - 19):t + 1, cols].astype(float), axis=0))
        f["beta"] = S["beta_ff"][t, cols]
        z = S["z"].astype(float)
        Z63 = z[t - 62:t + 1, cols]
        Zf = np.nan_to_num(Z63)
        pos = np.where(Zf > 0, Zf, 0.0)
        top5 = -np.sort(-pos, axis=0)[:5].sum(0)
        f["conc5_63"] = np.where(pos.sum(0) > 0, top5 / np.maximum(pos.sum(0), 1e-12), np.nan)
        sc = sig * np.sqrt(63)
        zon10 = np.nan_to_num(S["z_on_v10"][t - 62:t + 1, cols].astype(float))
        f["on_63_v10"] = zon10.sum(0) / sc
        f["id_63_v10"] = (Zf.sum(0) - zon10.sum(0)) / sc
        # v1.1 K2: overnight and intraday with the same market and sector attribution; they sum to the total exactly
        zon = S["z_on"][t - 62:t + 1, cols].astype(float)
        zid = S["z_id"][t - 62:t + 1, cols].astype(float)
        spl = np.isfinite(zon) & np.isfinite(Z63)
        f["on_cov"] = np.where(np.isfinite(Z63).sum(0) > 0, spl.sum(0) / np.maximum(np.isfinite(Z63).sum(0), 1), np.nan)
        okc = f["on_cov"] >= 0.8
        f["on_63"] = np.where(okc, np.where(spl, zon, 0).sum(0) / sc, np.nan)
        f["id_63"] = np.where(okc, np.where(spl, zid, 0).sum(0) / sc, np.nan)
        we = EW[t - 62:t + 1, J]
        ew = (we >= 0) & (we <= t)                          # only earnings windows that had ended by the close of t
        f["earn_63_v10"] = np.where(ew.any(0), (Zf * ew).sum(0) / sc, 0.0) if S.get("EW_ok") else np.full(n, np.nan)
        # v1.1 K3: coverage = a vendor listing for the name within COV_SESSIONS before t (point in time)
        el = S["EL"][t, J].astype(int) if "EL" in S else np.full(n, -1)
        covered = (el >= 0) & (t - el <= COV_SESSIONS) & bool(S.get("EW_ok"))
        f["earn_status"] = np.where(~covered, 0, np.where(ew.any(0), 2, 1)).astype(float)
        f["earn_63"] = np.where(covered, (Zf * ew).sum(0) / sc, np.nan)
        # v1.1 composition of the 63-session relative return: each day in exactly one bucket
        jm = S["jump"][t - 62:t + 1, cols] & np.isfinite(Z63)
        e_day = ew & covered[None, :] & np.isfinite(Z63)
        j_day = jm & ~e_day
        s_day = spl & ~e_day & ~j_day
        m_day = np.isfinite(Z63) & ~e_day & ~j_day & ~s_day
        f["c_earn"] = np.where(covered, np.where(e_day, Zf, 0).sum(0) / sc, np.nan)
        f["c_jump"] = np.where(j_day, Zf, 0).sum(0) / sc
        f["c_on"] = np.where(s_day, np.nan_to_num(zon), 0).sum(0) / sc
        f["c_id"] = np.where(s_day, np.nan_to_num(zid), 0).sum(0) / sc
        f["c_miss"] = np.where(m_day, Zf, 0).sum(0) / sc
        f["c_total"] = Zf.sum(0) / sc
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
        f["updvol_63_v10"] = np.log(upv / dnv)
        dd_ = S["dv_raw"][t - 62:t + 1, cols].astype(float)      # v1.1: dollar volume (a split inside the window cannot move it)
        f["updvol_63"] = np.log(np.nanmean(np.where(Z63 > 0, dd_, np.nan), axis=0) / np.nanmean(np.where(Z63 < 0, dd_, np.nan), axis=0))
        coh = S["COH"]
        f["coh"] = coh[t, cols].astype(float)
        f["dcoh63"] = coh[t, cols].astype(float) - coh[t - 63, cols].astype(float)
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        e63_all = energy(S, "MS", 63, t, np.arange(len(relc)))
        e21_prev = energy(S, "MS", 21, t - 21, np.arange(len(relc)))
        e21_all = energy(S, "MS", 21, t, np.arange(len(relc)))
        e63_prev = energy(S, "MS", 63, t - 21, np.arange(len(relc)))
        f["E63_lag21"] = e63_prev[cols]
        if k >= 0:
            pe = S["PEER_SETS"][k][cols]                       # peers in force at t (decided at the last weekly update)
            okp = pe >= 0
            pv = np.where(okp, e63_all[np.maximum(pe, 0)], np.nan)
            f["peer_breadth"] = np.where(okp.sum(1) >= 5, np.nansum(pv > 0, axis=1) / np.maximum(np.isfinite(pv).sum(1), 1), np.nan)
            f["lead_gap"] = f["E63"] - np.nanmean(pv, axis=1)
            pp = np.where(okp, e21_prev[np.maximum(pe, 0)], np.nan)
            f["peers_prior"] = np.nanmean(pp, axis=1)
            enough = np.isfinite(pv).sum(1) >= 5
            f["peerE63"] = np.where(enough, np.nanmean(pv, axis=1), np.nan)
            f["peerE21"] = np.where(enough, np.nanmean(np.where(okp, e21_all[np.maximum(pe, 0)], np.nan), axis=1), np.nan)
            f["peerE63_lag21"] = np.where(enough, np.nanmean(np.where(okp, e63_prev[np.maximum(pe, 0)], np.nan), axis=1), np.nan)
        else:
            f["peer_breadth"] = f["lead_gap"] = f["peers_prior"] = np.full(n, np.nan)
            f["peerE63"] = f["peerE21"] = f["peerE63_lag21"] = np.full(n, np.nan)
        lr = S["lr"][t - 251:t + 1, J].astype(float)
        fm = S["fM"][t - 251:t + 1]
        dn, upm = (fm < 0) & np.isfinite(fm), (fm > 0) & np.isfinite(fm)
        lrn = np.nan_to_num(lr)
        bd = (lrn[dn] * fm[dn][:, None]).sum(0) / max((fm[dn] ** 2).sum(), 1e-12)
        bu = (lrn[upm] * fm[upm][:, None]).sum(0) / max((fm[upm] ** 2).sum(), 1e-12)
        f["dn_asym"] = bd - bu
        f["abvol"], f["amihud"] = S["dv_ratio_l"][t, cols].astype(float), S["amihud_l"][t, cols].astype(float)
        f["press"], f["jumps63"] = S["pressure"][t, cols].astype(float), S["jumps63"][t, cols].astype(float)
        f["abvol_v10"], f["amihud_v10"] = S["dv_ratio_l_v10"][t, cols].astype(float), S["amihud_l_v10"][t, cols].astype(float)
        f["press_v10"] = S["pressure_v10"][t, cols].astype(float)
        lr63 = S["lr"][t - 62:t + 1, J].astype(float)
        f["vol63_raw"] = np.nanstd(lr63, axis=0) * np.sqrt(252)          # total (not residual) volatility, for absolute ranks
    return f


def outcomes_v10(S, A, cal, t, cols):
    """v1.0 outcomes, unchanged, kept for the comparison: the path is read from fill-forward closes (so a name whose
    data ends without a QC delisting event keeps a flat price while the factors move on), and a name that stopped
    trading counts as complete at its last price."""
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


def fwd_energy(S, cols, t, h, nm="MS"):
    """standardised layer sum over sessions t+1..t+h / sqrt(h) (an outcome: future information); NaN if fewer than 80%
    of those sessions have a value or the window passes the data end"""
    cs, cn = S["CS_" + nm], S["CN_" + nm]
    if t + h > cs.shape[0] - 1:
        return np.full(len(cols), np.nan)
    n_ = cn[t + h, cols] - cn[t, cols]
    return np.where(n_ >= 0.8 * h, (cs[t + h, cols] - cs[t, cols]) / np.sqrt(h), np.nan)


def outcomes(S, A, cal, t, cols):
    """v1.1 (K4) realised paths after t (sessions t+1..t+h): relative return with the loadings fixed at t, raw return,
    relative drawdown, best and worst relative excursion, raw drawdown. The path is read from real trades only and ends
    at the last real trade in the window (or a QC delisting event); after that nothing is known, so an outcome is
    complete only if the name traded to the end of the horizon. 'stopped' rows keep their values to the last trade (the
    last-trade variant) and are reported separately with bounds; 'stop_event' = the stop matches a QC delisting event.
    Also: own and peer forward energies (peers in force at t) over 63 and 189 sessions."""
    relc = S["relc"]
    J = relc[cols]
    T = len(cal)
    H = max(OUT_H)
    hi = min(t + H, T - 1)
    hi2 = min(t + H + STALE_MAX, T - 1)                 # look a little past the window: a one-day gap at t + 252 is no stop
    RE = A["REAL"][t:hi2 + 1, J].copy()
    RE[0] = True
    evk = np.full(len(cols), 10 ** 6)
    dm = S.get("DLMAT")
    if dm is not None:                                  # the first QC delisting event on or after t ends the path there
        ev = dm[J]
        ev = np.where(ev >= t, ev, 10 ** 6).min(1)
        evk = np.where(ev <= hi2, ev - t, 10 ** 6)
        RE &= (np.arange(RE.shape[0])[:, None] <= evk[None, :])
    last = RE.shape[0] - 1 - np.argmax(RE[::-1], axis=0)   # last real trade in [t, hi2] (0 at least: the date itself)
    L = np.where(RE[:hi - t + 1], np.log(A["C"][t:hi + 1, J].astype(float)), np.nan)
    L[0] = np.log(A["C"][t, J].astype(float))           # the price at the date (a real trade within STALE_MAX sessions)
    # sessions since the last real trade, at each offset (a halt: the price at t + k would be stale)
    idx_ = np.where(RE[:hi - t + 1], np.arange(hi - t + 1)[:, None], -10 ** 6)
    stale = np.arange(hi - t + 1)[:, None] - np.maximum.accumulate(idx_, axis=0)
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
        inside = t + h <= T - 1
        stopped = (last < k) & inside                          # no real trade from before t + k to past the window end
        fresh = stale[k] <= STALE_MAX                          # a real trade within STALE_MAX sessions on or before t + k
        out[h] = dict(rel=seg_rel[-1], raw=seg_raw[-1], reldd=(rm - seg_rel).max(0), mfe=seg_rel.max(0), mae=seg_rel.min(0),
                      rawdd=1 - np.exp(-(rpm - seg_raw).max(0)), stopped=stopped, stop_event=stopped & (evk <= k),
                      complete=inside & ~stopped & fresh, delisted=stopped)
    pk = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
    for h in (63, 189):
        out[h]["fwdE"] = fwd_energy(S, cols, t, h)
        if pk >= 0:
            pe = S["PEER_SETS"][pk][cols]
            fa = fwd_energy(S, np.arange(len(relc)), t, h)
            pv = np.where(pe >= 0, fa[np.maximum(pe, 0)], np.nan)
            out[h]["peer_fwdE"] = np.where(np.isfinite(pv).sum(1) >= 5, np.nanmean(pv, axis=1), np.nan)
        else:
            out[h]["peer_fwdE"] = np.full(len(cols), np.nan)
    return out


def observation_record(S, A, U, cal, EW, doubt=()):
    """one row per (weekly observation date, name in either study population): states at the date and realised outcomes.
    in_v10: the v1.0 population (adjusted dollar volume, no staleness or identity check). in_v11: raw dollar volume,
    a real trade within STALE_MAX sessions, identity not doubtful. Both are kept so the corrections can be compared."""
    relc = S["relc"]
    T = len(cal)
    wk = pd.Series(np.arange(T), index=cal).groupby(cal.to_period("W-FRI")).max().to_numpy()
    lo, hi = pd.Timestamp(OBS_FROM), pd.Timestamp(OBS_TO)
    dates = [int(t) for t in wk if lo <= cal[t] <= hi and t >= 260]
    cnt_obs = np.cumsum(np.isfinite(S["z"]), axis=0)
    REALr = A["REAL"][:, relc]
    lastreal = pd.DataFrame(np.where(REALr, np.arange(T)[:, None], np.nan)).ffill().to_numpy()
    bad = np.zeros(len(relc), bool)
    bad[[int(S["relpos"][j]) for j in doubt if S["relpos"][j] >= 0]] = True
    rows = []
    t0 = _time.time()
    for n_d, t in enumerate(dates):
        J = relc
        with np.errstate(all="ignore"):
            dv20 = np.nanmean(np.where(A["REAL"][t - 19:t + 1, J], A["C"][t - 19:t + 1, J] * A["V"][t - 19:t + 1, J], np.nan), axis=0)
            dv20r = np.nanmean(S["dv_raw"][t - 19:t + 1].astype(float), axis=0)
        base = (S["OBS"][t, J] & (S["PRC"][t, J] >= MIN_PRICE) & (cnt_obs[t] >= MIN_HIST) & np.isfinite(S["sig_ff"][t]) &
                np.isfinite(A["C"][t, J]))
        ok10 = base & (dv20 >= MIN_DV)
        ok11 = base & (dv20r >= MIN_DV) & (t - lastreal[t] <= STALE_MAX) & ~bad
        cols = np.nonzero(ok10 | ok11)[0]
        if not len(cols):
            continue
        f = obs_features(S, A, EW, t, cols)
        o = outcomes(S, A, cal, t, cols)
        o10 = outcomes_v10(S, A, cal, t, cols)
        D = pd.DataFrame(f)
        D.insert(0, "col", cols)
        D.insert(0, "t", t)
        D["w"] = n_d
        D["in_v10"], D["in_v11"] = ok10[cols], ok11[cols]
        D["sector"] = S["SEC"][t, relc[cols]]
        D["in_rel"] = S["REL"][t, relc[cols]]
        D["in_trade"] = S["TRD"][t, relc[cols]]
        D["rel63_past"] = np.nansum(S["z"][t - 62:t + 1, cols].astype(float), axis=0)
        D["sig_t"] = S["sig_ff"][t, cols]
        for k_, j_ in (("mkt_vol", 1), ("mkt_breadth", 2), ("mkt_corr", 5)):
            D[k_] = S["m_level"][t, j_]
        for h, d in o.items():
            for k_, v_ in d.items():
                D[f"{k_}_{h}"] = v_
        for h, d in o10.items():
            if h == 21:
                continue
            for k_ in ("rel", "raw", "reldd", "rawdd", "complete", "delisted"):
                D[f"{k_}_v10_{h}"] = d[k_]
        rows.append(D)
        if n_d % 26 == 0:
            el = _time.time() - t0
            print(f"   {cal[t].date()}: {len(cols):,} names observed ({el:.0f}s, about {el / (n_d + 1) * (len(dates) - n_d - 1):.0f}s left)")
    R = pd.concat(rows, ignore_index=True)
    for c_ in R.columns:
        if R[c_].dtype == np.float64 and c_ not in ("t",):
            R[c_] = R[c_].astype(np.float32)
    R["date"] = cal[R["t"].to_numpy()]
    R["month"] = R["date"].dt.to_period("M").astype(str)
    yr = R["date"].dt.year.to_numpy()
    lab = np.full(len(R), None, object)
    for nm_, y0, y1 in SUBP:
        lab[(yr >= y0) & (yr <= y1)] = nm_
    R["period"] = lab
    lev, sd = S["m_level"], None
    for nm, k in (("m_vol", 1), ("m_breadth", 2), ("m_corr", 5)):
        x = pd.Series(lev[:, k])
        q1 = x.expanding(min_periods=250).quantile(1 / 3).to_numpy()
        q2 = x.expanding(min_periods=250).quantile(2 / 3).to_numpy()
        tt = R["t"].to_numpy()
        lab = np.where(lev[tt, k] <= q1[tt], "low", np.where(lev[tt, k] <= q2[tt], "mid", "high")).astype(object)
        lab[~(np.isfinite(q1[tt]) & np.isfinite(q2[tt]) & np.isfinite(lev[tt, k]))] = None   # not enough history yet
        R[nm] = lab
    print(f"Observation record: {len(R):,} rows on {R['t'].nunique()} weekly dates ({int(R['in_v11'].sum()):,} in the v1.1 population, "
          f"{int(R['in_v10'].sum()):,} in v1.0's); {R['col'].nunique():,} names; v1.1 complete 252-session outcomes "
          f"{R.loc[R['in_v11'], 'complete_252'].mean():.3f}; stopped trading within 252 sessions {R.loc[R['in_v11'], 'stopped_252'].mean():.4f}")
    return R


def view(Rall, which="v11"):
    """the record as one population sees it: v11 = corrected measurements; v10 = v1.0's population, features and
    outcomes under their v1.0 names (for the side-by-side comparison)"""
    if which == "v11":
        return Rall[Rall["in_v11"].to_numpy(bool)].reset_index(drop=True)
    D = Rall[Rall["in_v10"].to_numpy(bool)].reset_index(drop=True).copy()
    for v in V10_VARS:
        D[v] = D[v + "_v10"]
    for h in (63, 189, 252):
        for k_ in ("rel", "raw", "reldd", "rawdd", "complete", "delisted"):
            D[f"{k_}_{h}"] = D[f"{k_}_v10_{h}"]
    return D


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
        # v1.1: absolute (price) outcomes kept apart from relative ones. abs_trend = top (1 - q_tr) of the raw return in
        # units of the stock's own total volatility, a positive raw return, and a raw drawdown (log) of at most TREND_DD
        # of the raw gain; abs_up = the raw price rose
        va = (R[f"raw_{h}"] / (R["vol63_raw"] * np.sqrt(h / 252.0))).where(ok)
        ha = va.groupby(R["t"]).transform(lambda x: x.quantile(q_tr))
        ddl = -np.log(np.clip(1 - R[f"rawdd_{h}"].astype(float), 1e-9, None))
        at = (va >= ha) & (R[f"raw_{h}"] > 0) & (ddl <= TREND_DD * R[f"raw_{h}"].clip(lower=0))
        out[f"abs_trend_{h}"] = np.where(ok, at.to_numpy(), np.nan)
        out[f"abs_up_{h}"] = np.where(ok, (R[f"raw_{h}"] > 0).to_numpy(), np.nan)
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
        if "abs_trend_189" in C:
            ug, m, n_, bm = boot_means(R["month"], g, C["abs_trend_189"], block=9)
            if 0 in ug and 2 in ug:
                r["H-L abs_trend189 (pp)"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)
        if "stopped_252" in R:
            st = R["stopped_252"].to_numpy(bool)
            r["stopped252 L/H"] = f"{np.mean(st[g == 0]):.3f}/{np.mean(st[g == 2]):.3f}" if (g == 0).any() and (g == 2).any() else ""
        rows.append(r)
        sr = dict(variable=v)
        for p in SUBP_LABELS:
            msk = (R["period"] == p).to_numpy()
            ug, m, n_, bm = boot_means(R["month"][msk], g[msk], C["trend_189"][msk], block=9)
            if 0 in ug and 2 in ug:
                d, lo, hi = diff_ci(ug, bm, m, 0, 2)
                sr[p] = fmt_ci(d, lo, hi, pct=True)
                sr[p + "_d"], sr[p + "_sig"] = d, (lo > 0 or hi < 0)
        sign_rows.append(sr)
    T = pd.DataFrame(rows).set_index("variable")
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    chance([c for c in T.to_numpy().ravel()])
    S_ = pd.DataFrame(sign_rows).set_index("variable")
    print("\nH-L difference in P(trend over 189 sessions) by period (percentage points):")
    print(S_[[c for c in SUBP_LABELS if c in S_.columns]].to_string())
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
            for p in SUBP_LABELS:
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
                             size_of.get(r.col, 1), size_of[p], R.at[ip, "size"], R.at[ip, "complete_63"] and R.at[ic, "complete_63"]))
    P_ = pd.DataFrame(rows, columns=["t", "leader", "follower", "f21", "f63", "p21", "p63", "lead_size", "fol_size", "fol_dv", "complete"])
    if not len(P_):
        print("no impulse events")
        return P_
    P_ = P_[P_["complete"].astype(bool)]                  # follower and placebo both traded to the end of 63 sessions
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
def find_col(S, U, name, date=None):
    """a full security id, or a ticker: the id that carried the ticker at `date` (else any time in the period; an
    ambiguous ticker is reported, never guessed)"""
    relc = S["relc"]
    for k, j in enumerate(relc):
        if U["sids"][j] == name:
            return k
    hits = [k for k, j in enumerate(relc) if any(t_ == name for _, t_ in U["TKH"].get(U["sids"][j], []))]
    if date is not None and hits:
        at = [k for k in hits if tk_at(U, relc[k], date) == name]
        if not at:
            print(f"(note: {name} was not the ticker of this id on {pd.Timestamp(date).date()}; it carried it at another time)")
        hits = at or hits
    if len(hits) > 1:
        print(f"{name}: carried by {len(hits)} ids in the period (" + ", ".join(U["sids"][relc[k]] for k in hits) +
              "); pass the full id")
        return None
    return hits[0] if hits else None


def show_stock(name, date, steps=21, span=252, B=None):
    """print a stock's states every `steps` sessions from date - span to date + span, its realised path after the date,
    and its peers at the date. Usage after the run: show_stock("AAPL", "2003-06-30")."""
    B = B or B_CUR
    S, A, U, cal, EW = B["S"], B["A"], B["U"], B["cal"], B["EW"]
    c = find_col(S, U, name, date)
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
    print(f"{tk_label(U, j, cal[t0])} around {cal[t0].date()}, every {steps} sessions:")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:+.2f}"))
    k = int(np.searchsorted(S["PEER_T"], t0, side="right")) - 1
    if k >= 0:
        pe = [p for p in S["PEER_SETS"][k][c] if p >= 0]
        e63 = energy(S, "MS", 63, t0, np.array(pe)) if pe else []
        print("peers at the date (from co-movement up to it; ticker at the date): " +
              ", ".join(f"{tk_at(U, S['relc'][p], cal[t0])} ({e:+.2f})" for p, e in zip(pe, e63)))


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
        j = B_CUR["S"]["relc"][r.col]
        print(f"\n{'TREND' if flag == 'tr' else 'FAILED'}: {tk_label(B_CUR['U'], j, r.date)}, observed {r.date.date()}, realised "
              f"relative return 63 / 189 / 252 sessions {r.rel_63:+.2f} / {r.rel_189:+.2f} / {r.rel_252:+.2f}, relative drawdown "
              f"{r.reldd_252:.2f}; raw return 252 {r.raw_252:+.2f}")
        show_stock(B_CUR["U"]["sids"][j], str(r.date.date()), steps=42, span=210, B=B_CUR)


def t_findings(T4s, T5, legend=True):
    banner("T11  RELATIONSHIPS THAT HELD, REVERSED OR WERE NOT FOUND (from T4 by period and T5 at 189 sessions)")
    rows = []
    for v in MECH:
        r = dict(variable=v, kind=VARS[v][0])
        if v in T4s.index:
            pr = [(T4s.at[v, p + "_d"], T4s.at[v, p + "_sig"]) for p in SUBP_LABELS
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


# %% [12b] DYNAMICS (v1.1): how relationships develop, what moves first, and whether it was visible before the outcome
# Two alignments, always labelled:
#   ACTIONABLE  an onset is a weekly date at which a stock enters the emerging fifth (trailing 63-session relative return)
#               after ONSET_GAP weekly dates outside it; everything at and before the onset was known at that date
#   RETRO       the start (trough) of a retrospective swing episode (theta 3); the alignment itself uses the future and
#               is descriptive only
# Stock variables in the profiles are within-date percentile ranks minus 0.5 (so a market-wide shift cannot create a
# difference); market variables are levels of the OBS-001 market state. Absolute and relative outcomes are separate.
FIND = {}                                   # per period: the key numbers the findings frame reads
PROF = ["E21", "E63", "peerE21", "peerE63", "lead_gap", "EU63", "EP63", "coh", "dcoh63", "peer_breadth", "abvol", "amihud",
        "press", "updvol_63", "on_63", "id_63", "earn_63", "jumps63", "newhigh_126"]
PROF_MKT = ["mkt_breadth", "mkt_corr", "mkt_vol"]
SHOW_OFF = (-26, -13, -4, -1, 0, 4, 13, 26, 52)


def chance(cells, level=0.10):
    """how many of a table's intervals exclude 0, against how many would by chance if nothing were there"""
    cells = [c for c in cells if isinstance(c, str) and "[" in c]
    k = sum(c.rstrip().endswith("*") for c in cells)
    CHANCE.append((_BAN[0], _BAN[1], k, len(cells)))
    if cells:
        print(f"[chance check: {k} of {len(cells)} intervals exclude 0; with no relationship at all about {level * len(cells):.0f} "
              f"would (90% intervals). Compare with the NULL MARKET run before reading any single one.]")
    return k, len(cells)


def lagjoin(R, cols, k):
    """values of `cols` for the same stock k weekly dates later (k < 0: earlier); NaN when it was not observed then"""
    key = R["col"].to_numpy().astype(np.int64) * 100000 + R["w"].to_numpy().astype(np.int64)
    pos = pd.Index(key).get_indexer(key + k)
    out = {}
    for c in cols:
        v = R[c].to_numpy(float)
        out[c] = np.where(pos >= 0, v[np.maximum(pos, 0)], np.nan)
    return pd.DataFrame(out, index=R.index)


def xpct(R, cols):
    return pd.DataFrame({c: R.groupby("t")[c].rank(pct=True) - 0.5 for c in cols if c in R}, index=R.index)


def boot1(month, y, block):
    """mean of y and its 90% interval from blocks of consecutive months"""
    ug, m, n_, bm = boot_means(month, np.zeros(len(y)), np.asarray(y, float), block=block)
    if not len(m):
        return np.nan, np.nan, np.nan, 0
    return m[0], np.nanquantile(bm[:, 0], 0.05), np.nanquantile(bm[:, 0], 0.95), int(n_[0])


def ci_s(y, month, block, pct=False):
    m, lo, hi, n = boot1(month, y, block)
    return fmt_ci(m, lo, hi, pct=pct) if n >= 30 else ""


def fm(R, y, xs, demean_sector=True, min_n=40):
    """Fama-MacBeth: one cross-sectional regression per weekly date of y on the regressors standardised within the date
    (sector means removed first when demean_sector); returns the per-date coefficients (units of y per 1 SD of x)"""
    rows = []
    cols = [y] + xs
    for t, D in R.groupby("t"):
        M = D[cols + (["sector"] if demean_sector else [])].dropna()
        if len(M) < max(min_n, 4 * len(xs)):
            continue
        V = M[cols].astype(float)
        if demean_sector:
            V = V - V.groupby(M["sector"].to_numpy()).transform("mean")
        X = V[xs].to_numpy()
        sd = X.std(0)
        keep = sd > 1e-12                  # a regressor with no variation on this date gets no coefficient (the date stays)
        if not keep.any():
            continue
        Xd = np.column_stack([np.ones(len(V)), (X[:, keep] - X[:, keep].mean(0)) / sd[keep]])
        b = np.linalg.lstsq(Xd, V[y].to_numpy(), rcond=None)[0]
        coef = np.full(len(xs), np.nan)
        coef[keep] = b[1:]
        rows.append([t] + list(coef))
    return pd.DataFrame(rows, columns=["t"] + xs)


def fm_ci(Cf, cal, x, block):
    if Cf is None or not len(Cf) or x not in Cf:
        return np.nan, np.nan, np.nan, ""
    mo = cal[Cf["t"].to_numpy()].to_period("M").astype(str)
    m, lo, hi, n = boot1(mo, Cf[x].to_numpy(), block)
    return m, lo, hi, (fmt_ci(m, lo, hi) + f" ({n} dates)" if n else "")


def first_sep(cells):
    """first offset whose interval excludes 0 there and at the next offset, with the same sign"""
    offs = sorted(cells)
    for a, b in zip(offs, offs[1:]):
        (da, la, ha), (db, lb, hb) = cells[a], cells[b]
        if ((la > 0 and lb > 0) or (ha < 0 and hb < 0)):
            return a
    return None


def d_absrel(R, C, cal):
    banner("D1  ABSOLUTE AGAINST RELATIVE OUTCOMES of emerging stocks (relative = market and sector removed; absolute = the "
           "raw price path). A relative trend that lost money is a stock that only declined less than its market")
    em = C["emerging"].astype(bool)
    rows = []
    for h in (63, 189, 252):
        ok = em & R[f"complete_{h}"].to_numpy(bool)
        rt, at, up = C[f"trend_{h}"] == 1, C[f"abs_trend_{h}"] == 1, C[f"abs_up_{h}"] == 1
        for lab in ["all"] + SUBP_LABELS:
            m = ok & ((R["period"] == lab).to_numpy() if lab != "all" else True)
            if m.sum() < 50:
                continue
            mo = R["month"].to_numpy()[m]
            r = dict(horizon=h, period=lab, rows=int(m.sum()), P_rel_trend=rt[m].mean(), P_abs_trend=at[m].mean(),
                     P_both=(rt & at)[m].mean(), P_price_up=up[m].mean())
            sub = m & rt
            r["P(price fell | rel trend)"] = ci_s((~up[sub]).astype(float), R["month"].to_numpy()[sub], max(1, h // 21), pct=True)
            sub2 = m & at
            r["P(rel trend | abs trend)"] = rt[sub2].mean() if sub2.sum() else np.nan
            rows.append(r)
    T = pd.DataFrame(rows)
    print(T.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    FIND["absrel"] = T
    return T


def onset_table(R, C):
    """ACTIONABLE onsets: emerging at w, not emerging at any of the previous ONSET_GAP weekly dates (observed at 9 of them)"""
    em = pd.Series(C["emerging"].astype(float), index=R.index)
    R2 = R[["col", "w"]].assign(em=em)
    any_em, n_obs = np.zeros(len(R)), np.zeros(len(R))
    for k in range(1, ONSET_GAP + 1):
        v = lagjoin(R2, ["em"], -k)["em"].to_numpy()
        any_em += np.nan_to_num(v)
        n_obs += np.isfinite(v)
    return C["emerging"].astype(bool) & (any_em == 0) & (n_obs >= 9)


def profiles(R, rows_idx, groups, offs=W_OFF, block=6):
    """event-time profiles of PROF (percentile) and PROF_MKT (level) for the rows in rows_idx (anchor rows), grouped by
    `groups` (1 continuation, 0 failure); returns per variable and offset: group means, difference with interval, and the
    paired change from the earliest offset for all anchors"""
    Xp = xpct(R, PROF)
    for c in PROF_MKT:
        Xp[c] = R[c].astype(float)
    Xp["col"], Xp["w"] = R["col"], R["w"]
    VAR = PROF + PROF_MKT
    sub_mo = R["month"].to_numpy()[rows_idx]
    g = np.asarray(groups)
    vals = {}
    for k in offs:
        L = lagjoin(Xp, VAR, k).to_numpy()[rows_idx]
        vals[k] = L
    out = {}
    for iv, v in enumerate(VAR):
        cells, dep, means = {}, {}, {}
        base = vals[min(offs)][:, iv]
        for k in offs:
            y = vals[k][:, iv]
            ok = np.isfinite(y) & np.isfinite(g)
            ug, m, n_, bm = boot_means(sub_mo[ok], g[ok].astype(int), y[ok], block=block)
            if 0 in ug and 1 in ug:
                d, lo, hi = diff_ci(ug, bm, m, 0, 1)
                cells[k] = (d, lo, hi)
                means[k] = (m[list(ug).index(1)], m[list(ug).index(0)])
            dd = y - base
            okd = np.isfinite(dd)
            if okd.sum() >= 30:
                mm, lo, hi, n = boot1(sub_mo[okd], dd[okd], block)
                dep[k] = (mm, lo, hi)
        out[v] = dict(cells=cells, dep=dep, means=means, first_sep=first_sep(cells), first_dep=first_sep({k: x for k, x in dep.items() if k > min(offs)}))
    return out


def print_profiles(P, title, unit):
    rows = []
    for v, d in P.items():
        r = dict(variable=v)
        for k in SHOW_OFF:
            if k in d["cells"]:
                r[f"{k:+d}"] = fmt_ci(*d["cells"][k])
        r["first separation"] = "" if d["first_sep"] is None else f"{d['first_sep']:+d}w"
        r["first departure (all)"] = "" if d["first_dep"] is None else f"{d['first_dep']:+d}w"
        rows.append(r)
    print(title)
    Tp = pd.DataFrame(rows).set_index("variable")
    print(Tp.to_string())
    pre = [x for x in Tp.columns if x.startswith("-") or x == "+0"]
    chance([c for c in Tp[pre].to_numpy().ravel()])     # only offsets at or before the anchor: later ones separate by construction
    print("Cells after the anchor (+1w and later) differ by construction (continuation is defined by those later returns); "
          "they show how the paths unfold, not evidence. Evidence is at -1w and earlier, and at +0w for ACTIONABLE anchors.")
    print(f"Cells: continuation minus failure, {unit}, 90% interval by blocks of consecutive months as long as the outcome horizon; * excludes 0. "
          "first separation: first weekly offset where continuation and failure differ there and at the next offset. "
          f"first departure: first offset after {min(W_OFF)}w where the mean of all anchors has moved from its {min(W_OFF)}w value.")


def d_onsets(R, C, EPS, cal):
    banner("D2  WHAT CHANGES FIRST: event-time profiles around ACTIONABLE onsets (known at the date) and RETRO episode starts "
           "(known only afterwards)")
    on = onset_table(R, C)
    idx = np.nonzero(on.to_numpy() if hasattr(on, "to_numpy") else on)[0]
    print(f"ACTIONABLE onsets: {len(idx):,} (stock entered the emerging fifth after {ONSET_GAP} weekly dates outside it)")
    res = {}
    for h, lab in ((189, "9-month relative trend vs failure"), (252, "12-month relative trend vs failure")):
        g = np.where(C[f"trend_{h}"][idx] == 1, 1.0, np.where(C[f"fail_{h}"][idx] == 1, 0.0, np.nan))
        if np.isfinite(g).sum() < 100:
            continue
        print(f"\n[{lab}] continuation {int((g == 1).sum()):,}, failure {int((g == 0).sum()):,}")
        P = profiles(R, idx, g, block=h // 21)
        print_profiles(P, f"ACTIONABLE onset profiles ({lab}); offsets in weeks from the onset", "percentile points (market: level)")
        res[f"act_{h}"] = P
    g = np.where(C["abs_trend_189"][idx] == 1, 1.0, np.where(C["abs_up_189"][idx] == 0, 0.0, np.nan))
    if np.isfinite(g).sum() >= 100:
        print(f"\n[absolute: 9-month price trend vs price fell] continuation {int((g == 1).sum()):,}, failure {int((g == 0).sum()):,}")
        P = profiles(R, idx, g, block=9)
        print_profiles(P, "ACTIONABLE onset profiles (absolute outcomes)", "percentile points (market: level)")
        res["act_abs_189"] = P
    # three-month-only continuation against nine-month continuation (does early strength decay?)
    g = np.where(C["trend_189"][idx] == 1, 1.0, np.where((C["trend_63"][idx] == 1) & (C["trend_189"][idx] == 0), 0.0, np.nan))
    if np.isfinite(g).sum() >= 100:
        print(f"\n[9-month trend vs a 3-month trend that did not last to 9 months] {int((g == 1).sum()):,} vs {int((g == 0).sum()):,}")
        P = profiles(R, idx, g, block=9)
        print_profiles(P, "ACTIONABLE onset profiles (lasting vs decaying)", "percentile points (market: level)")
        res["act_decay"] = P
    # RETRO alignment
    E = EPS.get(3.0)
    if E is not None and len(E):
        wk_t = np.sort(R["t"].unique())
        tw = dict(zip(R["t"].to_numpy(), R["w"].to_numpy()))     # session -> weekly index w (w also counts skipped dates)
        Rk = R.set_index(["col", "w"]).index
        st = E["start"].to_numpy()
        w0 = np.searchsorted(wk_t, st, side="right") - 1
        okw = (w0 >= 0) & (st >= wk_t[0]) & (st <= wk_t[-1])
        E2 = E[okw].assign(w=[tw[wk_t[i]] for i in w0[okw]])
        key = pd.MultiIndex.from_arrays([E2["col"].to_numpy(), E2["w"].to_numpy()])
        pos = Rk.get_indexer(key)
        E2 = E2[pos >= 0]
        idx_r = pos[pos >= 0]
        g = np.where(E2["trend"].to_numpy(), 1.0, 0.0)
        print(f"\nRETRO episode starts (theta 3) matched to an observed weekly row: {len(idx_r):,} ({int(g.sum()):,} trend episodes, "
              f"{int((g == 0).sum()):,} failed starts)")
        if len(idx_r) >= 100:
            P = profiles(R, idx_r, g, block=9)
            print_profiles(P, "RETRO start profiles (descriptive; the start is known only afterwards)", "percentile points (market: level)")
            res["retro"] = P
    # ordering: what departs first among continuing onsets
    if "act_189" in res:
        P = res["act_189"]
        order = sorted([(d["first_dep"] if d["first_dep"] is not None else 999, v) for v, d in P.items()])
        print("\nOrder of first departure from the -26 week value (all actionable onsets; '-' never departs):")
        print("   " + ";  ".join(f"{v} {('%+dw' % k) if k != 999 else '-'}" for k, v in order))
        sep = sorted([(d["first_sep"] if d["first_sep"] is not None else 999, v) for v, d in P.items()])
        print("Order of first separation of 9-month continuation from failure:")
        print("   " + ";  ".join(f"{v} {('%+dw' % k) if k != 999 else '-'}" for k, v in sep))
    try:
        import matplotlib.pyplot as plt
        show = ["E63", "peerE63", "lead_gap", "coh", "abvol", "press"]
        fig, axes = plt.subplots(2, 3, figsize=(15, 7))
        for ax, v in zip(axes.ravel(), show):
            for key_, ls in (("act_189", "-"), ("retro", ":")):
                if key_ not in res:
                    continue
                mm = res[key_][v]["means"]
                ks = sorted(mm)
                ax.plot(ks, [mm[k][0] for k in ks], ls, marker="o", ms=3, label=f"{'actionable' if key_ != 'retro' else 'retro'} continued")
                ax.plot(ks, [mm[k][1] for k in ks], ls, marker="x", ms=3, label=f"{'actionable' if key_ != 'retro' else 'retro'} failed")
            ax.axvline(0, color="grey", lw=0.8)
            ax.set_title(v)
            ax.legend(fontsize=7)
        plt.suptitle("M-001 v1.1: within-date percentile around onsets (weeks); solid actionable, dotted retrospective")
        plt.tight_layout()
        plt.show()
    except Exception as ex:
        print(f"(figure not drawn: {type(ex).__name__})")
    FIND["onsets"] = res
    return res, on


def d_leaders(R, C, on, cal):
    banner("D3  LEADERS, FOLLOWERS AND INDEPENDENT MOVERS at ACTIONABLE onsets (classified with information at the onset)")
    idx = np.nonzero(np.asarray(on))[0]
    D = R.iloc[idx]
    pe, pl, ol = D["peerE63"].to_numpy(float), D["peerE63_lag21"].to_numpy(float), D["E63_lag21"].to_numpy(float)
    cls = np.where(~np.isfinite(pe), None, np.where(pe <= 0, "independent (peers flat or falling)",
                   np.where(~(np.isfinite(pl) & np.isfinite(ol)), None, np.where(pl > ol, "follower (peers moved first)",
                                                                               "leader (moved before its peers)")))).astype(object)
    mo = D["month"].to_numpy()
    rows = []
    for c in ["leader (moved before its peers)", "follower (peers moved first)", "independent (peers flat or falling)"]:
        m = cls == c
        if m.sum() < 30:
            continue
        r = dict(cls=c, onsets=int(m.sum()), share=m.mean())
        for h in (63, 189, 252):
            r[f"P_trend{h}"] = np.nanmean(C[f"trend_{h}"][idx][m])
        r["P_abs_trend189"] = np.nanmean(C["abs_trend_189"][idx][m])
        r["P_fail189"] = np.nanmean(C["fail_189"][idx][m])
        r["P_severe252"] = np.nanmean(C["severe_252"][idx][m])
        r["own fwdE63"] = np.nanmean(D["fwdE_63"].to_numpy(float)[m])
        r["peers fwdE63"] = ci_s(D["peer_fwdE_63"].to_numpy(float)[m], mo[m], 3)
        r["peers fwdE189"] = np.nanmean(D["peer_fwdE_189"].to_numpy(float)[m])
        o, p = D["fwdE_63"].to_numpy(float)[m], D["peer_fwdE_63"].to_numpy(float)[m]
        ok = np.isfinite(o) & np.isfinite(p)
        if ok.sum():
            r["both continue 63"] = np.mean((o[ok] > 0) & (p[ok] > 0))
            r["own only"] = np.mean((o[ok] > 0) & (p[ok] <= 0))
            r["peers only"] = np.mean((o[ok] <= 0) & (p[ok] > 0))
            r["neither"] = np.mean((o[ok] <= 0) & (p[ok] <= 0))
        rows.append(r)
    T = pd.DataFrame(rows).set_index("cls")
    print(T.T.to_string(float_format=lambda x: f"{x:.3f}"))
    # differences against independent movers, with intervals, overall and by sub-period
    out = []
    for c in ["leader (moved before its peers)", "follower (peers moved first)"]:
        for lab in ["all"] + SUBP_LABELS:
            pm = (D["period"].to_numpy() == lab) if lab != "all" else np.ones(len(D), bool)
            gg = np.where(cls == c, 1, np.where(cls == "independent (peers flat or falling)", 0, -1))
            ok = pm & (gg >= 0)
            for key, yv, blk in (("P_trend189", C["trend_189"][idx], 9), ("P_abs_trend189", C["abs_trend_189"][idx], 9),
                                 ("peers fwdE63", D["peer_fwdE_63"].to_numpy(float), 3)):
                ug, m, n_, bm = boot_means(mo[ok], gg[ok], np.asarray(yv, float)[ok], block=blk)
                if 0 in ug and 1 in ug and n_.min() >= 20:
                    out.append(dict(comparison=c.split(" (")[0] + " - independent", period=lab, measure=key,
                                    diff=fmt_ci(*diff_ci(ug, bm, m, 0, 1), pct=key.startswith("P_"))))
    if out:
        print("\nDifferences against independent movers (P_ in percentage points):")
        print(pd.DataFrame(out).pivot_table(index=["comparison", "measure"], columns="period", values="diff", aggfunc="first").to_string())
    print("Definitions (fixed, sign-based, no fitted threshold): independent = the peers' mean 63-session energy at the onset is "
          "<= 0; otherwise follower = the peers' mean 63-session energy 21 sessions earlier exceeded the stock's own, leader = it "
          "did not. Peers are the 10 highest shrunk-correlation names from U_rel in force at the onset. fwdE: realised energy "
          "over the next 63 or 189 sessions (outcome). Classification is point in time; the outcomes are not.")
    FIND["leaders"] = dict(table=T, diffs=pd.DataFrame(out))
    return T


def pseudo_peers(R, S, seed=SEED + 21):
    """placebo peers for every row: 10 random names of the same sector observed on the same date, never one of the stock's
    real peers or the stock itself. Returns their mean past E63 / E21 and forward E63 / E189."""
    rng = np.random.default_rng(seed)
    relc = S["relc"]
    out = np.full((len(R), 4), np.nan)
    for t, D in R.groupby("t"):
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        if k < 0:
            continue
        cols = D["col"].to_numpy()
        e63, e21 = D["E63"].to_numpy(float), D["E21"].to_numpy(float)
        f63, f189 = D["fwdE_63"].to_numpy(float), D["fwdE_189"].to_numpy(float)
        sec = D["sector"].to_numpy()
        peers = S["PEER_SETS"][k][cols]
        posd = {c: i for i, c in enumerate(cols)}
        by_sec = defaultdict(list)
        for i, s_ in enumerate(sec):
            by_sec[s_].append(i)
        by_sec = {s_: np.array(v) for s_, v in by_sec.items()}
        ridx = D.index.to_numpy()
        for i in range(len(cols)):
            pool = by_sec[sec[i]]
            if len(pool) < 15:
                continue
            excl = {i} | {posd[p] for p in peers[i] if p >= 0 and p in posd}
            cand = rng.choice(pool, size=min(len(pool), 20), replace=False)
            cand = [c for c in cand if c not in excl][:PEER_N]
            if len(cand) < 5:
                continue
            cand = np.array(cand)
            out[ridx[i]] = (np.nanmean(e63[cand]), np.nanmean(e21[cand]), np.nanmean(f63[cand]), np.nanmean(f189[cand]))
    return pd.DataFrame(out, index=R.index, columns=["psE63", "psE21", "ps_fwdE_63", "ps_fwdE_189"])


def d_transmission(R, C, S, cal):
    banner("D4  RELATIVE-ENERGY TRANSMISSION (hypothesis A): does a stock's strength later appear in its peer group, beyond "
           "the group's own momentum, size, volatility, liquidity and sector, and beyond random same-sector names?")
    PS = pseudo_peers(R, S)
    D = pd.concat([R, PS], axis=1)
    # peers' mean size / vol / amihud on the same date (observed peers only)
    extra = np.full((len(D), 3), np.nan)
    for t, G in D.groupby("t"):
        k = int(np.searchsorted(S["PEER_T"], t, side="right")) - 1
        if k < 0:
            continue
        cols = G["col"].to_numpy()
        posd = {c: i for i, c in enumerate(cols)}
        F = G[["size", "vol", "amihud"]].to_numpy(float)
        pe = S["PEER_SETS"][k][cols]
        ridx = G.index.to_numpy()
        for i in range(len(cols)):
            ii = [posd[p] for p in pe[i] if p >= 0 and p in posd]
            if len(ii) >= 3:
                extra[ridx[i]] = np.nanmean(F[ii], axis=0)
    D["p_size"], D["p_vol"], D["p_amihud"] = extra[:, 0], extra[:, 1], extra[:, 2]
    D["rel_size"] = D["size"] - D["p_size"]
    out = {}
    specs = []
    for h, blk in ((63, 3), (189, 9)):
        y, yp = f"peer_fwdE_{h}", f"ps_fwdE_{h}"
        base_c = ["E21", "size", "vol"]
        Cr = fm(D, y, ["E63", "peerE63", "peerE21"] + base_c + ["p_size", "p_vol", "p_amihud"])
        Cp = fm(D, yp, ["E63", "psE63", "psE21"] + base_c)
        Cr2 = fm(D, y, ["E63", "peerE63", "peerE21"] + base_c)
        both = Cr2[["t", "E63"]].merge(Cp[["t", "E63"]], on="t", suffixes=("_r", "_p"))
        both["d"] = both["E63_r"] - both["E63_p"]
        mo = cal[both["t"].to_numpy()].to_period("M").astype(str)
        dm, dl, dh, dn = boot1(mo, both["d"].to_numpy(), blk)
        rows = [("own strength E63 -> peers' later energy (real peers, full controls)", fm_ci(Cr, cal, "E63", blk)[3]),
                ("   same, without the peer liquidity controls", fm_ci(Cr2, cal, "E63", blk)[3]),
                ("   placebo: own E63 -> random same-sector names' later energy", fm_ci(Cp, cal, "E63", blk)[3]),
                ("   real minus placebo (relationship-specific part)", fmt_ci(dm, dl, dh)),
                ("   peers' own past E63 -> their later energy (group momentum, control)", fm_ci(Cr, cal, "peerE63", blk)[3])]
        Cb = fm(D, f"fwdE_{h}", ["peerE63", "E63", "E21", "size", "vol"])
        Cbp = fm(D, f"fwdE_{h}", ["psE63", "E63", "E21", "size", "vol"])
        rows += [("peers' past E63 -> the stock's later energy (follower direction)", fm_ci(Cb, cal, "peerE63", blk)[3]),
                 ("   placebo: random same-sector names' past E63 -> the stock's later energy", fm_ci(Cbp, cal, "psE63", blk)[3]),
                 ("   the stock's own past E63 -> its later energy (own momentum, control)", fm_ci(Cb, cal, "E63", blk)[3])]
        print(f"\nHorizon {h} sessions (Fama-MacBeth over weekly dates, sector means removed; coefficient = later energy per "
              "1 SD of the regressor; 90% interval by month blocks):")
        for lab, v in rows:
            print(f"   {lab:92s} {v}")
        out[h] = dict(real=fm_ci(Cr, cal, "E63", blk)[:3], placebo=fm_ci(Cp, cal, "E63", blk)[:3], diff=(dm, dl, dh),
                      reverse=fm_ci(Cb, cal, "peerE63", blk)[:3], reverse_placebo=fm_ci(Cbp, cal, "psE63", blk)[:3])
        specs.append((h, Cr))
    # when does it persist or fail: the 63-session coefficient on subsets
    print("\nWhen does it hold? Coefficient of own E63 on peers' later 63-session energy (same controls), by condition:")
    cond = []
    gco = within_date_tercile(D, "coh", np.ones(len(D), bool), by_vol=False)
    gli = within_date_tercile(D, "p_amihud", np.ones(len(D), bool), by_vol=False)
    subsets = [("peer cohesion low", gco == 0), ("peer cohesion high", gco == 2),
               ("stock larger than its peers", (D["rel_size"] > 0).to_numpy()), ("stock smaller than its peers", (D["rel_size"] <= 0).to_numpy()),
               ("peers liquid (low price impact)", gli == 0), ("peers illiquid (high price impact)", gli == 2)]
    for reg in ("m_breadth", "m_corr", "m_vol"):
        for lv in ("low", "high"):
            subsets.append((f"market {reg[2:]} {lv}", (D[reg] == lv).to_numpy()))
    for p in SUBP_LABELS:
        subsets.append((f"sub-period {p}", (D["period"] == p).to_numpy()))
    for lab, msk in subsets:
        Cs = fm(D[np.asarray(msk, bool)], "peer_fwdE_63", ["E63", "peerE63", "peerE21", "E21", "size", "vol"], min_n=30)
        m_, lo, hi, s_ = fm_ci(Cs, cal, "E63", 3)
        cond.append(dict(condition=lab, coefficient=s_, _d=m_, _lo=lo, _hi=hi))
    Tc = pd.DataFrame(cond)
    print(Tc[["condition", "coefficient"]].to_string(index=False))
    chance(Tc["coefficient"].tolist())
    # joint development of strong stocks and their groups
    em = C["emerging"].astype(bool)
    rows = []
    for lab, own, grp in (("emerging stock, real peers", D["fwdE_63"], D["peer_fwdE_63"]),
                          ("emerging stock, placebo peers", D["fwdE_63"], D["ps_fwdE_63"])):
        o, p = own.to_numpy(float)[em], grp.to_numpy(float)[em]
        ok = np.isfinite(o) & np.isfinite(p)
        rows.append(dict(sample=lab, rows=int(ok.sum()), both_continue=np.mean((o[ok] > 0) & (p[ok] > 0)),
                         own_only=np.mean((o[ok] > 0) & (p[ok] <= 0)), group_only=np.mean((o[ok] <= 0) & (p[ok] > 0)),
                         neither=np.mean((o[ok] <= 0) & (p[ok] <= 0))))
    print("\nJoint development over the next 63 sessions (sign of the realised energy):")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print("Read: the relationship-specific part is real minus placebo. A positive real coefficient with an equal placebo "
          "coefficient is sector or style momentum, not transmission between related stocks. Lead-lag in residual returns is "
          "not causation: a common unobserved driver reaching the leader first gives the same pattern.")
    FIND["transmission"] = dict(main=out, conditions=Tc)
    return out


def coh_types(R):
    dt = within_date_tercile(R, "dcoh63", np.ones(len(R), bool), by_vol=False)
    lg, eu, pb = R["lead_gap"].to_numpy(float), R["EU63"].to_numpy(float), R["peer_breadth"].to_numpy(float)
    ty = np.full(len(R), None, object)
    ty[(dt == 0) & (lg > 0) & (eu > 0)] = "decoupling: independent leader"
    ty[(dt == 0) & (lg <= 0)] = "decoupling: behind its group"
    ty[(dt == 0) & pd.isna(ty)] = "decoupling: other"
    ty[dt == 1] = "stable cohesion"
    ty[(dt == 2) & (pb >= 0.5)] = "converging: strong group (broad participation or crowding)"
    ty[(dt == 2) & (pb < 0.5)] = "converging: weak group (common risk)"
    return ty


def d_cohesion(R, C, cal):
    banner("D5  CHANGING RELATIONSHIPS (hypothesis B): cohesion change types and later persistence, by market environment")
    ty = coh_types(R)
    em = C["emerging"].astype(bool)
    TYPES = ["decoupling: independent leader", "decoupling: behind its group", "decoupling: other", "stable cohesion",
             "converging: strong group (broad participation or crowding)", "converging: weak group (common risk)"]
    rows = []
    for t_ in TYPES:
        m = em & (ty == t_)
        if m.sum() < 30:
            continue
        rows.append(dict(type=t_, emerging_rows=int(m.sum()), P_trend189=np.nanmean(C["trend_189"][m]),
                         P_abs_trend189=np.nanmean(C["abs_trend_189"][m]), P_fail189=np.nanmean(C["fail_189"][m]),
                         P_severe252=np.nanmean(C["severe_252"][m]), own_fwdE63=np.nanmean(R["fwdE_63"].to_numpy(float)[m]),
                         peers_fwdE63=np.nanmean(R["peer_fwdE_63"].to_numpy(float)[m]), EU63=np.nanmean(R["EU63"].to_numpy(float)[m]),
                         peerE63=np.nanmean(R["peerE63"].to_numpy(float)[m]), coh=np.nanmean(R["coh"].to_numpy(float)[m])))
    print("Emerging stocks by cohesion-change type (dcoh63 terciles within date; EU63 idiosyncratic energy; peerE63 the group's):")
    print(pd.DataFrame(rows).set_index("type").T.to_string(float_format=lambda x: f"{x:+.3f}"))
    # difference against stable cohesion, by environment
    out = []
    envs = [("all", np.ones(len(R), bool))] + [(f"sub-period {p}", (R["period"] == p).to_numpy()) for p in SUBP_LABELS]
    for reg in ("m_corr", "m_breadth", "m_vol"):
        for lv in ("low", "mid", "high"):
            envs.append((f"{reg[2:]} {lv}", (R[reg] == lv).to_numpy()))
    for t_ in ("decoupling: independent leader", "converging: strong group (broad participation or crowding)",
               "converging: weak group (common risk)", "decoupling: behind its group"):
        gg = np.where(ty == t_, 1, np.where(ty == "stable cohesion", 0, -1))
        r = dict(type=t_)
        for lab, msk in envs:
            ok = em & msk & (gg >= 0)
            ug, m, n_, bm = boot_means(R["month"].to_numpy()[ok], gg[ok], C["trend_189"][ok], block=9)
            if 0 in ug and 1 in ug and n_.min() >= 20:
                d, lo, hi = diff_ci(ug, bm, m, 0, 1)
                r[lab] = fmt_ci(d, lo, hi, pct=True)
                r["_" + lab] = (d, lo, hi)
        out.append(r)
    T = pd.DataFrame(out).set_index("type")
    vis = [c for c in T.columns if not c.startswith("_")]
    print("\nP(9-month relative trend): type minus stable cohesion, percentage points, by environment (90% month-block interval):")
    print(T[vis].T.to_string())
    chance(list(T[vis].to_numpy().ravel()))
    # regime-level: market-wide cohesion and later persistence of emerging stocks
    G = pd.DataFrame(dict(t=R["t"], coh=R["coh"].astype(float), em=em, tr=C["trend_189"]))
    dd = G.groupby("t").agg(coh=("coh", "mean"))
    dd["p_tr"] = G[G["em"]].groupby("t")["tr"].mean()
    dd = dd.dropna()
    if len(dd) > 30:
        mo = cal[dd.index.to_numpy()].to_period("M").astype(str)
        rng = np.random.default_rng(SEED + 31)
        um = np.unique(mo)
        cors = []
        for b in range(BOOT):
            pick = set(um[(rng.integers(0, len(um), len(um) // 9 + 1)[:, None] + np.arange(9)[None, :]).ravel() % len(um)])
            s_ = dd[np.isin(mo, list(pick))]
            if len(s_) > 10:
                cors.append(np.corrcoef(s_["coh"], s_["p_tr"])[0, 1])
        c0 = np.corrcoef(dd["coh"], dd["p_tr"])[0, 1]
        print(f"\nAcross dates: correlation of the market-wide mean peer cohesion with the later 9-month trend rate of that date's "
              f"emerging stocks {c0:+.2f} (90% interval {np.nanquantile(cors, 0.05):+.2f} to {np.nanquantile(cors, 0.95):+.2f}; "
              f"{len(dd)} dates with overlapping outcomes, so few independent observations: descriptive)")
    print("Read: a type whose sign differs between environments is reported as environment-dependent, not as a rule. The types "
          "describe what changed (own idiosyncratic move, the group's move); why participants behaved that way is not observed.")
    FIND["cohesion"] = T
    return T


def d_composition(R, C, cal):
    banner("D6  COMPOSITION OF THE RECENT GAIN (hypothesis C): earnings windows, 4-sigma jumps, overnight and intraday "
           "relative returns (corrected attribution), and what followed")
    cov = R["earn_status"].to_numpy(float) > 0
    tot = np.nansum(R[["c_jump", "c_on", "c_id", "c_miss"]].to_numpy(float), axis=1) + np.nan_to_num(R["c_earn"].to_numpy(float))
    err = np.abs(tot - R["c_total"].to_numpy(float))[cov]
    print(f"Exactness: max |sum of the five buckets - total 63-session relative return| over covered rows = "
          f"{np.nanmax(err) if len(err) else float('nan'):.2e} (sigma sqrt 63 units). Rows with earnings coverage: {cov.mean():.3f}.")
    em = C["emerging"].astype(bool) & cov
    D = R[em].copy()
    Ce = {k: v[em] for k, v in C.items()}
    D.loc[~D["complete_189"].to_numpy(bool), ["rel_189", "raw_189"]] = np.nan     # stopped or cut off: no 189-session outcome
    print(f"Emerging rows with earnings coverage: {len(D):,}. Mean composition of their 63-session relative gain (sigma sqrt 63): " +
          ", ".join(f"{c} {D[c].astype(float).mean():+.3f}" for c in ("c_earn", "c_jump", "c_on", "c_id", "c_miss", "c_total")))
    tt = D["c_total"].astype(float).where(D["c_total"] > 0)
    for c in ("c_earn", "c_jump", "c_on", "c_id"):
        D["sh_" + c[2:]] = D[c].astype(float) / tt
    rows = []
    for c in ("sh_earn", "sh_jump", "sh_on", "sh_id"):
        g = within_date_tercile(D, c, np.ones(len(D), bool))
        r = dict(share=c[3:])
        for key, yv, blk, pct in (("trend189", Ce["trend_189"], 9, True), ("abs_trend189", Ce["abs_trend_189"], 9, True),
                                  ("fail189", Ce["fail_189"], 9, True), ("severe252", Ce["severe_252"], 12, True),
                                  ("fwdE189", D["fwdE_189"].to_numpy(float), 9, False)):
            ug, m, n_, bm = boot_means(D["month"].to_numpy(), g, np.asarray(yv, float), block=blk)
            if 0 in ug and 2 in ug:
                r[f"H-L {key}"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=pct)
        rows.append(r)
    print("\nEmerging stocks by the share of their gain from each source (terciles within date and volatility tercile), H minus L:")
    print(pd.DataFrame(rows).set_index("share").to_string())
    out = {}
    for y, lab, blk in (("fwdE_189", "realised own energy over the next 189 sessions", 9),
                        ("rel_189", "realised relative log return over 189 sessions", 9)):
        Cf = fm(D, y, ["c_earn", "c_jump", "c_on", "c_id", "c_miss", "vol", "size"])
        print(f"\nPersistence per 1 SD of each component (Fama-MacBeth, emerging covered rows; y = {lab}):")
        for x in ("c_earn", "c_jump", "c_on", "c_id", "c_miss"):
            m_, lo, hi, s_ = fm_ci(Cf, cal, x, blk)
            print(f"   {x:8s} {s_}")
            out[(y, x)] = (m_, lo, hi)
    D["raw_sc_189"] = D["raw_189"].astype(float) / (D["vol63_raw"].astype(float) * np.sqrt(189 / 252))
    Cf = fm(D, "raw_sc_189", ["c_earn", "c_jump", "c_on", "c_id", "c_miss", "vol", "size"])
    print("\nSame, absolute outcome (raw 189-session return in units of total volatility):")
    for x in ("c_earn", "c_jump", "c_on", "c_id", "c_miss"):
        m_, lo, hi, s_ = fm_ci(Cf, cal, x, 9)
        print(f"   {x:8s} {s_}")
        out[("abs", x)] = (m_, lo, hi)
    by = []
    for p in SUBP_LABELS:
        Dp = D[(D["period"] == p).to_numpy()]
        Cf = fm(Dp, "fwdE_189", ["c_earn", "c_jump", "c_on", "c_id", "c_miss", "vol", "size"], min_n=30)
        by.append(dict(period=p, **{x: fm_ci(Cf, cal, x, 9)[3].split(" (")[0] for x in ("c_earn", "c_jump", "c_on", "c_id")}))
    print("\nBy sub-period (y = own energy over the next 189 sessions):")
    print(pd.DataFrame(by).to_string(index=False))
    print("MEASURED: the bucket amounts (daily bars; overnight = previous close to open, intraday = open to close, each net of "
          "the market and sector with the same loadings). INFERRED, not measured: earnings windows as information events, "
          "overnight moves as news repriced before the open, intraday moves as trading-hours price discovery, jumps as discrete "
          "shocks. No intraday or order data are used, so none of these is attributed to a type of participant.")
    FIND["composition"] = out
    return out


LL_PAIRS = [("abvol", "E21"), ("amihud", "E21"), ("press", "E21"), ("updvol_63", "E21"), ("coh", "E21"), ("peerE21", "E21")]


def d_leadlag(R, C, cal):
    banner("D7  LIQUIDITY, PARTICIPATION AND PEERS: what moves first (hypothesis D). Panel lead-lag over 5 weekly dates "
           "(about 25 sessions, non-overlapping windows), Fama-MacBeth, sector means removed")
    vars_ = sorted({a for a, b in LL_PAIRS} | {b for a, b in LL_PAIRS})
    # 5 weekly dates (about 25 sessions): the 21-session windows at w and w + 5 share no session, so the date-t value
    # cannot sit inside the later change (a 4-date step shares the date's last session and builds in a mechanical link)
    past = lagjoin(R, vars_, -5)
    fut = lagjoin(R, vars_, 5)
    rows = []
    em = C["emerging"].astype(bool)
    samples = [("all", np.ones(len(R), bool)), ("emerging", em)] + [(p, (R["period"] == p).to_numpy()) for p in SUBP_LABELS]
    for x, y in LL_PAIRS:
        D = R[["t", "sector", "size", "vol"]].copy()
        D["X"], D["Y"] = R[x].astype(float), R[y].astype(float)
        D["dX_p"], D["dY_p"] = D["X"] - past[x], D["Y"] - past[y]
        D["dX_f"], D["dY_f"] = fut[x] - D["X"], fut[y] - D["Y"]
        for lab, msk in samples:
            Dm = D[msk]
            Cf = fm(Dm, "dY_f", ["dX_p", "dY_p", "X", "Y", "size", "vol"])
            Cb = fm(Dm, "dX_f", ["dY_p", "dX_p", "X", "Y", "size", "vol"])
            cc = Dm.groupby("t").apply(lambda g: g[["dX_p", "dY_p"]].corr().iloc[0, 1] if len(g.dropna()) > 30 else np.nan)
            f_ = fm_ci(Cf, cal, "dX_p", 1)
            b_ = fm_ci(Cb, cal, "dY_p", 1)
            rows.append(dict(pair=f"{x} / {y}", sample=lab, x_leads_y=f_[3].split(" (")[0], y_leads_x=b_[3].split(" (")[0],
                             same_window_corr=float(np.nanmean(cc)), _f=f_[:3], _b=b_[:3]))
    T = pd.DataFrame(rows)
    print(T[["pair", "sample", "x_leads_y", "y_leads_x", "same_window_corr"]].to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
    chance(T["x_leads_y"].tolist() + T["y_leads_x"].tolist())
    print("x_leads_y: change in y over the next 5 weekly dates per 1 SD of x's change over the last 5, holding y's own past change "
          "and both levels; y_leads_x the reverse. Precedes = x_leads_y excludes 0 and y_leads_x does not; follows = the "
          "reverse; coincides = only the same-window correlation. Liquidity variables are proxies, never observed buying.")
    FIND["leadlag"] = T
    return T


def findings_frame(period):
    banner(f"D8  FINDINGS FRAME for {period}: the seven questions, numbers only (interpretation in the written findings)")
    F = FIND
    lines = []
    tr = F.get("transmission", {}).get("main", {})
    for h in (63, 189):
        if h in tr:
            r, p_, d_, rv, rvp = (tr[h][k] for k in ("real", "placebo", "diff", "reverse", "reverse_placebo"))
            lines.append(("A transmission", f"{h}s: own E63 -> peers {fmt_ci(*r)}; placebo {fmt_ci(*p_)}; real - placebo {fmt_ci(*d_)}; "
                                            f"peers -> stock {fmt_ci(*rv)} (placebo {fmt_ci(*rvp)})"))
    Tc = F.get("transmission", {}).get("conditions")
    if Tc is not None and len(Tc):
        sig = Tc[(Tc["_lo"] > 0) | (Tc["_hi"] < 0)]
        lines.append(("A conditions", "intervals excluding 0: " + ("; ".join(f"{a} {b:+.3f}" for a, b in zip(sig["condition"], sig["_d"])) or "none")))
    T = F.get("cohesion")
    if T is not None and len(T):
        for t_ in T.index:
            cells = {c[1:]: T.at[t_, c] for c in T.columns if c.startswith("_") and isinstance(T.at[t_, c], tuple)}
            pos = [k for k, (d, lo, hi) in cells.items() if lo > 0]
            neg = [k for k, (d, lo, hi) in cells.items() if hi < 0]
            lines.append(("B " + t_[:40], f"P(trend189) vs stable: higher in {pos or 'none'}; lower in {neg or 'none'}" +
                          ("  -> REVERSES between environments" if pos and neg else "")))
    comp = F.get("composition", {})
    for x in ("c_earn", "c_jump", "c_on", "c_id"):
        if ("fwdE_189", x) in comp:
            lines.append(("C " + x, f"later own energy per SD {fmt_ci(*comp[('fwdE_189', x)])}; absolute {fmt_ci(*comp[('abs', x)])}"))
    LL = F.get("leadlag")
    if LL is not None and len(LL):
        for _, r in LL[LL["sample"] == "all"].iterrows():
            fsig = r["_f"][1] > 0 or r["_f"][2] < 0
            bsig = r["_b"][1] > 0 or r["_b"][2] < 0
            verdict = "precedes" if fsig and not bsig else "follows" if bsig and not fsig else "both directions" if fsig and bsig else "coincides or none"
            lines.append(("D " + r["pair"], f"{r['pair'].split(' / ')[0]} {verdict} {r['pair'].split(' / ')[1]} (x leads {r['x_leads_y']}; y leads {r['y_leads_x']})"))
    on = F.get("onsets", {}).get("act_189")
    if on:
        early = [v for v, d in on.items() if d["first_sep"] is not None and d["first_sep"] <= 0]
        lines.append(("visible before", "variables separating 9-month continuation from failure at or before the actionable onset: " +
                      (", ".join(f"{v} ({on[v]['first_sep']:+d}w)" for v in early) or "none")))
    for a, b in lines:
        print(f"   {a:46s} {b}")
    FIND["frame_lines"] = lines
    return lines


# %% [13] CORRECTION REPORTS, COMPARISON WITH v1.0, MAIN
def t_coverage(R, C, EWcov, DL, U):
    banner("T1  COVERAGE: populations, observation rows, outcomes, stopped trading, earnings coverage (v1.1 population)")
    em = C["emerging"].astype(bool)
    D = R.assign(emerging=em, trend189=C["trend_189"], fail189=C["fail_189"], year=R["date"].dt.year)
    g = D.groupby("year")
    T = pd.DataFrame({"weekly_dates": g["t"].nunique(), "rows": g.size(), "names": g["col"].nunique(),
                      "in_U_rel": g["in_rel"].mean(), "in_CYP_U_trade": g["in_trade"].mean(),
                      "emerging_rows": g["emerging"].sum(), "P_trend189_emerging": g.apply(lambda x: np.nanmean(x["trend189"][x["emerging"]])),
                      "P_fail189_emerging": g.apply(lambda x: np.nanmean(x["fail189"][x["emerging"]])),
                      "complete_252": g["complete_252"].mean(), "stopped_252": g["stopped_252"].mean(),
                      "stop_with_QC_event_252": g["stop_event_252"].mean(),
                      "earn_no_coverage": g["earn_status"].apply(lambda x: float((x == 0).mean())),
                      "earn_covered_no_report": g["earn_status"].apply(lambda x: float((x == 1).mean())),
                      "earn_report_in_63": g["earn_status"].apply(lambda x: float((x == 2).mean()))})
    print(T.to_string(float_format=lambda x: f"{x:.3f}"))
    print(f"Earnings data: {EWcov}. QC delisting events for {len(DL)} securities. Intraday data are not used in M-001.")
    MEAS["coverage"] = dict(rows=len(R), names=int(R["col"].nunique()), emerging=int(em.sum()), earnings=EWcov)


def k_reports(Rall, cal):
    """K2 to K4: what each correction changed, with the v1.0 measurement next to the v1.1 one"""
    R11 = Rall[Rall["in_v11"].to_numpy(bool)]
    banner("K2  OVERNIGHT AND INTRADAY ATTRIBUTION (v1.0: overnight net of the market only, intraday = everything else)")
    a = MEAS.get("attribution", {})
    print(f"v1.1 split: overnight and intraday both net of market AND sector, same loadings as the total; overnight factors from "
          f"the same U_broad stocks that have an opening price that day. Daily rows with a split {a.get('rows_split', 0):,} of {a.get('rows_total', 0):,} relative returns "
          f"(the rest have no opening price: split unknown, kept out of both parts and reported as c_miss; on_63 and id_63 are "
          f"missing when fewer than 80% of a window's days have a split); largest |total - (overnight + intraday)| "
          f"{a.get('max_sum_error', float('nan')):.1e}. Mean |market factor over all stocks - over stocks with an open| "
          f"{a.get('set_gap', float('nan')):.2e} (daily sd of the factor {a.get('fM_sd', float('nan')):.4f}).")
    rows = []
    for v in ("on_63", "id_63"):
        x10, x11 = R11[v + "_v10"].astype(float), R11[v].astype(float)
        ok = x10.notna() & x11.notna()
        if ok.sum() > 100:
            rows.append(dict(variable=v, rows=int(ok.sum()), corr_v10_v11=np.corrcoef(x10[ok], x11[ok])[0, 1],
                             mean_v10=x10[ok].mean(), mean_v11=x11[ok].mean(), mean_abs_diff_in_sd=(x10[ok] - x11[ok]).abs().mean() / x11[ok].std(),
                             v11_missing_share=float(x11.isna().mean())))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:+.3f}"))
    print("v1.0's on_63 + id_63 always equalled the total by construction, but its overnight part kept the sector's overnight move "
          "and its intraday part absorbed the sector's whole move and every multi-session gap; v1.1 assigns both consistently.")
    banner("K3  EARNINGS: missing coverage against no report")
    st = R11["earn_status"].to_numpy(float)
    e10 = R11["earn_63_v10"].to_numpy(float)
    print(f"v1.1 rows: no vendor coverage {np.mean(st == 0):.3f}, covered with no report in 63 sessions {np.mean(st == 1):.3f}, "
          f"a report window inside the 63 sessions {np.mean(st == 2):.3f}. v1.0 recorded earn_63 = 0 for "
          f"{np.mean((e10 == 0)):.3f} of rows; of those, {np.mean(st[e10 == 0] == 0) if (e10 == 0).any() else float('nan'):.3f} had no coverage "
          "at all (v1.1: missing, excluded from every earnings comparison).")
    banner("K4  STOPPED TRADING AND DOLLAR VOLUME")
    dv = MEAS.get("dollar_volume", {})
    print(f"Adjusted close x adjusted volume against raw close x raw volume (all name-days with both): median ratio "
          f"{dv.get('median_adj_over_raw', float('nan')):.3f}, 10th to 90th percentile {dv.get('q10', float('nan')):.3f} to "
          f"{dv.get('q90', float('nan')):.3f}; off by more than 5% on {dv.get('share_off_5pct', float('nan')):.3f} of name-days. "
          "v1.1 uses raw dollar volume for the population filter, size, abnormal activity, price impact, pressure weights and "
          "up/down volume.")
    o10, o11 = Rall["in_v10"].to_numpy(bool), Rall["in_v11"].to_numpy(bool)
    print(f"Study population: v1.0 {o10.sum():,} rows, v1.1 {o11.sum():,}; in v1.0 only {int((o10 & ~o11).sum()):,}, in v1.1 only "
          f"{int((o11 & ~o10).sum()):,}.")
    rows = []
    for h in (63, 189, 252):
        st_ = R11[f"stopped_{h}"].to_numpy(bool)
        ev_ = R11[f"stop_event_{h}"].to_numpy(bool)
        raw_ = R11[f"raw_{h}"].to_numpy(float)
        d10 = Rall.loc[o11, f"delisted_v10_{h}"].to_numpy(bool)
        c10 = Rall.loc[o11, f"complete_v10_{h}"].to_numpy(bool)
        art = st_ & ~d10 & c10                               # v1.0 called these complete paths (a fill-forward flat price)
        rows.append(dict(horizon=h, stopped=st_.mean(), with_QC_delisting_event=ev_.mean(), bars_just_end=(st_ & ~ev_).mean(),
                         v10_complete_but_stopped=art.mean(),
                         raw_to_last_trade_median=np.nanmedian(raw_[st_]) if st_.any() else np.nan,
                         share_last_trade_below_minus50pct=np.mean(raw_[st_] < np.log(0.5)) if st_.any() else np.nan,
                         share_last_trade_up=np.mean(raw_[st_] > 0) if st_.any() else np.nan,
                         mean_abs_rel_change=np.nanmean(np.abs(Rall.loc[o11, f"rel_v10_{h}"].to_numpy(float)[art] - R11[f"rel_{h}"].to_numpy(float)[art])) if art.any() else np.nan))
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print("v10_complete_but_stopped: rows v1.0 treated as complete although the stock had stopped trading (its fill-forward "
          "price stayed flat while the market and sector factors moved on, which created a relative return that never "
          "happened). v1.1 never assumes a price after the last real trade.")


def bounds_table(R, C):
    """complete-case results with bounds for stopped names, and the last-trade variant"""
    em = C["emerging"].astype(bool)
    rows = []
    for h in (189, 252):
        st = R[f"stopped_{h}"].to_numpy(bool) & em
        # last-trade variant: classify the stopped rows on their values to the last trade
        keep = R[f"complete_{h}"].copy()
        R[f"complete_{h}"] = R[f"complete_{h}"].to_numpy(bool) | R[f"stopped_{h}"].to_numpy(bool)
        try:
            Cl = classify(R)
        finally:
            R[f"complete_{h}"] = keep
        for key in ("trend", "fail", "severe", "abs_trend"):
            y = C[f"{key}_{h}"]
            okc = em & np.isfinite(y)
            n_c, e_c, n_s = okc.sum(), np.nansum(y[okc]), st.sum()
            yl = Cl[f"{key}_{h}"]
            rows.append(dict(outcome=f"{key}_{h}", complete_rows=int(n_c), stopped_rows=int(n_s),
                             complete_case=e_c / max(n_c, 1), lower_bound=e_c / max(n_c + n_s, 1),
                             upper_bound=(e_c + n_s) / max(n_c + n_s, 1), last_trade_variant=np.nanmean(yl[em])))
    print("\nEmerging stocks: outcome rates without assuming any price after a stock stopped trading. lower/upper bound: every "
          "stopped stock counted as not / as having the outcome; last-trade variant: classified on its path to the last trade.")
    print(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.3f}"))


def compare_v10(Rall):
    banner("V  ORIGINAL v1.0 MEASUREMENTS AGAINST CORRECTED v1.1 (the same T4 comparison, each on its own population, "
           "features and outcomes; the v1.0 column reproduces v1.0's T4 for these variables, peers excepted if any id was doubtful)")
    R10, R11 = view(Rall, "v10"), view(Rall, "v11")
    C10, C11 = classify(R10), classify(R11)
    rows = []
    for v in list(V10_VARS) + ["peer_breadth", "coh", "dcoh63", "EP63", "lead_gap", "E126"]:
        r = dict(variable=v)
        for lab, R_, C_ in (("v1.0", R10, C10), ("v1.1", R11, C11)):
            em = C_["emerging"].astype(bool)
            g = within_date_tercile(R_, v, em)
            if np.isfinite(g).sum() < 300:
                continue
            r[f"{lab} n"] = int(np.isfinite(g).sum())
            for h in (189, 252):
                ug, m, n_, bm = boot_means(R_["month"], g, C_[f"trend_{h}"], block=h // 21)
                if 0 in ug and 2 in ug:
                    r[f"{lab} H-L trend{h}"] = fmt_ci(*diff_ci(ug, bm, m, 0, 2), pct=True)
        rows.append(r)
    print(pd.DataFrame(rows).set_index("variable").to_string())
    nd = MEAS.get("identity", {}).get("doubtful", 0)
    if nd:
        print(f"NOTE: {nd} doubtful id(s) were removed from the peer pools, so the v1.0 column's peer variables (EP63, EU63, coh, "
              "dcoh63, peer_breadth, lead_gap, peers_prior) are computed with v1.1's peers and do not exactly reproduce v1.0.")
    print("Peer variables change only through the population (and, if any id was doubtful, through peer pools); "
          "on_63 / id_63 through the attribution; earn_63 through coverage; size, abvol, amihud, press, updvol through raw "
          "dollar volume; every row through the outcome correction for stopped stocks.")
    return C11


def measurements(t_total):
    banner("MEASUREMENTS")
    for lab, s, m in MEAS.get("stages", []):
        print(f"   {lab:40s} {s:9,.1f} s   {m:8,.0f} MB")
    print(f"   total {t_total:,.0f} s; peak memory {rss_mb():,.0f} MB")
    for k in ("names", "data_gaps", "coverage", "identity", "attribution", "dollar_volume"):
        if k in MEAS:
            print(f"{k}: {MEAS[k]}")


def _safe(label, fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception:
        print(f"{label} FAILED (reported; the other tables continue):\n" + traceback.format_exc())
        return None



def null_bars(A, S, cal, seed=SEED + 77):
    """NULL MARKET: the same stocks, sessions, trading days, stops, populations, sectors and the real market and sector
    factors, each stock with its own typical loadings and residual volatility, but the stock-specific part of every
    return replaced by independent noise (no momentum, no peer relationships, no composition or liquidity effect), and
    each stock's real volumes shuffled across its own trading days. Whatever the tests find here is what the method finds
    in a market where none of the hypothesised relationships exists."""
    rng = np.random.default_rng(seed)
    T, N = A["C"].shape
    REAL = A["REAL"]
    relc, rp = S["relc"], S["relpos"]
    sig = np.full(N, 0.02, np.float32)
    bb = np.ones(N, np.float32)
    cc = np.zeros(N, np.float32)
    with np.errstate(all="ignore"):
        sg = np.nanmedian(np.asarray(S["sig"], float) / np.sqrt(np.maximum(np.asarray(S["gap"], float), 1)), axis=0)
        sig[relc] = np.where(np.isfinite(sg) & (sg > 0), sg, 0.02)
        bm = np.nanmedian(np.asarray(S["beta"], float), axis=0)
        bb[relc] = np.where(np.isfinite(bm), bm, 1.0)
        cm = np.nanmedian(np.asarray(S["cload"], float), axis=0)
        cc[relc] = np.where(np.isfinite(cm), cm, 0.0)
    fM = np.nan_to_num(S["fM"]).astype(np.float32)
    fMo = np.nan_to_num(S["fM_on"]).astype(np.float32)
    secf = S["FSEC"][np.arange(T)[:, None], S["SEC"].astype(int)].astype(np.float32)
    eps = (rng.standard_normal((T, N)).astype(np.float32) * sig)
    r = bb * fM[:, None] + cc * secf + eps
    eta = rng.standard_normal((T, N)).astype(np.float32) * (0.3 * sig)
    on = bb * fMo[:, None] + 0.5 * cc * secf + 0.35 * eps + eta
    del eta, secf
    first = np.argmax(REAL, axis=0)
    c0 = A["C"][first, np.arange(N)].astype(np.float32)
    c0 = np.where(np.isfinite(c0) & (c0 > 0), c0, 20.0)
    lp = np.cumsum(r, axis=0)
    lp -= lp[first, np.arange(N)][None, :]
    C = (c0[None, :] * np.exp(lp)).astype(np.float32)
    del lp
    O = (C * np.exp(-(r - on))).astype(np.float32)
    del r, on
    w = np.abs(rng.standard_normal((T, N)).astype(np.float32)) * (0.3 * sig)
    H = (np.maximum(O, C) * np.exp(w)).astype(np.float32)
    L = (np.minimum(O, C) * np.exp(-w)).astype(np.float32)
    del w, eps
    V = np.full((T, N), np.nan, np.float32)
    VR = A["VR"] if "VR" in A else A["V"]
    for j in range(N):
        ix = np.nonzero(REAL[:, j])[0]
        if len(ix):
            V[ix, j] = VR[rng.permutation(ix), j]
    for X in (C, O, H, L):                        # fill-forward copies on the days the real stock did not trade
        X[~REAL] = np.nan
        X[:] = pd.DataFrame(X).ffill().to_numpy()
        X[np.cumsum(REAL, axis=0) == 0] = np.nan
    V[~REAL & np.isfinite(C)] = 0.0
    return dict(C=C, O=O, H=H, L=L, V=V, CR=C, VR=V, REAL=REAL.copy())


def run_null(name, U, A, hold, cal, EW, EL, DL, doubt):
    """the same records and tests on the null market, silently; returns its FIND. `hold` carries the real states, which
    are released as soon as the null bars are built (so real and null states never sit in memory together)."""
    print(f"\nNULL MARKET {name}: building (same stocks, dates, populations and factors; stock-specific returns are noise; "
          "volumes shuffled within each stock). The tests below run silently; their results are printed beside the real ones.")
    t0 = _time.time()
    S = hold.pop("S")
    A0 = null_bars(A, S, cal)
    keep = dict(DLROW=S["DLROW"], DLMAT=S["DLMAT"])
    del S
    B_CUR.pop("S", None)
    B_CUR.pop("A", None)
    try:
        _gc.collect()
    except Exception:
        pass
    FIND.clear()
    QUIET[0] = True
    tag = _BAN[0]
    _BAN[0] = tag + " NULL"
    try:
        S0 = states(U, A0, cal, doubt=doubt)
        S0["EW_ok"], S0["EL"] = bool((EW >= 0).any()), EL
        S0.update(keep)
        for k_, s_ in (("sig_ff", "sig"), ("beta_ff", "beta"), ("cload_ff", "cload")):
            S0[k_] = pd.DataFrame(S0[s_]).ffill().to_numpy().astype(np.float32)
        R0all = observation_record(S0, A0, U, cal, EW, doubt=doubt)
        R0 = view(R0all, "v11")
        del R0all
        C0 = classify(R0)
        E0 = {3.0: episodes(S0, A0, cal, 3.0)}
        _safe("T4 null", t_conditional, R0, C0)
        r2 = _safe("D2 null", d_onsets, R0, C0, E0, cal)
        on0 = r2[1] if r2 else onset_table(R0, C0)
        _safe("D3 null", d_leaders, R0, C0, on0, cal)
        _safe("D4 null", d_transmission, R0, C0, S0, cal)
        _safe("D5 null", d_cohesion, R0, C0, cal)
        _safe("D6 null", d_composition, R0, C0, cal)
        _safe("D7 null", d_leadlag, R0, C0, cal)
        _safe("D8 null", findings_frame, name + " NULL")
    finally:
        QUIET[0] = False
        _BAN[0] = tag
    F0 = dict(FIND)
    print(f"NULL MARKET {name}: done in {_time.time() - t0:.0f}s (peak memory {rss_mb():,.0f} MB)")
    return F0


def real_vs_null(name, F, F0):
    banner(f"REAL AGAINST NULL MARKET {name}: the same tests on a market built with no stock-specific relationships")
    rows = []
    for tab in sorted({c[1] for c in CHANCE if c[0] == name}):
        r_ = [c for c in CHANCE if c[0] == name and c[1] == tab]
        n_ = [c for c in CHANCE if c[0] == name + " NULL" and c[1] == tab]
        if r_:
            rows.append(dict(table=tab, real=f"{sum(c[2] for c in r_)} of {sum(c[3] for c in r_)}",
                             null=(f"{sum(c[2] for c in n_)} of {sum(c[3] for c in n_)}" if n_ else "not run")))
    print("Intervals excluding 0, per table (a table whose real count is not clearly above its null count carries no evidence "
          "as a whole; single cells can still be chance in either):")
    print(pd.DataFrame(rows).to_string(index=False))
    L1, L0 = dict((a, b) for a, b in F.get("frame_lines", [])), dict((a, b) for a, b in F0.get("frame_lines", []))
    multi = defaultdict(list)
    for a, b in F.get("frame_lines", []):
        multi[a].append(b)
    multi0 = defaultdict(list)
    for a, b in F0.get("frame_lines", []):
        multi0[a].append(b)
    print("\nFindings frame, real then null:")
    for a in multi:
        for i, b in enumerate(multi[a]):
            print(f"   {a:46s} REAL  {b}")
            b0 = multi0.get(a, [])
            print(f"   {'':46s} NULL  {b0[i] if i < len(b0) else '(not produced)'}")


B_CUR = {}
M1D11 = globals().get("M1D11") or {}          # bars, delisting events and earnings per period, reused in this notebook


def run_period(name, cal_f, k_off):
    global DATA_START, DATA_END, OBS_FROM, OBS_TO, SUBP, SUBP_LABELS, OBS_KEEP, B_CUR
    cfg = PERIODS[name]
    DATA_START, DATA_END = datetime.fromisoformat(cfg["data"][0]), datetime.fromisoformat(cfg["data"][1])
    OBS_FROM, OBS_TO = cfg["obs"]
    SUBP = cfg["sub"]
    SUBP_LABELS = [s[0] for s in SUBP]
    OBS_KEEP = (pd.Timestamp(DATA_START) - pd.Timedelta(days=21), pd.Timestamp(DATA_END))
    FIND.clear()
    MEAS.clear()
    banner(f"PERIOD {name}: data {cfg['data'][0]} to {cfg['data'][1]}, weekly observation dates {OBS_FROM} to {OBS_TO}")
    t_p = _time.time()
    with stage(f"CALENDAR AND POPULATIONS {name}  snapshots, U_broad, U_rel, CYP U_trade"):
        cal = cal_f[(cal_f >= pd.Timestamp(DATA_START)) & (cal_f <= pd.Timestamp(DATA_END))]
        U = universes(cal_f, cal, k_off)
    with stage(f"BARS {name}  adjusted and raw daily bars, delisting events, earnings dates"):
        D0 = M1D11.get(name) or {}
        dkey = (str(DATA_START), str(DATA_END), tuple(U["sids"]))
        if D0.get("key") == dkey:
            A, DL, EW, EL, EWcov = D0["A"], D0["DL"], D0["EW"], D0["EL"], D0["EWcov"]
            MEAS["data_gaps"] = D0["gaps"]
            print("   bars, delisting events and earnings dates reused from this notebook session")
        else:
            A = all_bars(U, cal)
            DL, note = load_delistings(U["syms"], U["sids"], DATA_START, DATA_END)
            MEAS["data_gaps"]["delisting_events"] = f"{len(DL)} securities ({note})"
            EW, EL, EWcov = load_earnings(U, cal)
            M1D11[name] = dict(key=dkey, A=A, DL=DL, EW=EW, EL=EL, EWcov=EWcov, gaps=MEAS["data_gaps"])
            globals()["M1D11"] = M1D11
    with stage(f"K1 IDENTITY {name}"):
        doubt = id_audit(U, A, cal)
    with stage(f"STATES {name}  factors, loadings, energy layers, peers and cohesion, market state, liquidity, phases"):
        S = states(U, A, cal, doubt=doubt)
        S["EW_ok"] = bool((EW >= 0).any())
        S["EL"] = EL
        dlrow = np.full(len(U["sids"]), 10 ** 6)
        dlmat = np.full((len(U["sids"]), 4), 10 ** 6)           # up to four delisting events per id (an id can be reused)
        for sid, ds in DL.items():
            j = U["col"].get(sid)
            if j is not None and len(ds):
                rows_ = [int(np.searchsorted(cal.values, np.datetime64(d_), side="right")) - 1 for d_ in ds[:4]]
                dlrow[j] = rows_[0]
                dlmat[j, :len(rows_)] = rows_
        S["DLROW"], S["DLMAT"] = dlrow, dlmat
        S["sig_ff"] = pd.DataFrame(S["sig"]).ffill().to_numpy().astype(np.float32)
        S["beta_ff"] = pd.DataFrame(S["beta"]).ffill().to_numpy().astype(np.float32)
        S["cload_ff"] = pd.DataFrame(S["cload"]).ffill().to_numpy().astype(np.float32)
    with stage(f"RECORDS {name}  weekly observation record (both populations) and the retrospective episode record"):
        Rall = observation_record(S, A, U, cal, EW, doubt=doubt)
        EPS = {}
        for th in EP_THETA:
            t0 = _time.time()
            EPS[th] = episodes(S, A, cal, th)
            print(f"   episodes theta {th}: {len(EPS[th]):,} upswings, {int(EPS[th]['trend'].sum()) if len(EPS[th]) else 0:,} trend "
                  f"episodes ({_time.time() - t0:.0f}s)")
    B_CUR = dict(cal=cal, U=U, A=A, S=S, EW=EW, R=None, EPS=EPS, DL=DL)
    globals()["B_CUR"] = B_CUR
    out = dict(period=name, cal=cal, EPS=EPS)
    with stage(f"CORRECTIONS {name}  K2 to K4 and the v1.0 comparison"):
        _safe("K2-K4", k_reports, Rall, cal)
        C11 = _safe("V", compare_v10, Rall)
    R = view(Rall, "v11")
    C = classify(R)
    B_CUR["R"], B_CUR["C"] = R, C
    _BAN[0] = name
    with stage(f"FINDINGS {name}  T1 to T11 on the corrected measurements"):
        _safe("T1", t_coverage, R, C, EWcov, DL, U)
        _safe("bounds", bounds_table, R, C)
        _safe("T2", t_episodes, EPS, cal)
        out["T3"] = _safe("T3", t_event_time, EPS, S, A, EW, cal)
        res4 = _safe("T4", t_conditional, R, C)
        out["T5"] = _safe("T5", t_matched, R, C) or {}
        out["T6"] = _safe("T6", t_interactions, R, C)
        out["T7"] = _safe("T7", t_propagation, R, S, cal)
        _safe("T8", t_decoupling, R, C)
        _safe("T9", t_sensitivity, R)
        _safe("T10", t_representative, R, C)
        if res4 is not None:
            out["T4"], out["T4s"] = res4
            _safe("T11", t_findings, res4[1], out["T5"])
    _BAN[0] = name
    with stage(f"DYNAMICS {name}  D1 to D8"):
        _safe("D1", d_absrel, R, C, cal)
        r2 = _safe("D2", d_onsets, R, C, EPS, cal)
        on = r2[1] if r2 else onset_table(R, C)
        _safe("D3", d_leaders, R, C, on, cal)
        _safe("D4", d_transmission, R, C, S, cal)
        _safe("D5", d_cohesion, R, C, cal)
        _safe("D6", d_composition, R, C, cal)
        _safe("D7", d_leadlag, R, C, cal)
        _safe("D8", findings_frame, name)
    F_real = dict(FIND)
    out["FIND0"] = {}
    if NULL_RUN:
        with stage(f"NULL MARKET {name}"):
            hold = dict(S=S)
            del S
            out["FIND0"] = _safe("NULL", run_null, name, U, A, hold, cal, EW, EL, DL, doubt) or {}
            _safe("REAL vs NULL", real_vs_null, name, F_real, out["FIND0"])
            print("(the null pass released this period's states: show_stock needs NULL_RUN = False)")
    FIND.clear()
    FIND.update(F_real)
    measurements(_time.time() - t_p)
    out.update(R=R, C=C, FIND=dict(FIND), MEAS=dict(MEAS), U=U, Rall_v10_cols=[c for c in Rall.columns if c.endswith("_v10") or "_v10_" in c])
    out["R10"] = view(Rall, "v10") if name == "1999-2003" else None
    del Rall
    return out


def _cell(x):
    if isinstance(x, tuple) and len(x) == 3:
        return fmt_ci(*x)
    return "" if x is None else str(x)


def cross_period(M):
    banner("STABILITY ACROSS ENVIRONMENTS: the same measurements in each period, real market and NULL market (a relationship "
           "counts as stable only if it has the same sign and an interval excluding 0 in both real periods, and the null "
           "market does not show the same)")
    ps = [p for p in RUN_PERIODS if p in M and M[p]]
    if not ps:
        return

    def verdict(cells):
        fin = [c for c in cells if np.isfinite(c[0])]
        sig = [(d > 0) if (lo > 0 or hi < 0) else None for d, lo, hi in fin]
        s_ = [x for x in sig if x is not None]
        if not fin:
            return "not measured"
        if len(fin) < len(cells):
            return "measured in one period only" + (" (interval excludes 0 there)" if s_ else "")
        if len(s_) == len(cells) and len(set(s_)) == 1:
            return "stable"
        if len(set(s_)) > 1:
            return "REVERSES"
        if s_:
            return "one environment only"
        return "not found"

    nan3 = (np.nan,) * 3

    def measures(F):
        out = []
        for h in (63, 189):
            for k, lab in (("real", "A own E63 -> peers' later energy"), ("diff", "A real minus placebo peers"),
                           ("reverse", "A peers' past E63 -> stock's later energy")):
                out.append((f"{lab} ({h}s)", F.get("transmission", {}).get("main", {}).get(h, {}).get(k, nan3), False))
        for t_ in ("decoupling: independent leader", "converging: strong group (broad participation or crowding)",
                   "converging: weak group (common risk)", "decoupling: behind its group"):
            T = F.get("cohesion")
            c = T.at[t_, "_all"] if (T is not None and t_ in T.index and "_all" in T.columns and isinstance(T.at[t_, "_all"], tuple)) else nan3
            out.append((f"B {t_[:45]}: P(trend189) - stable", c, True))
        for x in ("c_earn", "c_jump", "c_on", "c_id"):
            for key, lab in ((("fwdE_189", x), "later own energy"), (("abs", x), "absolute 189 return")):
                out.append((f"C {x} -> {lab}", F.get("composition", {}).get(key, nan3), False))
        LL = F.get("leadlag")
        for pair in [f"{a} / {b}" for a, b in LL_PAIRS]:
            for k, lab in (("_f", "x leads y"), ("_b", "y leads x")):
                r = LL[(LL["pair"] == pair) & (LL["sample"] == "all")] if LL is not None and len(LL) else []
                out.append((f"D {pair}: {lab}", r.iloc[0][k] if len(r) else nan3, False))
        return out
    rows = []
    real = {p: measures(M[p]["FIND"]) for p in ps}
    null = {p: measures(M[p].get("FIND0") or {}) for p in ps}
    for i, (lab, _, pct) in enumerate(real[ps[0]]):
        cr = [real[p][i][1] for p in ps]
        cn = [null[p][i][1] for p in ps]
        f = (lambda c: fmt_ci(*c, pct=True) if np.isfinite(c[0]) else "") if pct else (lambda c: fmt_ci(*c) if np.isfinite(c[0]) else "")
        r = dict(measure=lab, **{p: f(c) for p, c in zip(ps, cr)}, verdict=verdict(cr))
        if any(M[p].get("FIND0") for p in ps):
            r.update({f"NULL {p}": f(c) for p, c in zip(ps, cn)})
            r["null verdict"] = verdict(cn)
            sr = [np.sign(c[0]) for c in cr if np.isfinite(c[0]) and (c[1] > 0 or c[2] < 0)]
            sn = [np.sign(c[0]) for c in cn if np.isfinite(c[0]) and (c[1] > 0 or c[2] < 0)]
            if r["verdict"] in ("stable", "one environment only") and sn and set(sn) & set(sr):
                r["verdict"] += ", ALSO IN NULL (method artefact)"
        rows.append(r)
    for v in MECH:
        cells = []
        for p in ps:
            T5 = M[p].get("T5", {})
            cells.append((T5[189].at[v, "_d"], T5[189].at[v, "_lo"], T5[189].at[v, "_hi"]) if 189 in T5 and v in T5[189].index else nan3)
        rows.append(dict(measure=f"T5 matched trend-fail difference (189s): {v}", **{p: _cell(c) for p, c in zip(ps, cells)},
                         verdict=verdict(cells)))
    T = pd.DataFrame(rows).fillna("")
    print(T.to_string(index=False))
    print("\nOnsets: first separation of 9-month continuation from failure (weeks from the actionable onset), by period (NULL in "
          "brackets):")
    sep = {}
    for p in ps:
        on = M[p]["FIND"].get("onsets", {}).get("act_189") or {}
        on0 = (M[p].get("FIND0") or {}).get("onsets", {}).get("act_189") or {}
        sep[p] = {v: ("" if d["first_sep"] is None else f"{d['first_sep']:+d}w") +
                  (f" ({'' if on0.get(v, {}).get('first_sep') is None else '%+dw' % on0[v]['first_sep']})" if on0 else "")
                  for v, d in on.items()}
    print(pd.DataFrame(sep).to_string())
    print("\nLeaders, followers, independent movers: P(9-month relative trend) and peers' later energy, by period:")
    for p in ps:
        for lab, F in (("real", M[p]["FIND"]), ("NULL", M[p].get("FIND0") or {})):
            T3 = F.get("leaders", {}).get("table")
            if T3 is not None and len(T3):
                print(f"  {p} {lab}: " + "; ".join(f"{c.split(' (')[0]} {T3.at[c, 'P_trend189']:.3f} (n {int(T3.at[c, 'onsets'])}), "
                                                   f"peers {T3.at[c, 'peers fwdE63']}" for c in T3.index))
    M["stability"] = T


def main():
    global M1
    print(f"{VERSION}\nperiods {RUN_PERIODS}; horizons {OUT_H}; emerging q {EMERGING_Q}; trend q {TREND_Q} with relative drawdown <= "
          f"{TREND_DD} of the gain; study population: U_broad, price >= {MIN_PRICE}, raw dollar volume >= {MIN_DV:,.0f}, "
          f"{MIN_HIST} sessions of history, a real trade within {STALE_MAX} sessions")
    t_main = _time.time()
    cal_f, spy = calendar()
    k_off = warmup_offset(cal_f)
    M1 = {}
    for name in RUN_PERIODS:
        try:
            M1[name] = run_period(name, cal_f, k_off)
        except StopRun as e_:
            print(f"PERIOD {name} STOPPED: {e_}")
        except Exception:
            print(f"PERIOD {name} FAILED (reported; other periods continue):\n" + traceback.format_exc())
        if name != RUN_PERIODS[-1]:
            for k_ in ("S", "A"):
                B_CUR.pop(k_, None) if isinstance(B_CUR, dict) else None
            M1D11.pop(name, None)                       # the period's bars too (a re-run reloads them)
            try:
                _gc.collect()
            except Exception:
                pass
            print(f"   memory released after {name} (peak so far {rss_mb():,.0f} MB)")
    _safe("STABILITY", cross_period, M1)
    print(f"\nTotal {_time.time() - t_main:,.0f} s. Everything stays in this notebook as M1[period] (R: observation record, C: "
          "outcome classes, EPS: episodes, FIND: dynamics results, FIND0: the null market's; R10 the v1.0 view for 1999-2003). " +
          ("show_stock is available only with NULL_RUN = False (the null pass releases the states). " if NULL_RUN else
           "The last period's states are in B_CUR: show_stock(\"TICKER or full id\", \"YYYY-MM-DD\"). ") +
          "Nothing was written anywhere.")
    return M1


M1 = {}
if IN_QC:
    try:
        M1 = main()
    except StopRun as e_:
        print("M-001 STOPPED: " + str(e_))
