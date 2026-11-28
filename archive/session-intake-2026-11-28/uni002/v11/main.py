# =============================================================================================================
# WUPHASE UNI-002 PILOT (one file, runs as a QC backtest). Two years of the universe feed, streamed every session.
#
# It places NO orders, writes nothing to the ObjectStore and changes no other project. Results go to the backtest log.
# Purpose (protocol of 27 Nov 2026, "small computational pilots before full-scale studies"):
#   P1  price conventions: is DollarVolume raw price x raw volume; does MarketCap stay continuous across splits; on which
#       feed day does the raw price, volume and split factor change; Price against AdjustedPrice / PriceFactor
#   P2  disappearances: temporary gaps against final exits; QC's Security Master (SecurityReference.DelistingDate and
#       DelistingReason, and Delisting events from history) before any disappearance is treated as terminal
#   P3  identifiers (U2): ticker changes inside one SecurityIdentifier; tickers reused by several identifiers
#   P4  U1: is HasFundamentalData fixed for each security
#   P5  U3: classification K1 to K5, share of entries and of dollar volume per year (K5 never counted as equity)
#   P6  U4: missing sessions and repeated closes per security, against the thresholds fixed before the run
#       (10% missing, 5% repeated closes); the broad flagged population against the stricter U_price
#   P7  population sizes: U_raw, U_equity, U_fund, U_price, CYP's U_trade (weekly approximation)
#   P8  runtime and memory, by month
# Classification states:
#   K1 classified common (OBS-001 U_broad rule: fundamentals, ST00000001, not a non-primary share, not a depositary
#      receipt, not an ETF, NYSE/Nasdaq/NYSE American)    K2 classified, not common
#   K3 unclassified, held by SPY, IWM or VTI in the latest holdings file received
#   K4 unclassified, evidence of a fund: has ETF holdings of its own (probe on the top unclassified names by dollar
#      volume at two dates; the probe's coverage is printed) or is SPY/IWM/VTI itself
#   K5 unclassified, unknown
# Known corporate events are used only as checks; dates are approximate public dates, matched within 5 sessions.
# =============================================================================================================
from AlgorithmImports import *
import time as _time
import traceback
from collections import Counter, defaultdict
from datetime import datetime, timedelta, date

import numpy as np
import pandas as pd

VERSION = "WuPhase UNI-002 pilot v1.1 (28 Nov 2026)"
START, END = "2021-01-01", "2022-12-31"          # overridable with the parameters "start" and "end"
MISS_MAX, REP_MAX = 0.10, 0.05                    # U_price thresholds, fixed before the run
MIN_SPAN = 21                                     # sessions in the window before per-security rates are judged
SAMPLE_EVERY = 5                                  # identity checks (DollarVolume, AdjustedPrice) every 5th session
RECLASS_EVERY = 21                                # classified names are re-read every 21 sessions
PROBE_N = 150                                     # K4 probe: unclassified names per probe date
PRE, POST = 3, 5                                  # split windows: sessions kept before and after the factor change
ALLOWED_EXCH = {"NYS", "NAS", "ASE"}
BROAD_ETFS = ("SPY", "IWM", "VTI")
P = dict(min_market_cap_usd=500_000_000.0, max_market_cap_usd=15_000_000_000.0, min_adv_usd=5_000_000.0,
         universe_size=300)
EXCLUDED_SECTORS = {103, 207, 104}
FUND_PROXY_GROUPS = {10601, 10602, 10606}
KNOWN_SPLITS = [("NVDA", "2021-07-20", 4), ("AMZN", "2022-06-06", 20), ("GOOGL", "2022-07-18", 20),
                ("GOOG", "2022-07-18", 20), ("TSLA", "2022-08-25", 3), ("SHOP", "2022-06-29", 10),
                ("DXCM", "2022-06-13", 4), ("PANW", "2022-09-14", 3)]
KNOWN_RENAMES = [("FB", "META", "2022-06-09"), ("NLOK", "GEN", "2022-11-08"), ("ANTM", "ELV", "2022-06-28"),
                 ("VIAC", "PARA", "2022-02-16"), ("DISCA", "WBD", "2022-04-11")]
KNOWN_EXITS = [("XLNX", "2022-02-14", "acquired by AMD"), ("CERN", "2022-06-08", "acquired by Oracle"),
               ("CTXS", "2022-09-30", "taken private"), ("TWTR", "2022-10-27", "taken private")]


def _a(obj, pascal, snake, default=None):
    if obj is None:
        return default
    try:
        return getattr(obj, snake)
    except Exception:
        try:
            return getattr(obj, pascal)
        except Exception:
            return default


def fnum(x):
    try:
        v = float(x)
        return v if np.isfinite(v) else 0.0
    except Exception:
        return 0.0


def day(x):
    if x is None:
        return pd.NaT
    try:
        t = pd.Timestamp(str(x)).normalize()
        return t if t.year >= 1900 else pd.NaT
    except Exception:
        return pd.NaT


def rss_mb():
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    except Exception:
        return float("nan")


def lg(a, b):
    return float(np.log(a / b)) if a > 0 and b > 0 else float("nan")


