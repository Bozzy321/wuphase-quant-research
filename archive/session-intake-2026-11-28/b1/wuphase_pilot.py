from AlgorithmImports import *
import base64
import json
import zlib
from collections import defaultdict
import numpy as np

# WuPhase build 1 pilot decision layer for the CYP clone (native LEAN). Parameter wp_mode:
#   cyp  trades exactly as CYP (every hook returns at once)
#   v1   entries: CYP candidates plus early candidates from the research table, ranked by MPV per unit of heat; an early
#        candidate needs MPV above the slot value S (0 in the pilot) and passes CYP's score, size and capacity checks
#   v3   v1 plus discretionary exits of positions held 60 days or more, from fresh holding rows only
# CYP's stop (4 ATR, ratcheting), continuation exits, slots, sector limit, heat and gross caps and buying power check are
# untouched and apply to every position, early ones included. A stale or missing row means no WuPhase action.
#
# MPV (approximate marginal 252-session log-growth contribution against not taking the action):
#   MPV = w mu - 0.5 w^2 m2 - 4 w Cov_K(X_a, R_p)
#   w: position weight (shares x price / portfolio value); mu, m2: mean and second moment of the position's simple
#   return to exit or 252 sessions under CYP management, net of 10 bps a side (research rows); X_a: the stock's 63-session
#   log return on K shared scenarios of that date; R_p = sum of w_j X_j over current holdings with fresh rows; the factor 4
#   scales 63-session covariance to 252 sessions (assumes independent 63-session blocks). An approximation, labelled so.

WP_STALE_SESSIONS = 5
WP_STALE_ATR = 2.0
WP_GRID = (1.0, 2.0, 3.0, 4.0)
WP_GRID_TOL = 0.25
WP_Q_AGREE = 0.75
WP_SLOT_VALUE = 0.0
WP_MIN_DAYS_EXIT = 60
WP_LOG_MAX_CHARS = 200000            # decision log cap (characters); lines beyond it are counted, not kept
E_FIELDS = ("mu", "m2", "q05", "q50", "q95", "ps21", "ps63", "lw", "lw_se", "lwpay", "lwpay_se", "fpos", "muR")
H_FIELDS = ("mu", "m2", "fpos", "q05")


def _wp_init(self):
    self._wp_mode = (self.GetParameter("wp_mode") or "cyp").strip().lower()
    if self._wp_mode not in ("cyp", "v1", "v3"):
        raise Exception("[WP] unknown wp_mode " + repr(self._wp_mode) + " (cyp, v1 or v3)")
    self._wp_n = defaultdict(int)
    self._wp_rank_pos = {}
    self._wp_log = []
    self._wp_log_chars = 0
    self._wp_early_taken = set()
    self.SetRuntimeStatistic("WP mode", self._wp_mode)
    if self._wp_mode == "cyp":
        return
    key = (self.GetParameter("wp_key") or "").strip()
    self._wp_log_key = (self.GetParameter("wp_log_key") or "").strip()
    if not key or not self.ObjectStore.ContainsKey(key):
        raise Exception("[WP] research table " + key + " not in the ObjectStore: run the build 1 pilot research cell first")
    raw = zlib.decompress(base64.b64decode(self.ObjectStore.Read(key)))
    hl = int.from_bytes(raw[:4], "little")
    hdr = json.loads(raw[4:4 + hl].decode("utf-8"))
    off = 4 + hl
    arrs = {}
    for name, dt, shape in hdr["arrays"]:
        n = int(np.prod(shape)) if len(shape) else 1
        a = np.frombuffer(raw, dtype=np.dtype(dt), count=n, offset=off).reshape(shape)
        off += a.nbytes
        arrs[name] = a
    self._wp_dates = hdr["dates"]
    self._wp_didx = {d: i for i, d in enumerate(self._wp_dates)}
    sids = hdr["sids"]
    self._wp_E = {}
    self._wp_early = defaultdict(list)
    ed, es, ee, ev = arrs["E_date"], arrs["E_sid"], arrs["E_early"], arrs["E_stats"].astype(np.float64)
    for k in range(len(ed)):
        d, s = self._wp_dates[int(ed[k])], sids[int(es[k])]
        self._wp_E[(d, s)] = (int(ee[k]), ev[k])
        if int(ee[k]) == 1:
            self._wp_early[d].append(s)
    self._wp_H = defaultdict(list)
    hd, hs, hr, hv = arrs["H_date"], arrs["H_sid"], arrs["H_ref"].astype(np.float64), arrs["H_stats"].astype(np.float64)
    for k in range(len(hd)):
        self._wp_H[sids[int(hs[k])]].append((int(hd[k]), hr[k, 0], hr[k, 1], hv[k].reshape(len(WP_GRID), len(H_FIELDS))))
    for s in self._wp_H:
        self._wp_H[s].sort(key=lambda x: x[0])
    self._wp_K = {}
    kd, ks, kx = arrs["K_date"], arrs["K_sid"], arrs["K_x"]
    scale = float(hdr.get("k_scale", 0.01))
    for k in range(len(kd)):
        self._wp_K[(int(kd[k]), sids[int(ks[k])])] = kx[k].astype(np.float64) * scale
    self.Log("[WP] mode=" + self._wp_mode + " key=" + key + " entry rows=" + str(len(self._wp_E)) + " holding rows=" +
             str(len(hd)) + " scenario rows=" + str(len(kd)) + " fingerprint=" + str(hdr.get("fingerprint")))
    self.SetRuntimeStatistic("WP table", str(hdr.get("fingerprint")))


