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