def cyp_extract(funds):
    """CYP's FundamentalSelectionFunction filter loop, field for field (as in C-001)."""
    recs = []
    for f in funds:
        if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
            continue
        if fnum(_a(f, "Price", "price", 0)) <= 15:
            continue
        if fnum(_a(f, "DollarVolume", "dollar_volume", 0)) < P["min_adv_usd"]:
            continue
        mc = fnum(_a(f, "MarketCap", "market_cap", 0))
        if not (P["min_market_cap_usd"] <= mc <= P["max_market_cap_usd"]):
            continue
        ac = _a(f, "AssetClassification", "asset_classification")
        sc = int(fnum(_a(ac, "MorningstarSectorCode", "morningstar_sector_code", 0)))
        if sc <= 0 or sc in EXCLUDED_SECTORS:
            continue
        sr = _a(f, "SecurityReference", "security_reference")
        if _a(sr, "IsEtf", "is_etf", None) is True:
            continue
        ig = int(fnum(_a(ac, "MorningstarIndustryGroupCode", "morningstar_industry_group_code", 0)))
        if ig in FUND_PROXY_GROUPS:
            continue
        eid = _a(sr, "ExchangeId", "exchange_id", None) if sr is not None else None
        if not eid or eid not in ALLOWED_EXCH:
            continue
        sym = _a(f, "Symbol", "symbol")
        cid = _a(_a(f, "CompanyReference", "company_reference"), "CompanyId", "company_id", None)
        recs.append(dict(sid=str(_a(sym, "ID", "id")), tk=str(_a(sym, "Value", "value", "")), cid=cid,
                         dv=fnum(_a(f, "DollarVolume", "dollar_volume", 0))))
    return recs


def cyp_select(recs):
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


def classify(f):
    """1 = K1 classified common, 2 = K2 classified non-common, 0 = unclassified (K3 to K5 decided each day).
    Also returns the depositary-receipt flag so its effect can be counted."""
    if not _a(f, "HasFundamentalData", "has_fundamental_data", False):
        return 0, False, ""
    sr = _a(f, "SecurityReference", "security_reference")
    if sr is None:
        return 2, False, "no SecurityReference"
    dr = _a(sr, "IsDepositaryReceipt", "is_depositary_receipt", None) is True
    if _a(sr, "IsEtf", "is_etf", None) is True:
        return 2, dr, "IsEtf"
    st = _a(sr, "SecurityType", "security_type", None)
    if st is not None and str(st) != "ST00000001":
        return 2, dr, f"type {st}"
    if _a(sr, "IsPrimaryShare", "is_primary_share", None) is False:
        return 2, dr, "not primary share"
    if dr:
        return 2, dr, "depositary receipt"
    ex = _a(sr, "ExchangeId", "exchange_id", None)
    return (1, dr, "") if ex in ALLOWED_EXCH else (2, dr, f"exchange {ex}")


class Sec:
    __slots__ = ("fi", "li", "n", "rep", "repz", "zv", "hft", "hff", "gaps", "p", "v", "dv", "mc", "pf", "sf", "adj",
                 "k", "kl", "tk", "tks", "ndiv", "nspl", "jump", "hist", "dvsum", "ne", "nk1", "dr", "kchg", "why")

    def __init__(self, i, tk):
        self.fi, self.li, self.n = i, -1, 0
        self.rep = self.repz = self.zv = self.hft = self.hff = self.gaps = self.ndiv = self.nspl = self.jump = 0
        self.p = self.v = self.dv = self.mc = self.pf = self.sf = self.adj = 0.0
        self.k, self.kl, self.tk, self.tks = -1, 5, tk, [(tk, i)]
        self.hist, self.dvsum, self.ne, self.nk1, self.dr, self.kchg, self.why = [], 0.0, 0, 0, False, 0, ""