def _wp_today(self):
    """(date string of the signal bar, its index in the table calendar or None)"""
    d = str(self._last_session)
    return d, self._wp_didx.get(d)


def _wp_scen(self, sid, di):
    """scenario vector of sid on today's table date only: scenario k is shared across names only within one date, so
    vectors of different dates are never combined"""
    if di is None:
        return None
    return self._wp_K.get((di, sid))


def _wp_holdings(self, di, exclude=None):
    """[(sid, weight, scenario vector or None)] of current equity holdings (SPY and breadth ETFs excluded)"""
    tpv = float(self.Portfolio.TotalPortfolioValue)
    out = []
    if tpv <= 0:
        return out
    ev = set(self.BREADTH_ETFS)
    for s in self.Portfolio.Keys:
        if s == self.spy or s.Value in ev or s.SecurityType != SecurityType.Equity:
            continue
        h = self.Portfolio[s]
        if not h.Invested:
            continue
        sid = str(s.ID)
        if exclude is not None and sid == exclude:
            continue
        out.append((sid, float(h.HoldingsValue) / tpv, self._wp_scen(sid, di)))
    return out


def _wp_rp(self, hold):
    """portfolio scenario return R_p = sum w_j X_j over holdings with a scenario vector; (R_p, holdings without one)"""
    rp, miss = None, 0
    for sid, w, x in hold:
        if x is None:
            miss += 1
            continue
        rp = w * x if rp is None else rp + w * x
    return rp, miss


def _wp_mpv_parts(w, mu, m2, x, rp):
    """(MPV, standalone opportunity w mu - 0.5 w^2 m2, shared-risk adjustment -4 w Cov_K(X, R_p))"""
    cov = 0.0
    if x is not None and rp is not None and len(x) == len(rp) and len(x) > 1:
        cov = float(np.mean((x - x.mean()) * (rp - rp.mean())))
    alone = w * mu - 0.5 * w * w * m2
    shared = -4.0 * w * cov
    return alone + shared, alone, shared


def _wp_mpv(w, mu, m2, x, rp):
    return _wp_mpv_parts(w, mu, m2, x, rp)[0]


def _wp_early_candidate(self, symbol, breadth):
    """CYP's own score, size and capacity rules for an early (not yet breaking out) candidate above its SMA200"""
    v = self._inputs(symbol)
    if v is None:
        return None, "nodata"
    sv, lh, av, avol = v["sma200"], v["hh_prev"], v["atr"], v["avgvol"]
    if sv is None or lh is None or av is None or avol is None or av <= 0:
        return None, "indnr"
    cc = float(v["close"])
    if cc <= sv:
        return None, "below_sma"
    if cc > lh:
        return None, "breakout"
    score = self._compute_entry_score(symbol, av, cc, breadth)
    if score < self.min_entry_score:
        return None, "score"
    ar = self._score_adjusted_risk(score)
    rps = self.k_atr_stop * av
    tpv = float(self.Portfolio.TotalPortfolioValue)
    sh = int(tpv * ar / rps)
    if sh <= 0:
        return None, "size"
    mn = tpv * self.max_position_notional_pct
    if cc * sh > mn:
        sh = int(mn / cc)
    if sh <= 0:
        return None, "size"
    adv = avol * cc
    if adv > 0 and sh * cc / adv > self.max_adv_pct:
        return None, "capacity"
    return (symbol, sh, cc, score, av), "ok"


