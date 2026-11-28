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
    """Funds of the snapshot keyed exactly @@BT@@key@@BT@@ (the universe call at key 00:00), or None if QC has no such key.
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
    """the ticker security j carried in QC's snapshots on the last refresh on or before @@BT@@date@@BT@@ (point in time)"""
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