class Uni002Pilot(QCAlgorithm):

    def initialize(self):
        s, e = self._pd("start", START), self._pd("end", END)
        self.set_start_date(s.year, s.month, s.day)
        self.set_end_date(e.year, e.month, e.day)
        self.set_cash(100000)
        self.spy = self.add_equity("SPY", Resolution.DAILY).symbol
        self.universe_settings.resolution = Resolution.DAILY
        self.add_universe(self._select)
        self.etf_sets, self.etf_files, self.etf_union, self.etf_dirty = {}, Counter(), set(), False
        for tk in BROAD_ETFS:
            try:
                self.add_universe(self.universe.etf(tk, self.universe_settings, self._etf_cb(tk)))
            except Exception as ex:
                self.log(f"ETF universe {tk} could not be added: {type(ex).__name__}: {str(ex)[:200]}")
        self.funds, self.fund_tk = set(), set(BROAD_ETFS)
        self.probe_q, self.probes, self.probe_hits, self.probe_err = [], [], {}, 0
        self.days, self.sel_t, self.months = [], [], []
        self.st, self.syms, self.tk_sids = {}, {}, defaultdict(set)
        self.cnt, self.dvs = defaultdict(Counter), defaultdict(Counter)
        self.pops = []                       # per session: raw, K1..K5 counts
        self.pend, self.events = [], []
        self.gone_ev, self.gap_len = [], []
        self.prev = {}
        self.id_dv, self.id_adj, self.id_skip = [], [], Counter()
        self.weeks, self.last_week = [], None
        self.reclass = Counter()
        self.dup_days, self.dup_n, self.rep_day = Counter(), [], []
        self.errors = []
        self.mode = None
        self.t0 = _time.time()
        self.log(f"{VERSION}: window {s.date()} to {e.date()}. No orders, no ObjectStore. Results print at the end.")

    # ---------- helpers ----------
    def _pd(self, name, default):
        v = None
        try:
            v = self.get_parameter(name)
        except Exception:
            pass
        try:
            return pd.Timestamp(v if v else default)
        except Exception:
            return pd.Timestamp(default)

    def say(self, text):
        for line in str(text).split("\n"):
            self.log(line if line.strip() else ".")

    def banner(self, txt):
        self.say("=" * 100 + "\n" + txt + "\n" + "=" * 100)

    def _open(self, d):
        try:
            return bool(self.securities[self.spy].exchange.hours.is_date_open(datetime(d.year, d.month, d.day)))
        except Exception:
            return d.weekday() < 5

    def _prev_open(self, d):
        x = d - timedelta(days=1)
        for _ in range(12):
            if self._open(x):
                return x
            x -= timedelta(days=1)
        return None

    def _etf_cb(self, tk):
        def cb(constituents):
            try:
                s = set()
                for c in constituents:
                    s.add(str(c.symbol.id))
                if s:
                    self.etf_sets[tk] = s
                    self.etf_files[tk] += 1
                    self.etf_dirty = True
            except Exception:
                self.errors.append(traceback.format_exc())
            return Universe.UNCHANGED
        return cb

    def _probe_cb(self, sid):
        def cb(constituents):
            try:
                n = 0
                for _ in constituents:
                    n += 1
                if n:
                    if sid not in self.probe_hits:
                        self.probe_hits[sid] = n
                    self.funds.add(sid)
            except Exception:
                self.errors.append(traceback.format_exc())
            return Universe.UNCHANGED
        return cb

    def on_data(self, data):
        if not self.probe_q:
            return
        q, self.probe_q = self.probe_q, []
        for sid, sym in q:
            try:
                self.add_universe(self.universe.etf(sym, self.universe_settings, self._probe_cb(sid)))
            except Exception:
                self.probe_err += 1

    # ---------- the daily pass ----------
    def _select(self, fundamental):
        t0 = _time.perf_counter()
        try:
            s = self._prev_open(self.time.date())
            if s is not None and not (self.days and self.days[-1] == s):
                self._day(s, list(fundamental))
                self.sel_t.append(_time.perf_counter() - t0)
        except Exception:
            msg = traceback.format_exc()
            self.errors.append(msg)
            if len(self.errors) <= 5:
                self.log("DAY ERROR (run continues): " + msg[-800:])
        return Universe.UNCHANGED

    def _read(self, f):
        if self.mode is None:
            try:
                _ = (f.symbol.id, f.price, f.volume, f.dollar_volume, f.has_fundamental_data, f.price_factor,
                     f.split_factor, f.market_cap)
                self.mode = "snake"
            except Exception:
                self.mode = "generic"
        if self.mode == "snake":
            return (f.symbol, fnum(f.price), fnum(f.volume), fnum(f.dollar_volume), bool(f.has_fundamental_data),
                    fnum(f.price_factor), fnum(f.split_factor))
        return (_a(f, "Symbol", "symbol"), fnum(_a(f, "Price", "price", 0)), fnum(_a(f, "Volume", "volume", 0)),
                fnum(_a(f, "DollarVolume", "dollar_volume", 0)),
                bool(_a(f, "HasFundamentalData", "has_fundamental_data", False)),
                fnum(_a(f, "PriceFactor", "price_factor", 0)), fnum(_a(f, "SplitFactor", "split_factor", 0)))

    def _day(self, s, fl):
        i = len(self.days)
        self.days.append(s)
        y = s.year
        if self.etf_dirty:
            self.etf_union = set().union(*self.etf_sets.values()) if self.etf_sets else set()
            self.etf_dirty = False
        etfu, funds, st = self.etf_union, self.funds, self.st
        cK, dK = self.cnt[y], self.dvs[y]
        kc = Counter()
        sample = i % SAMPLE_EVERY == 0
        refresh = i % RECLASS_EVERY == 0
        cur = {}
        idv, iadj = [], []
        uncl = []
        tkday, ndup, nrep, ncons = {}, 0, 0, 0
        for f in fl:
            sym, p, v, dv, hf, pf, sf = self._read(f)
            sid = str(sym.id)
            tk = str(sym.value)
            cur[sid] = f
            r = st.get(sid)
            if r is None:
                r = Sec(i, tk)
                st[sid] = r
                self.syms[sid] = sym
                self.tk_sids[tk].add(sid)
            elif tk != r.tk:
                r.tks.append((tk, i))
                r.tk = tk
                self.tk_sids[tk].add(sid)
            o = tkday.get(tk)
            if o is None:
                tkday[tk] = sid
            else:
                ndup += 1
                self.dup_days[(tk, o, sid) if o < sid else (tk, sid, o)] += 1
            mc = fnum(_a(f, "MarketCap", "market_cap", 0)) if hf else 0.0
            # sessions, gaps, repeats, zero volume, fundamental flag
            if r.li == i - 1:
                ncons += 1
                if p > 0 and p == r.p:
                    nrep += 1
                    r.rep += 1
                    if v <= 0:
                        r.repz += 1
            elif r.li >= 0:
                r.gaps += 1
                self.gap_len.append(i - 1 - r.li)
            r.n += 1
            if v <= 0:
                r.zv += 1
            if hf:
                r.hft += 1
            else:
                r.hff += 1
            # classification: first sight, every RECLASS_EVERY sessions, or when the fundamental flag changes
            if r.k < 0 or (refresh and hf) or ((r.k == 0) == hf):
                k, dr, why = classify(f)
                r.why = why
                if r.k >= 0 and k != r.k:
                    r.kchg += 1
                    self.reclass[(r.k, k)] += 1
                r.k, r.dr = k, r.dr or dr
            k = r.k if r.k > 0 else (3 if sid in etfu else (4 if (sid in funds or tk in self.fund_tk) else 5))
            r.kl = k
            kc[k] += 1
            cK[k] += 1
            dK[k] += dv
            r.dvsum += dv
            if k in (1, 3):
                r.ne += 1
            if k == 1:
                r.nk1 += 1
            if r.k == 0 and k != 3 and k != 4:
                uncl.append((dv, sid, sym))
            # corporate actions: split factor change, else price factor change (dividend); raw jumps the factors miss
            adj = p * pf
            tup = (i, p, v, dv, mc, pf, sf)
            if r.sf > 0 and sf > 0 and abs(sf / r.sf - 1.0) > 1e-6:
                r.nspl += 1
                self.pend.append(dict(sid=sid, i=i, ratio=sf / r.sf, pre=list(r.hist), d0=tup, post=[], left=POST))
            elif r.pf > 0 and pf > 0 and abs(pf / r.pf - 1.0) > 1e-7:
                r.ndiv += 1
            elif r.li == i - 1 and r.p > 0 and p > 0 and abs(lg(p, r.p)) > 0.5878 and r.adj > 0 and abs(lg(adj, r.adj)) < 0.3:
                r.jump += 1
            r.hist.append(tup)
            if len(r.hist) > PRE:
                r.hist.pop(0)
            r.p, r.v, r.dv, r.mc, r.pf, r.sf, r.adj, r.li = p, v, dv, mc, pf, sf, adj, i
            if sample and p > 0 and v > 0 and dv > 0:
                idv.append(dv / (p * v))
                a = fnum(_a(f, "AdjustedPrice", "adjusted_price", 0))
                if a > 0 and pf > 0 and sf > 0:
                    iadj.append(a / (p * pf * sf))
        # split windows waiting for later sessions
        if self.pend:
            keep = []
            for ev in self.pend:
                if ev["i"] == i:
                    keep.append(ev)
                    continue
                r = st[ev["sid"]]
                ev["post"].append(r.hist[-1] if r.li == i else None)
                ev["left"] -= 1
                (keep if ev["left"] > 0 else self.events).append(ev)
            self.pend = keep
        if sample:
            self.id_dv.append(np.asarray(idv, np.float32))
            self.id_adj.append(np.asarray(iadj, np.float32))
        # disappearances: what yesterday's record says about each name missing today
        if self.prev:
            for sid in self.prev.keys() - cur.keys():
                f = self.prev[sid]
                dd, why = pd.NaT, None
                try:
                    if _a(f, "HasFundamentalData", "has_fundamental_data", False):
                        sr = _a(f, "SecurityReference", "security_reference")
                        dd = day(_a(sr, "DelistingDate", "delisting_date", None))
                        why = _a(sr, "DelistingReason", "delisting_reason", None)
                        why = str(why).strip() if why is not None and str(why).strip() else None
                except Exception:
                    pass
                self.gone_ev.append((sid, i - 1, dd, why))
        self.prev = cur
        self.pops.append((len(fl), kc[1], kc[2], kc[3], kc[4], kc[5]))
        self.dup_n.append(ndup)
        self.rep_day.append((s, nrep / ncons if ncons else float("nan"), ncons))
        # K4 probe: the largest unclassified names (not held by the broad ETFs) on the first session and after a year
        if i in (0, 252) and uncl:
            uncl.sort(key=lambda x: -x[0])
            tot = sum(x[0] for x in uncl)
            pick = [(sid, sym) for _, sid, sym in uncl[:PROBE_N] if sid not in self.probe_hits]
            self.probes.append((s, len(uncl), len(pick), sum(x[0] for x in uncl[:PROBE_N]) / tot if tot > 0 else float("nan"),
                                set(x[1] for x in uncl[:PROBE_N])))
            self.probe_q.extend(pick)
        # CYP's U_trade, approximated by a refresh on the first session of each week
        wk = s.isocalendar()[:2]
        if wk != self.last_week:
            self.last_week = wk
            try:
                sel = cyp_select(cyp_extract(fl))
                ks = Counter(st[r_["sid"]].kl for r_ in sel if r_["sid"] in st)
                self.weeks.append((s, len(sel), ks))
            except Exception:
                self.errors.append(traceback.format_exc())
        # progress by month
        if not self.months or self.months[-1][0] != (s.year, s.month):
            self.months.append(((s.year, s.month), len(fl), len(st), round(_time.time() - self.t0), round(rss_mb())))
            self.log(f"  {s}: {len(fl):,} entries, {len(st):,} securities so far, {_time.time() - self.t0:,.0f}s, "
                     f"peak memory {rss_mb():,.0f} MB")

    # ---------- results ----------
    def on_end_of_algorithm(self):
        T = len(self.days)
        if T < 2:
            self.say(f"{VERSION}: only {T} sessions received; nothing to report. Errors: {len(self.errors)}")
            return
        sel = np.array(self.sel_t)
        pops = np.array(self.pops, float)
        self.banner(f"{VERSION}\nUNI-002 PILOT: {T} sessions, {self.days[0]} to {self.days[-1]}")
        self.say(f"Entries per session: min {pops[:, 0].min():,.0f}, mean {pops[:, 0].mean():,.0f}, max {pops[:, 0].max():,.0f}. "
                 f"Distinct SecurityIdentifiers: {len(self.st):,}. Field access: {self.mode}.\n"
                 f"Time inside the daily pass: mean {sel.mean():.2f}s, 95th percentile {np.percentile(sel, 95):.2f}s, "
                 f"max {sel.max():.2f}s, total {sel.sum():,.0f}s. Wall time so far {_time.time() - self.t0:,.0f}s. "
                 f"Peak memory {rss_mb():,.0f} MB.\nETF holdings files received: {dict(self.etf_files)}; "
                 f"latest set sizes: { {k: len(v) for k, v in self.etf_sets.items()} }.")
        for nm, fn in (("P1", self.p1_prices), ("P2", self.p2_exits), ("P3", self.p3_ids), ("P4", self.p4_u1),
                       ("P5", self.p5_classes), ("P6", self.p6_stale), ("P7", self.p7_pops), ("P8", self.p8_cost)):
            try:
                fn()
            except Exception:
                self.say(f"{nm} FAILED (reported; the other tables continue):\n" + traceback.format_exc()[-1500:])
        self.say(f"Errors during the run: {len(self.errors)}" + (f". First:\n{self.errors[0][-1200:]}" if self.errors else "")
                 + f"\nTotal {_time.time() - self.t0:,.0f}s. No orders were placed and nothing was written anywhere.")

    def _tk_of(self, sid):
        r = self.st.get(sid)
        return "/".join(t for t, _ in r.tks) if r else sid

    def _window(self, ev):
        W = [(-len(ev["pre"]) + j, t) for j, t in enumerate(ev["pre"])] + [(0, ev["d0"])] + \
            [(j + 1, t) for j, t in enumerate(ev["post"])]
        return [(o, t) for o, t in W if t is not None]

    def _event_row(self, ev):
        W = self._window(ev)
        R = ev["ratio"]
        lr = np.log(R)
        best = None
        for (o0, a), (o1, b) in zip(W[:-1], W[1:]):
            if b[0] - a[0] != 1:
                continue
            res = lg(b[1], a[1]) + lr
            if np.isfinite(res) and (best is None or abs(res) < abs(best[1])):
                best = (o1, res, a, b)
        row = dict(sid=ev["sid"], tk=self._tk_of(ev["sid"]), date=str(self.days[ev["i"]]), ratio=R)
        if best is None:
            return row
        o1, res, a, b = best
        row.update(price_lag=o1, price_resid=res, vol_lr=lg(b[2], a[2]) / lr, dv_lr=lg(b[3], a[3]) / lr,
                   mc_lr=lg(b[4], a[4]) / lr if a[4] > 0 and b[4] > 0 else np.nan)
        mcj = [o1_ for (o0_, a_), (o1_, b_) in zip(W[:-1], W[1:])
               if a_[4] > 0 and b_[4] > 0 and abs(abs(lg(b_[4], a_[4])) - abs(lr)) < 0.25 * abs(lr)]
        row["mc_jump_lag"] = mcj[0] if mcj else None
        return row

    def p1_prices(self):
        self.banner("P1  PRICE CONVENTIONS")
        d = np.concatenate(self.id_dv) if self.id_dv else np.array([])
        a = np.concatenate(self.id_adj) if self.id_adj else np.array([])
        q = (0.001, 0.01, 0.5, 0.99, 0.999)
        if len(d):
            self.say(f"DollarVolume / (Price x Volume), {len(d):,} entry-sessions with volume (every {SAMPLE_EVERY}th session): "
                     + ", ".join(f"q{x}: {np.quantile(d, x):.4f}" for x in q)
                     + f". Within 1%: {np.mean(np.abs(d - 1) < 0.01):.4f}; within 0.1%: {np.mean(np.abs(d - 1) < 0.001):.4f}.")
        if len(a):
            self.say(f"AdjustedPrice / (Price x PriceFactor x SplitFactor), {len(a):,} entry-sessions: "
                     + ", ".join(f"q{x}: {np.quantile(a, x):.6f}" for x in q)
                     + f". Within 1e-6: {np.mean(np.abs(a - 1) < 1e-6):.4f}.")
        rows = [self._event_row(ev) for ev in self.events]
        E = pd.DataFrame(rows)
        npend = len(self.pend)
        if not len(E) or "price_lag" not in E:
            self.say(f"No completed split-factor changes ({npend} still open at the end).")
            return
        fwd, rev = E[E["ratio"] > 1], E[E["ratio"] < 1]
        self.say(f"Split-factor changes: {len(E)} completed ({len(fwd)} forward splits, {len(rev)} reverse), "
                 f"{npend} too close to the end. Dividend-only price-factor changes: "
                 f"{sum(r.ndiv for r in self.st.values()):,}. Raw price jumps of more than 80% with a continuous "
                 f"Price x PriceFactor and no factor change (splits the factors miss): {sum(r.jump for r in self.st.values())}.")
        ok = E.dropna(subset=["price_lag"])
        lag = Counter(ok["price_lag"].astype(int))
        self.say("Session (relative to the factor change, 0 = same feed session) on which the raw price moved by the "
                 f"split ratio: {dict(sorted(lag.items()))}. |residual| median {ok['price_resid'].abs().median():.4f}, "
                 f"share under 0.10: {np.mean(ok['price_resid'].abs() < 0.10):.3f}.")
        good = ok[ok["price_resid"].abs() < 0.10]
        if len(good):
            def share(col, lo, hi):
                x = good[col].dropna()
                return f"{np.mean((x > lo) & (x < hi)):.3f} of {len(x)}"
            self.say("On that session, each field's log change in units of log(split ratio) "
                     "(1 = scaled by the split, 0 = continuous, -1 = the raw price's move):\n"
                     f"   Volume: scaled (0.5 to 1.5) {share('vol_lr', 0.5, 1.5)}; continuous (-0.5 to 0.5) {share('vol_lr', -0.5, 0.5)}\n"
                     f"   DollarVolume: continuous {share('dv_lr', -0.5, 0.5)}; moved with the raw price (-1.5 to -0.5) {share('dv_lr', -1.5, -0.5)}\n"
                     f"   MarketCap: continuous {share('mc_lr', -0.5, 0.5)}; moved with the raw price {share('mc_lr', -1.5, -0.5)}; "
                     f"scaled up {share('mc_lr', 0.5, 1.5)}")
            mj = good["mc_jump_lag"].dropna()
            self.say(f"MarketCap jumps by about the split ratio somewhere in the window ({PRE} sessions before to {POST} after): "
                     f"{len(mj)} of {good['mc_lr'].notna().sum()} with market cap; at sessions {dict(Counter(mj.astype(int)))}.")
        kn = []
        for tk, dt, rr in KNOWN_SPLITS:
            sids = self.tk_sids.get(tk, set())
            t = pd.Timestamp(dt).date()
            hit = E[E["sid"].isin(sids)] if sids else E.iloc[0:0]
            hit = hit[[abs((pd.Timestamp(x).date() - t).days) <= 8 for x in hit["date"]]]
            if len(hit):
                h = hit.iloc[0]
                kn.append(dict(known=f"{tk} {dt} {rr}:1", found=h["date"], ratio=round(h["ratio"], 4), price_lag=h.get("price_lag"),
                               price_resid=h.get("price_resid"), vol=h.get("vol_lr"), dv=h.get("dv_lr"), mc=h.get("mc_lr"),
                               mc_jump_lag=h.get("mc_jump_lag")))
            else:
                kn.append(dict(known=f"{tk} {dt} {rr}:1", found="NOT FOUND" if sids else "ticker not in feed"))
        self.say("Known splits (vol, dv, mc in units of log split ratio on the price session):\n"
                 + pd.DataFrame(kn).to_string(index=False, float_format=lambda x: f"{x:+.3f}"))

    def p2_exits(self):
        self.banner("P2  DISAPPEARANCES AND QC's SECURITY MASTER")
        T = len(self.days)
        last = {}
        for sid, i, dd, why in self.gone_ev:
            last[sid] = (i, dd, why)
        final = {sid: v for sid, v in last.items() if self.st[sid].li == v[0] and v[0] < T - 1}
        g = np.array(self.gap_len)
        self.say(f"Disappearance events (in the feed one session, missing the next): {len(self.gone_ev):,}. "
                 f"Came back later (temporary gaps): {len(g):,}"
                 + (f", gap length in sessions median {np.median(g):.0f}, 95th percentile {np.percentile(g, 95):.0f}, max {g.max()}"
                    if len(g) else "") + f". Final exits inside the window: {len(final):,}.")
        syms = [self.syms[s] for s in final]
        sids = list(final)
        dl, note = self._delistings(syms, sids)
        rows = []
        for sid, (i, dd, why) in final.items():
            r = self.st[sid]
            ev = dl.get(sid, [])
            rows.append(dict(sid=sid, tk=self._tk_of(sid), last=self.days[i], K=r.kl, sm_date=dd, sm_reason=why,
                             dl_type=ev[0][1] if ev else None, dl_date=ev[0][0] if ev else None, last_price=r.p))
        F = pd.DataFrame(rows)
        self.say(f"Delisting events from history: {note}.")
        if len(F):
            F["sm"] = F["sm_date"].notna()
            F["dl"] = F["dl_type"].notna()
            tab = F.groupby("K").agg(exits=("sid", "size"), security_master_date=("sm", "sum"), delisting_event=("dl", "sum"),
                                     either=("sm", lambda s: int((s | F.loc[s.index, "dl"]).sum())))
            self.say("Final exits by class, with evidence from the Security Master (DelistingDate) and Delisting events:\n"
                     + tab.to_string())
            gap = [(pd.Timestamp(r_["sm_date"]) - pd.Timestamp(r_["last"])).days for _, r_ in F[F["sm"]].iterrows()]
            if gap:
                self.say(f"Security Master DelistingDate minus last session in the feed (days): "
                         f"median {np.median(gap):.0f}, min {min(gap)}, max {max(gap)}; within 5 days {np.mean(np.abs(gap) <= 5):.3f}.")
            self.say("Delisting reasons (Security Master), top 12: " + str(Counter(F["sm_reason"].dropna()).most_common(12)))
            self.say("Delisting event types: " + str(dict(Counter(F["dl_type"].dropna().astype(str)))))
            none = F[~F["sm"] & ~F["dl"]]
            self.say(f"Exits with no Security Master date and no Delisting event: {len(none)} "
                     f"(by class {dict(Counter(none['K']))}). Their terminal outcome stays a scenario (last price, -100%).")
            back = 0
            for sid in final:
                tks = {t for t, _ in self.st[sid].tks}
                if any(o != sid and self.st[o].fi > final[sid][0] for t in tks for o in self.tk_sids.get(t, ())):
                    back += 1
            self.say(f"Exited names whose ticker later appears on a different SecurityIdentifier: {back}.")
        kn = []
        for tk, dt, what in KNOWN_EXITS:
            hit = [s for s in self.tk_sids.get(tk, ())]
            if not hit:
                kn.append(dict(known=f"{tk} {dt} ({what})", status="ticker not in feed"))
                continue
            for s in hit:
                r = self.st[s]
                f_ = F[F["sid"] == s] if len(F) else F
                kn.append(dict(known=f"{tk} {dt} ({what})", last_seen=self.days[r.li], status="exit" if len(f_) else
                               ("in feed at end" if r.li == T - 1 else "gap only"),
                               sm_date=f_["sm_date"].iloc[0] if len(f_) else None, sm_reason=f_["sm_reason"].iloc[0] if len(f_) else None,
                               dl=f"{f_['dl_type'].iloc[0]} {f_['dl_date'].iloc[0]}" if len(f_) and f_["dl"].iloc[0] else None))
        self.say("Known exits:\n" + pd.DataFrame(kn).to_string(index=False))

    def _delistings(self, syms, sids):
        out = {}
        if not syms:
            return out, "no final exits"
        try:
            cls = Delisting
        except Exception:
            return out, "Delisting type unavailable"
        smap = {}
        for sy, sd in zip(syms, sids):
            smap[sd] = sd
            smap[str(sy)] = sd
        s = datetime.combine(self.days[0], datetime.min.time()) - timedelta(days=5)
        e = datetime.combine(self.days[-1], datetime.min.time()) + timedelta(days=2)
        n_ok, n_err, err = 0, 0, ""
        for a in range(0, len(syms), 300):
            part = syms[a:a + 300]
            try:
                h = self.history(cls, part, s, e)
            except Exception as ex:
                n_err += 1
                err = f"{type(ex).__name__}: {str(ex)[:120]}"
                continue
            n_ok += 1
            rows = []
            if isinstance(h, pd.DataFrame):
                for idx, r in h.iterrows():
                    sym = idx[0] if isinstance(idx, tuple) else r.get("symbol")
                    t = idx[-1] if isinstance(idx, tuple) else idx
                    typ = r.get("type", r.get("Type", None)) if hasattr(r, "get") else None
                    rows.append((sym, t, typ))
            else:
                try:
                    for item in h:
                        vals = item.values() if hasattr(item, "values") else [item]
                        for d_ in vals:
                            rows.append((d_.symbol, d_.time, getattr(d_, "type", None)))
                except Exception:
                    pass
            for sym, t, typ in rows:
                sd = None
                for cand in (str(getattr(sym, "id", "")), str(sym)):
                    if cand in smap:
                        sd = smap[cand]
                        break
                if sd is None:
                    continue
                ts = str(typ).lower()
                kind = "Delisted" if ("delisted" in ts or ts in ("1", "1.0")) else ("Warning" if ("warning" in ts or ts in ("0", "0.0")) else ts)
                out.setdefault(sd, []).append((day(t), kind))
        for sd in out:
            out[sd].sort(key=lambda x: (x[1] != "Delisted", x[0]))
        return out, f"{n_ok} requests answered, {n_err} failed{(' (' + err + ')') if err else ''}; names with an event {len(out)}"

    def p3_ids(self):
        self.banner("P3  IDENTIFIERS (U2)")
        multi = {s: r for s, r in self.st.items() if len({t for t, _ in r.tks}) > 1}
        reuse = {t: v for t, v in self.tk_sids.items() if len(v) > 1}
        self.say(f"SecurityIdentifiers that carried more than one ticker: {len(multi):,}. Tickers carried by more than one "
                 f"SecurityIdentifier: {len(reuse):,}.")
        ex = sorted(reuse.items(), key=lambda kv: -max(self.st[s].dvsum for s in kv[1]))[:15]
        if ex:
            self.say("Largest reused tickers (identifier: first to last session in the feed):\n" + "\n".join(
                f"   {t}: " + "; ".join(f"{s} {self.days[self.st[s].fi]} to {self.days[self.st[s].li]} {self.st[s].kl and 'K%d' % self.st[s].kl}"
                                       for s in sorted(v, key=lambda s: self.st[s].fi)) for t, v in ex))
        rows = []
        for old, new, dt in KNOWN_RENAMES:
            so, sn = self.tk_sids.get(old, set()), self.tk_sids.get(new, set())
            both = so & sn
            if both:
                s = sorted(both)[0]
                ch = [(t, str(self.days[i])) for t, i in self.st[s].tks]
                rows.append(dict(known=f"{old}->{new} {dt}", result="PASS: one identifier", sid=s, tickers=ch))
            elif so or sn:
                rows.append(dict(known=f"{old}->{new} {dt}", result="FAIL: split" if (so and sn) else "only one ticker seen",
                                 sid="; ".join(sorted(so | sn)), tickers=""))
            else:
                rows.append(dict(known=f"{old}->{new} {dt}", result="neither ticker in feed", sid="", tickers=""))
        self.say("Known ticker changes (U2 fails if a change splits one security into two):\n"
                 + pd.DataFrame(rows).to_string(index=False))
        ch = Counter(len({t for t, _ in r.tks}) for r in multi.values())
        self.say(f"Number of distinct tickers per multi-ticker identifier: {dict(sorted(ch.items()))}.")
        dn = np.array(self.dup_n)
        self.say(f"Same ticker on two identifiers in the SAME session: {len(self.dup_days):,} pairs; per session min {dn.min()}, "
                 f"mean {dn.mean():.1f}, max {dn.max()}. Largest pairs by sessions shared (ticker: identifier, class, "
                 f"fundamentals | identifier, class, fundamentals):")
        for (t, a_, b_), n in sorted(self.dup_days.items(), key=lambda kv: -kv[1])[:20]:
            ra, rb = self.st[a_], self.st[b_]
            self.say(f"   {t} {n} sessions: {a_} K{ra.kl} {'F' if ra.hft else '-'} dv {ra.dvsum / max(ra.n, 1):,.0f} | "
                     f"{b_} K{rb.kl} {'F' if rb.hft else '-'} dv {rb.dvsum / max(rb.n, 1):,.0f}")

    def p4_u1(self):
        self.banner("P4  U1: IS HasFundamentalData FIXED FOR EACH SECURITY")
        both = [(s, r) for s, r in self.st.items() if r.hft and r.hff]
        res = "PASS" if not both else "FAIL"
        self.say(f"U1 {res}: {len(both):,} of {len(self.st):,} securities had both values in the window.")
        if both:
            both.sort(key=lambda x: -x[1].dvsum)
            self.say("Largest by dollar volume (sessions with / without fundamental data, class at the end):\n" + "\n".join(
                f"   {self._tk_of(s)} {s}: {r.hft} / {r.hff}, K{r.kl}" for s, r in both[:15]))
        self.say(f"Classification changes on re-reading (old K, new K; 0 = unclassified): {dict(self.reclass)}.")

    def p5_classes(self):
        self.banner("P5  U3: CLASSIFICATION K1 TO K5 (share of entries and of dollar volume, per year)")
        rows = []
        for y in sorted(self.cnt):
            c, d = self.cnt[y], self.dvs[y]
            tc, td = sum(c.values()), sum(d.values())
            row = dict(year=y, entry_sessions=tc)
            for k in range(1, 6):
                row[f"K{k}_n"] = c[k] / tc if tc else np.nan
            for k in range(1, 6):
                row[f"K{k}_dv"] = d[k] / td if td else np.nan
            rows.append(row)
        self.say(pd.DataFrame(rows).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
        last = Counter(r.kl for r in self.st.values())
        self.say(f"Securities by class on their last session: {dict(sorted(last.items()))}. Classified names flagged as "
                 f"depositary receipts (removed from K1): {sum(1 for r in self.st.values() if r.dr):,}.")
        why = defaultdict(lambda: [0, 0.0, []])
        for s_, r in self.st.items():
            if r.k == 2:
                w = why[r.why]
                w[0] += 1
                w[1] += r.dvsum
                w[2].append((r.dvsum, s_))
        tdv = sum(r.dvsum for r in self.st.values() if r.k == 2) or 1.0
        self.say("K2 by reason (securities, share of K2 dollar volume, largest names):\n" + "\n".join(
            f"   {k_ or '?'}: {w[0]:,}, {w[1] / tdv:.3f}, " + ", ".join(self._tk_of(x[1]) for x in sorted(w[2], reverse=True)[:8])
            for k_, w in sorted(why.items(), key=lambda kv: -kv[1][1])))
        for s, n_uncl, n_pick, cov, pset in self.probes:
            hits = sum(1 for x in pset if x in self.probe_hits)
            self.say(f"K4 probe {s}: {n_uncl:,} unclassified names not held by SPY/IWM/VTI; probed {n_pick} (the top {PROBE_N} "
                     f"cover {cov:.3f} of their dollar volume); with holdings of their own (funds): {hits}. Probe errors: {self.probe_err}.")
        top = sorted(((r.dvsum, s) for s, r in self.st.items() if r.kl == 5), reverse=True)[:20]
        self.say("Largest K5 names by dollar volume: " + ", ".join(self._tk_of(s) for _, s in top))

    def p6_stale(self):
        self.banner(f"P6  U4: MISSING SESSIONS AND REPEATED CLOSES (thresholds fixed before the run: missing > {MISS_MAX:.0%}, "
                    f"repeated close > {REP_MAX:.0%}; judged on securities with at least {MIN_SPAN} sessions in the window)")
        rows = []
        for s, r in self.st.items():
            span = r.li - r.fi + 1
            rows.append((r.kl, span, (span - r.n) / span, r.rep / max(r.n - 1, 1), r.repz, r.rep, r.zv / r.n, r.dvsum, r.ne,
                         r.nk1))
        D = pd.DataFrame(rows, columns=["K", "span", "miss", "rep", "repz", "repn", "zv", "dv", "ne", "nk1"])
        J = D[D["span"] >= MIN_SPAN].copy()
        J["fail_miss"], J["fail_rep"] = J["miss"] > MISS_MAX, J["rep"] > REP_MAX
        J["fail"] = J["fail_miss"] | J["fail_rep"]
        tab = J.groupby("K").agg(securities=("span", "size"), miss_median=("miss", "median"), rep_median=("rep", "median"),
                                 fail_missing=("fail_miss", "mean"), fail_repeat=("fail_rep", "mean"), fail_either=("fail", "mean"),
                                 zero_volume_median=("zv", "median"))
        tot = J.groupby("K")["dv"].sum()
        tab["dv_share_failing"] = J[J["fail"]].groupby("K")["dv"].sum().reindex(tab.index).fillna(0) / tot
        self.say(tab.to_string(float_format=lambda x: f"{x:.4f}"))
        self.say(f"Securities with fewer than {MIN_SPAN} sessions in the window (not judged): {int((D['span'] < MIN_SPAN).sum()):,}. "
                 f"Repeated closes on zero-volume sessions: {D['repz'].sum() / max(D['repn'].sum(), 1):.3f} of all repeats.")
        R = sorted(self.rep_day, key=lambda x: -x[1] if x[1] == x[1] else 0)
        rv = np.array([x[1] for x in self.rep_day if x[1] == x[1]])
        self.say(f"Share of names repeating yesterday's close, per session: median {np.median(rv):.4f}, 95th percentile "
                 f"{np.percentile(rv, 95):.4f}, max {rv.max():.4f}. Highest sessions: "
                 + ", ".join(f"{x[0]} {x[1]:.3f}" for x in R[:12]))
        pr = np.array([self.st[s].p for s in self.st])
        D["px"] = pr
        J = J.join(D["px"])
        J["pb"] = pd.cut(J["px"], [0, 1, 5, 15, 50, 1e12], labels=["<1", "1-5", "5-15", "15-50", ">50"])
        tb = J.groupby(["K", "pb"], observed=True).agg(n=("rep", "size"), rep_median=("rep", "median"), fail_repeat=("fail_rep", "mean"))
        self.say("Repeated closes by last price (securities, median repeat rate, share failing the 5% rule):\n"
                 + tb.to_string(float_format=lambda x: f"{x:.4f}"))
        self._uprice = J.loc[~J["fail"] & J["K"].isin([1, 3]), "ne"].sum() if len(J) else 0
        q = J[J["K"].isin([1, 3])]
        self.say(f"U_equity securities judged: {len(q):,}; entering U_price: {int((~q['fail']).sum()):,} "
                 f"({np.mean(~q['fail']):.3f}).")

    def p7_pops(self):
        self.banner("P7  POPULATION SIZES (average per session)")
        T = len(self.days)
        pops = np.array(self.pops, float)
        ne = sum(r.ne for r in self.st.values())
        nk1 = sum(r.nk1 for r in self.st.values())
        self.say(f"U_raw {pops[:, 0].mean():,.0f}; U_equity (K1 + K3) {ne / T:,.0f}; U_fund (K1) {nk1 / T:,.0f}; "
                 f"U_price (U_equity passing U4, judged over the window) {getattr(self, '_uprice', 0) / T:,.0f}; "
                 f"K2 {pops[:, 2].mean():,.0f}; K4 {pops[:, 4].mean():,.0f}; K5 {pops[:, 5].mean():,.0f}.")
        if self.weeks:
            n = np.array([w[1] for w in self.weeks])
            ks = Counter()
            for w in self.weeks:
                ks.update(w[2])
            self.say(f"CYP U_trade (weekly refresh on the first session of each week, an approximation of CYP's 7-day "
                     f"cycle): {len(self.weeks)} refreshes, size min {n.min()}, mean {n.mean():.0f}; members by class "
                     f"{dict(sorted(ks.items()))} (any outside K1 is a CYP pick the OBS-001 rule would not call common).")

    def p8_cost(self):
        self.banner("P8  RUNTIME AND MEMORY BY MONTH")
        M = pd.DataFrame([(f"{a}-{b:02d}", n, ns, t, m) for (a, b), n, ns, t, m in self.months],
                         columns=["month", "entries", "securities_so_far", "seconds", "peak_MB"])
        self.say(M.to_string(index=False))
        T = len(self.days)
        sec = self.months[-1][3] if self.months else 0
        self.say(f"Scaling estimate for 1998 to 2025 (~7,000 sessions) at this pilot's rate: about "
                 f"{(_time.time() - self.t0) / T * 7000 / 60:,.0f} minutes (memory is the binding limit, see the table), before any per-session panel is stored. "
                 f"Per-security state held: {len(self.st):,} records.")
