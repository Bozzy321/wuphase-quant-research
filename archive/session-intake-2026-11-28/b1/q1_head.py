VERSION = "WuPhase build 1 pilot 2003 v1.0 (31 Oct 2026)"
T_START = _time.time()
import builtins as _bi


def print(*a, **k):                  # every line reaches the notebook as it is printed
    k.setdefault("flush", True)
    _bi.print(*a, **k)


print(f"{VERSION}: started {datetime.now():%H:%M:%S}. Progress lines follow.")

# %% [2] CONFIG (fixed before running; changing any value changes the table fingerprint and the backtest names)
PILOT_YEAR = 2003
DATA_START, DATA_END = datetime(1998, 1, 2), datetime(2005, 3, 1)   # 252 sessions after 2003 for outcomes
STATE_FROM = "1999-03-01"            # first session whose states may enter a model (one year of history before it)
N_SCEN = 200                         # shared joint scenarios per decision date
H_MAX = 252                          # sessions per scenario
BLOCK = 21                           # synchronised block length
MATURE = 26                          # a block origin s is usable at t only if s + 26 <= t (block + 5-session embargo)
K_SHARED = 32                        # shared 63-session scenario returns stored per (date, name)
K_SCALE = 0.01                       # int8 units of the stored scenario log returns (clipped to +-1.27)
DRAWS = 8                            # parameter draws (bootstrap refits of the drift model); scenario k uses draw k % 8
COST = 0.001                         # 10 bps a side, inside every position return
EARLY_TOP = 10                       # early candidates per day (highest formation hazard)
HOLD_GRID = (1.0, 2.0, 3.0, 4.0)     # holding rows: stop distance in ATR
HOLD_CHECK_OFFSET = 15               # holding rows: first SMA200 continuation check (sessions), then every 21
HOLD_MIN_SESSIONS = 38               # holding rows only for positions possibly held at least 38 sessions (about 55 days)
REFRESH_SESSIONS, REFRESH_ATR = 4, 1.0   # a possibly-held name's rows are refreshed after 4 sessions, a 1 ATR move or a phase change
REUSE_SESSION = True                 # a re-run in the same notebook session reuses the research results (no recomputation)
PEER_N, PEER_WIN, PEER_HL = 10, 126, 63
REL_TOP = 500                        # U_rel: top 500 U_obs names by dollar volume, plus U_research and U_trade
EMBARGO = 5
REFIT = "M"                          # monthly prequential refits
RIDGE = 3.0
TRAIN_EVERY = 5                      # training rows: every 5th session per name
HORIZONS = (5, 21, 63, 126, 189, 252)
TAIL_ROWS = 24                       # rows re-simulated for tail stability
TAIL_TOL = dict(lw=0.02, lw_rel=0.25, q05=0.02)   # replicate spread tolerance (sd across five N=200 replicates)
SEED = 20261031
STORE_LIMIT_MB = 50.0
STORE_MARGIN_MB = 1.0                # free space kept after the table and the three decision logs (0.25 MB each)
TABLE_PREFIX = "wuphase/build1/pilot2003_table_"
LOG_PREFIX = "wuphase/build1/pilot2003_log_"

P = dict(N_entry=100, k_atr_stop=4.0, min_market_cap_usd=500_000_000.0, max_market_cap_usd=15_000_000_000.0,
         min_adv_usd=5_000_000.0, universe_size=300, universe_refresh_days=7, cash=1_000_000.0, continuation_interval=30,
         warmup=272, min_viable=20)
EXCLUDED_SECTORS = {103, 207, 104}
FUND_PROXY_GROUPS = {10601, 10602, 10606}
ALLOWED_EXCH = {"NYS", "NAS", "ASE"}
BREADTH_ETFS = ["XLK", "XLY", "XLI", "XLF", "XLV"]
SECTOR_TO_ETF = {311: "XLK", 308: "XLK", 102: "XLY", 205: "XLV", 310: "XLI", 101: "XLI", 309: "XLI", 206: "XLV", 103: "XLF"}
T_PREOPEN = 8.75 / 24.0
T_CLOSE = 16.0 / 24.0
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
    """context for a measured stage: seconds and peak memory recorded in MEAS"""
    class _S:
        def __enter__(s):
            s.t0 = _time.time()
            banner(label)
            return s

        def __exit__(s, *a):
            MEAS.setdefault("stages", []).append((label.split("  ")[0], round(_time.time() - s.t0, 1), round(rss_mb())))
            return False
    return _S()
