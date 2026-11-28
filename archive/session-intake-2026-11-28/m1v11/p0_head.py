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