def _wp_entries(self, cands, breadth, at):
    """v1 and v3: add early candidates, then order every candidate by MPV per unit of heat (CYP's order breaks ties;
    a candidate without a row gets 0, the value of not acting). CYP's slot, sector, heat and gross loop then runs
    unchanged on this order."""
    if self._wp_mode == "cyp":
        return
    d, di = self._wp_today()
    tpv = float(self.Portfolio.TotalPortfolioValue)
    if tpv <= 0:
        return
    hold = self._wp_holdings(di)
    rp, miss = self._wp_rp(hold)
    self._wp_n["entry_days"] += 1
    self._wp_n["holdings_without_scenarios"] += miss
    have = set(c[0] for c in cands)
    if d in self._wp_early:
        by_sid = {str(s.ID): s for s in self.equity_symbols}
        for sid in self._wp_early[d]:
            self._wp_n["early_listed"] += 1
            sym = by_sid.get(sid)
            if sym is None:
                self._wp_n["early_not_in_universe"] += 1
                continue
            if sym in have or sym.Value in at or sym in self.pending_exits or sym in self._reconciliation_blocked_symbols:
                self._wp_n["early_skipped_active"] += 1
                continue
            ld = self._losing_exit_dates.get(sym.Value)
            if ld and (self.Time - ld).days < self.cooldown_days:
                self._wp_n["early_cooldown"] += 1
                continue
            r, why = self._wp_early_candidate(sym, breadth)
            if r is None:
                self._wp_n["early_fail_" + why] += 1
                continue
            row = self._wp_E.get((d, sid))
            if row is None:
                self._wp_n["early_no_row"] += 1
                continue
            st = row[1]
            w = r[1] * r[2] / tpv
            mpv = _wp_mpv(w, st[0], st[1], self._wp_scen(sid, di), rp)
            if not (mpv > WP_SLOT_VALUE):
                self._wp_n["early_mpv_not_above_slot"] += 1
                self._wp_logline(d + "|EARLY_REJECT|" + sid + "|mpv=" + format(mpv, ".6f"))
                continue
            cands.append(r)
            have.add(sym)
            self._wp_n["early_added"] += 1
    if not cands:
        return
    vals = []
    for k, c in enumerate(cands):
        sym, sh, cc, score, av = c
        sid = str(sym.ID)
        row = self._wp_E.get((d, sid))
        heat = sh * self.k_atr_stop * float(av) / tpv
        if row is None or heat <= 0:
            self._wp_n["cand_no_row"] += 1
            vals.append((0.0, -k, None, None, None))
            continue
        st = row[1]
        w = sh * cc / tpv
        mpv, alone, shared = _wp_mpv_parts(w, st[0], st[1], self._wp_scen(sid, di), rp)
        self._wp_n["cand_with_row"] += 1
        vals.append((mpv / heat, -k, mpv, alone, shared))
    order = sorted(range(len(cands)), key=lambda k: (vals[k][0], vals[k][1]), reverse=True)
    if order != list(range(len(cands))):
        self._wp_n["rank_changed_days"] += 1
    new = [cands[k] for k in order]
    log_today = order != list(range(len(cands))) or any(
        (d, str(c[0].ID)) in self._wp_E and self._wp_E[(d, str(c[0].ID))][0] == 1 for c in cands)
    for pos, k in enumerate(order if log_today else []):
        sym = cands[k][0]
        early = 1 if (d, str(sym.ID)) in self._wp_E and self._wp_E[(d, str(sym.ID))][0] == 1 else 0
        mv = vals[k][2]
        self._wp_logline(d + "|RANK|" + str(sym.ID) + "|cyp_pos=" + str(k) + "|wp_pos=" + str(pos) + "|early=" + str(early)
                         + "|mpv=" + ("none" if mv is None else format(mv, ".6f")) + "|per_heat=" + format(vals[k][0], ".5f")
                         + "|standalone=" + ("none" if mv is None else format(vals[k][3], ".6f"))
                         + "|shared=" + ("none" if mv is None else format(vals[k][4], ".6f")))
    cands[:] = new
    self._wp_rank_pos = {c[0]: pos for pos, c in enumerate(new)}


def _wp_exec_key(self, kv):
    """sort key (descending) of the queued entries at execution: CYP's score, or the WuPhase order"""
    if self._wp_mode == "cyp":
        return kv[1][2]
    return -self._wp_rank_pos.get(kv[0], 10 ** 6)


def _wp_hold_row(self, sid, di):
    rows = self._wp_H.get(sid)
    if not rows or di is None:
        return None
    best = None
    for r in rows:
        if r[0] <= di:
            best = r
        else:
            break
    if best is None or di - best[0] > WP_STALE_SESSIONS:
        return None
    return best


def _wp_exits(self):
    """v3: after CYP's stop and continuation checks. Every held position is evaluated each session (counts reported in
    v1 and v3); v3 queues a WP_EXIT only when the row is fresh, the position is 60 days old or more, and exiting improves
    both MPV (log growth) and expected wealth, with at least WP_Q_AGREE of the parameter draws agreeing."""
    if self._wp_mode == "cyp":
        return
    d, di = self._wp_today()
    tpv = float(self.Portfolio.TotalPortfolioValue)
    if tpv <= 0:
        return
    hold = self._wp_holdings(di)
    for symbol in list(self.position_entry_prices.keys()):
        if symbol in self.pending_exits or not self._held(symbol):
            continue
        self._wp_n["position_days"] += 1
        ed = self.position_entry_dates.get(symbol)
        if ed is None or (self.Time - ed).days < WP_MIN_DAYS_EXIT:
            self._wp_n["position_days_young"] += 1
            continue
        sid = str(symbol.ID)
        row = self._wp_hold_row(sid, di)
        if row is None:
            self._wp_n["stale_no_fresh_row"] += 1
            continue
        v = self._inputs(symbol)
        if not v or not v["atr"] or v["atr"] <= 0:
            self._wp_n["stale_no_inputs"] += 1
            continue
        cc, av = float(v["close"]), float(v["atr"])
        if row[2] > 0 and abs(cc - row[1]) / row[2] > WP_STALE_ATR:
            self._wp_n["stale_moved"] += 1
            continue
        stop = float(self.position_stop_prices.get(symbol, 0.0))
        g = min((cc - stop) / av, WP_GRID[-1])        # today's ratchet (after this hook) caps the distance at 4 ATR
        if g < WP_GRID[0] - WP_GRID_TOL or g > WP_GRID[-1] + WP_GRID_TOL:
            self._wp_n["stale_outside_grid"] += 1
            continue
        gi = int(np.argmin([abs(g - x) for x in WP_GRID]))
        mu, m2, fpos = float(row[3][gi][0]), float(row[3][gi][1]), float(row[3][gi][2])
        x = self._wp_scen(sid, di)
        if x is None:
            self._wp_n["stale_no_scenarios"] += 1
            continue
        self._wp_n["position_days_fresh"] += 1
        rest = [h for h in hold if h[0] != sid]
        rp, _ = self._wp_rp(rest)
        w = float(self.Portfolio[symbol].HoldingsValue) / tpv
        mpv_hold, alone, shared = _wp_mpv_parts(w, mu, m2, x, rp)
        want = mpv_hold < 0 and mu < 0 and fpos <= 1.0 - WP_Q_AGREE
        if want:
            self._wp_n["exit_signals"] += 1
            self._wp_logline(d + "|EXIT_SIGNAL|" + sid + "|mode=" + self._wp_mode + "|g=" + format(g, ".2f") + "|mpv_hold=" +
                             format(mpv_hold, ".6f") + "|standalone=" + format(alone, ".6f") + "|shared=" + format(shared, ".6f")
                             + "|mu=" + format(mu, ".5f") + "|fpos=" + format(fpos, ".3f"))
            if self._wp_mode == "v3":
                self.pending_exits[symbol] = "WP_EXIT"
                self._wp_n["exits_queued"] += 1


def _wp_logline(self, s):
    if "|EXIT_SIGNAL|" in s or self._wp_log_chars + len(s) < WP_LOG_MAX_CHARS:
        self._wp_log.append(s)
        self._wp_log_chars += len(s) + 1
    else:
        self._wp_n["log_lines_dropped"] += 1


def _wp_report(self):
    if self._wp_mode == "cyp":
        return
    for k in sorted(self._wp_n):
        self.SetRuntimeStatistic("WP " + k, str(self._wp_n[k]))
    self.Log("[WP] mode=" + self._wp_mode + " counts=" + json.dumps(dict(self._wp_n), sort_keys=True))
    if self._wp_log_key:
        key, n = self._wp_log_key, 1
        while self.ObjectStore.ContainsKey(key):          # never overwrite: a repeated run writes key_2, key_3, ...
            n += 1
            key = self._wp_log_key + "_" + str(n)
        try:
            self.ObjectStore.Save(key, chr(10).join(["counts|" + json.dumps(dict(self._wp_n), sort_keys=True)]
                                                                 + self._wp_log))
        except Exception as e:
            self.Log("[WP] decision log not saved: " + str(e))


def attach_wp_pilot(cls):
    for f in (_wp_init, _wp_today, _wp_scen, _wp_holdings, _wp_rp, _wp_early_candidate, _wp_entries, _wp_exec_key,
              _wp_hold_row, _wp_exits, _wp_logline, _wp_report):
        setattr(cls, f.__name__, f)
    return cls
