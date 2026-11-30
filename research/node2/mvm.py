# Mandate 2026-11-30e section 3: bottom-up comparison of the USD 1M monthly strategy (CE-002 CAP M1 at 1M = CE-M1-R0,
# project 40220870 backtest 522d33a0e8bfdc14297edefce91b834a) with A2-D (BD2, USD 10M, project 40112505 backtest
# 76eab85bc8554c0d0298fba1cfc7f102) and the multi-speed BASE at 1M (CE-002 CAP BASE, 97c1268539613ba54c747b34418e5672).
# Research node, QC data only, read-only use of existing backtests, exploratory (inspected data).
# Orders are read inside the kernel (rr_orders.py). Episode logic = SB-009 ledger.js / a2d_export.js unchanged (fills
# grouped by market and submission time, roll legs net; episode = flat to flat or sign flip, flip fill split pro rata;
# P&L = fill cash flows minus fees; open episodes valued with the held contracts at their own last QC close). Micro
# contracts are mapped to their parent market; positions in parent-equivalent contracts (micro qty x micro multiplier /
# parent multiplier); cash flows use each contract's own multiplier.
# Fixed definitions (stated before running, round numbers, no search):
#  R = entry contracts (parent equivalent) x parent multiplier x EWMA daily price sigma at the decision date.
#  Why we traded, point in time at the decision date: S = sign(sum r over 250 sessions), F = sign(sum r over 20), relative
#  to the episode direction s: established (S = s, F = s), emerging (S != s, F = s), correction (S = s, F != s), counter
#  (S != s, F != s); horizon agreement = number of TS20, TS60, TS130, TS260 signs equal to s (0..4).
#  Repeated attempt = same market and direction re-entered within 28 calendar days of a losing episode's exit.
#  MFE/MAE/giveback from close-to-close marks of the actual position path on QC's Panama series (final value = fills).
#  Opportunity windows (independent of every strategy; future data, attribution only): per market, 120-session windows
#  every 20 sessions in 2010-06-01..2026-10-30, qualifying when |sum r| / sqrt(120) >= 2; same-direction overlaps merged;
#  an opposite-direction window that overlaps an earlier window starts after the earlier one ends (no day counted twice).
#  Directional alignment = share of window days positioned in the move's direction (held at the previous close).
#  Size-weighted capture = strategy USD marks inside the windows / (move in vol units x the strategy's average dollar risk
#  per held market-day, |position| x multiplier x sigma), i.e. the share of the move a constant-risk position at the
#  strategy's own average risk would have earned.
import math
exec(open("rr_orders.py").read())
ROOTS = ["NKD", "RTY", "6E", "6J", "6B", "6A", "ES", "NQ", "ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
G = {t: g for g, L_ in GROUPS.items() for t in L_}
PAR = {"MES": "ES", "MNQ": "NQ", "M2K": "RTY", "M6E": "6E", "MJY": "6J", "M6B": "6B", "M6A": "6A", "MGC": "GC", "SIL": "SI", "MCL": "CL"}
MM = {"MES": 5, "MNQ": 2, "M2K": 5, "M6E": 12500, "MJY": 1250000, "M6B": 6250, "M6A": 10000, "MGC": 10, "SIL": 1000, "MCL": 100}
RT = list(PAR) + ROOTS
def own(v):
    for r in RT:
        if v.startswith(r): return r
    return None
STRATS = {"A2D": (40112505, "76eab85bc8554c0d0298fba1cfc7f102", 42447, 10_000_000),
          "M1": (40220870, "522d33a0e8bfdc14297edefce91b834a", 3936, 1_000_000),
          "BASE": (40220870, "97c1268539613ba54c747b34418e5672", 22360, 1_000_000)}
EXTRA = globals().get("MVM_EXTRA", {})          # coordinator may add e.g. {"M1R1": (pid, bid, orders, capital)}
STRATS.update(EXTRA)
END = pd.Timestamp("2026-10-30"); LASTD = max(P2[t].index[-1] for t in P2)
def ledger(key):
    pid, bid, tot, cap = STRATS[key]
    O = load_orders(key, pid, bid, tot).copy()
    O["own"] = O.v.map(own); O["tk"] = O.own.map(lambda r: PAR.get(r, r))
    O["mo"] = O.own.map(lambda r: MM.get(r, MULT.get(r)))
    O["qe"] = O.qty * O.mo / O.tk.map(MULT); O["cashU"] = -O.qty * O.px * O.mo
    Gp = O.groupby(["tk", "submit"]).agg(q=("qe", "sum"), cash=("cashU", "sum"), fee=("fee", "sum"), f=("fd", "max"), d=("dd", "first")).reset_index()
    Gp = Gp.sort_values(["submit", "tk"])
    E, OP, PATH = [], [], []
    for tk, g in Gp.groupby("tk", sort=False):
        pos, cur = 0.0, None
        for e in g.itertuples():
            p0 = pos; p1 = p0 + e.q
            if abs(p1) < 1e-9: p1 = 0.0
            pos = p1
            if p1 != p0: PATH.append((tk, e.f, p1))
            if p0 == 0 and p1 != 0:
                cur = dict(tk=tk, d0=e.d, f0=e.f, s=int(np.sign(p1)), cash=e.cash, fee=e.fee, n=1, maxq=abs(p1), q0=abs(p1)); continue
            if cur is None: continue
            if p1 != 0 and np.sign(p1) == np.sign(p0):
                cur["cash"] += e.cash; cur["fee"] += e.fee; cur["n"] += 1; cur["maxq"] = max(cur["maxq"], abs(p1)); continue
            fr = 1.0 if p1 == 0 else abs(p0) / abs(e.q)
            cur["cash"] += e.cash * fr; cur["fee"] += e.fee * fr; cur["d1"] = e.d; cur["f1"] = e.f; E.append(cur)
            cur = dict(tk=tk, d0=e.d, f0=e.f, s=int(np.sign(p1)), cash=e.cash * (1 - fr), fee=e.fee * (1 - fr), n=1, maxq=abs(p1), q0=abs(p1)) if p1 != 0 else None
        if cur is not None: OP.append(cur)
    hold = O.groupby("sid").agg(q=("qty", "sum"), sym=("sym", "first"), tk=("tk", "first"), mo=("mo", "first"))
    hold = hold[hold.q.abs() > 1e-9]
    mtm = {}
    for sid, h in hold.iterrows():
        x = qb.history(h.sym, datetime(2026, 9, 1), datetime(2026, 11, 2), Resolution.DAILY).reset_index()
        x["d"] = pd.to_datetime(x["time"]).dt.normalize(); c = x.groupby("d").close.last().loc[:END]
        mtm[h.tk] = mtm.get(h.tk, 0.0) + h.q * float(c.iloc[-1]) * h.mo
    EP = pd.DataFrame([dict(e, open=False) for e in E] + [dict(e, open=True, d1=pd.NaT, f1=pd.NaT) for e in OP])
    EP["pnl"] = np.where(EP.open, EP.cash - EP.fee + EP.tk.map(mtm).fillna(0.0), EP.cash - EP.fee)
    P = pd.DataFrame(PATH, columns=["tk", "d", "pos"])
    POSD, DPNL = {}, {}
    for tk in P2:
        p = P2[tk]; s_ = P[P.tk == tk].groupby("d").pos.last()
        pos = s_.reindex(p.index.union(s_.index)).ffill().reindex(p.index).fillna(0.0)
        POSD[tk] = pos; DPNL[tk] = (pos.shift(1) * p.diff() * MULT[tk]).fillna(0.0)
    rec = []
    for i, e in EP.iterrows():
        tk = e.tk; dp = DPNL[tk]; end = e.f1 if not e.open else LASTD + pd.Timedelta(days=1)
        seg = dp[(dp.index > e.f0) & (dp.index < end)]; path = seg.cumsum()
        best = max(0.0, path.max() if len(path) else 0.0, e.pnl); worst = min(0.0, path.min() if len(path) else 0.0, e.pnl)
        sd = SD[tk].asof(e.d0); R = e.q0 * MULT[tk] * sd if sd == sd else np.nan
        r = SIG[tk][0].dropna(); rr = r.loc[:e.d0]
        S = np.sign(rr.iloc[-250:].sum()) if len(rr) >= 250 else 0.0; F = np.sign(rr.iloc[-20:].sum()) if len(rr) >= 20 else 0.0
        hz = sum(1 for h in ("TS20", "TS60", "TS130", "TS260") if SIG[tk][1][h].asof(e.d0) == e.s)
        rec.append(dict(MFE=best, MAE=worst, give=best - e.pnl, R=R, S=S, F=F, hz=hz, pathlast=path.iloc[-1] if len(path) else 0.0))
    EP = pd.concat([EP, pd.DataFrame(rec, index=EP.index)], axis=1)
    EP["cls"] = EP.tk.map(G); EP["per"] = np.where(EP.d0 >= "2023-01-01", "23-26", "10-22"); EP["side"] = np.where(EP.s > 0, "long", "short")
    EP["pR"] = EP.pnl / EP.R
    EP["state"] = np.select([(EP.S == EP.s) & (EP.F == EP.s), (EP.S != EP.s) & (EP.F == EP.s), (EP.S == EP.s) & (EP.F != EP.s)],
                            ["established", "emerging", "correction"], "counter")
    EP = EP.sort_values(["tk", "d0"]).reset_index(drop=True)
    EP["rep"] = False
    for tk, g in EP.groupby("tk"):
        last = {}
        for i, e in g.iterrows():
            p = last.get(e.s)
            if p is not None and p[1] < 0 and (e.d0 - p[0]).days <= 28: EP.at[i, "rep"] = True
            if not e.open: last[e.s] = (e.f1, e.pnl)
    hdays = sum(((POSD[t].shift(1).fillna(0.0) != 0)).sum() for t in P2)
    risk = sum((POSD[t].shift(1).abs() * MULT[t] * SD[t].shift(1)).fillna(0.0).sum() for t in P2) / max(hdays, 1)
    fin = O.fee.sum()
    return dict(EP=EP, POSD=POSD, DPNL=DPNL, risk=risk, cap=cap, fees=fin, n_orders=len(O), miss=O.attrs.get("missing_pages"))
LED = globals().get("LED", {})
for k in STRATS:
    if k not in LED or not LED[k].get("fee_ok"): LED[k] = ledger(k); LED[k]["fee_ok"] = LED[k]["fees"] > 0
# ---- opportunity windows (fixed rule, merged, no day counted twice)
BEG, FIN = pd.Timestamp("2010-06-01"), pd.Timestamp("2026-10-30")
OPW = []
for tk in P2:
    r = SIG[tk][0].loc[BEG:FIN].fillna(0.0); v = r.values; idx = r.index; cs = np.concatenate([[0.0], np.cumsum(v)])
    wins = []
    for i in range(0, len(v) - 120, 20):
        m = (cs[i + 120] - cs[i]) / math.sqrt(120)
        if abs(m) >= 2: wins.append([i, i + 120, int(np.sign(m))])
    merged = []
    for w in wins:
        if merged and w[0] < merged[-1][1]:
            if w[2] == merged[-1][2]: merged[-1][1] = max(merged[-1][1], w[1]); continue
            w = [merged[-1][1], w[1], w[2]]
            if w[1] - w[0] < 20: continue
        merged.append(list(w))
    for a, b, dsg in merged:
        OPW.append(dict(tk=tk, a=a, b=b, d0=idx[a], d1=idx[b - 1], dir=dsg, n=b - a, move=dsg * v[a:b].sum()))
OPW = pd.DataFrame(OPW); OPW["per"] = np.where(OPW.d0 >= "2023-01-01", "23-26", "10-22")
out = [f"opportunity windows {len(OPW)} (market-days {OPW.n.sum()}, unique by construction), move sum {OPW.move.sum():.0f} vol units; 10-22 {int((OPW.per == '10-22').sum())}, 23-26 {int((OPW.per == '23-26').sum())}"]
def opp_stats(L):
    rows = []
    for _, w in OPW.iterrows():
        r = SIG[w.tk][0].loc[BEG:FIN].fillna(0.0); idx = r.index[w.a:w.b]; rv = r.values[w.a:w.b]
        h = np.sign(L["POSD"][w.tk].reindex(r.index).ffill().fillna(0.0).shift(1).fillna(0.0).values[w.a:w.b])
        usd = L["DPNL"][w.tk].reindex(idx).fillna(0.0).sum()
        rows.append(dict(al=(h == w.dir).mean(), fl=(h == 0).mean(), op=(h == -w.dir).mean(), usd=usd, anyp=(h != 0).any(),
                         cap_r=(w.dir * rv * (h == w.dir)).sum()))
    return pd.DataFrame(rows, index=OPW.index)
for k, L in LED.items():
    EP = L["EP"]; c = EP[~EP.open]
    tot = EP.pnl.sum()
    out.append(f"== {k}: capital {L['cap']:,.0f}; orders {L['n_orders']} (missing pages {L['miss']}); fees {L['fees']:,.0f}; episodes closed {len(c)} open {EP.open.sum()};"
               f" closed P&L {c.pnl.sum():,.0f}; open marked {EP[EP.open].pnl.sum():,.0f}; total {tot:,.0f}; avg dollar risk per held market-day {L['risk']:,.0f}")
    for per in ("10-22", "23-26"):
        x = EP[EP.per == per]; yrs = 12.58 if per == "10-22" else 3.83
        w = x[x.pnl > 0]; l_ = x[x.pnl <= 0]; top = x.pnl.sort_values(ascending=False)
        out.append(f"  {per}: n {len(x)} ({len(x) / yrs:.0f}/yr) P&L {x.pnl.sum() / 1e3:+,.0f}k ({x.pnl.sum() / L['cap'] / yrs:+.2%} of capital/yr) | win {(x.pnl > 0).mean():.0%} | mean P&L/R {x.pR.mean():+.1f} median {x.pR.median():+.2f}"
                   f" | winners mean {w.pR.mean():+.1f}R losers {l_.pR.mean():+.1f}R | top 10% of episodes earn {top.head(max(1, len(x) // 10)).sum() / 1e3:+,.0f}k"
                   f" | giveback {x.give.sum() / 1e3:,.0f}k, capture {x.pnl.sum() / x.MFE.sum():+.2f}, winners' giveback/R {(w.give / w.R).mean():.1f}")
        for sd_ in ("long", "short"):
            y = x[x.side == sd_]
            out.append(f"    {sd_:5s} n {len(y)} P&L {y.pnl.sum() / 1e3:+,.0f}k mean {y.pR.mean():+.1f}R median {y.pR.median():+.2f}R win {(y.pnl > 0).mean():.0%}")
    out.append("  state at entry (n, P&L k, mean P&L/R, win), 10-22 | 23-26:")
    for st in ("established", "emerging", "correction", "counter"):
        out.append(f"    {st:11s} " + " | ".join(f"{per} n{len(z)} {z.pnl.sum() / 1e3:+,.0f}k {z.pR.mean():+.1f}R {(z.pnl > 0).mean():.0%}"
                                                for per in ("10-22", "23-26") for z in [EP[(EP.state == st) & (EP.per == per)]]))
    out.append("  horizons agreeing at entry (0-4 of TS20/60/130/260): " + " | ".join(f"{h}: n{len(z)} {z.pnl.sum() / 1e3:+,.0f}k {z.pR.mean():+.1f}R" for h in range(5) for z in [EP[EP.hz == h]]))
    rp = c[c.rep]; los = c[c.pnl < 0]
    out.append(f"  repeated same-direction attempts within 28 days of a loss: {len(rp)} ({len(rp) / max(len(c), 1):.0%} of closed), P&L {rp.pnl.sum() / 1e3:+,.0f}k, mean {rp.pR.mean():+.1f}R;"
               f" losing ones {int((rp.pnl < 0).sum())} cost {rp[rp.pnl < 0].pnl.sum() / 1e3:+,.0f}k ({rp[rp.pnl < 0].pnl.sum() / los.pnl.sum():.0%} of all closed losses)")
    os_ = opp_stats(L); L["OPP"] = os_
    for per in ("10-22", "23-26", "all"):
        m_ = OPW.per == per if per != "all" else OPW.per.notna()
        w_, o_ = OPW[m_], os_[m_]
        wd = w_.n
        cap_sw = o_.usd.sum() / (w_.move.sum() * L["risk"])
        out.append(f"  opportunities {per}: n {len(w_)} | alignment (day-weighted) aligned {(o_.al * wd).sum() / wd.sum():.0%} flat {(o_.fl * wd).sum() / wd.sum():.0%} opposite {(o_.op * wd).sum() / wd.sum():.0%}"
                   f" | windows never positioned {int((~o_.anyp).sum())} | USD inside {o_.usd.sum() / 1e3:+,.0f}k | size-weighted capture {cap_sw:+.2f}"
                   f" | directional capture (aligned move / move) {o_.cap_r.sum() / w_.move.sum():+.2f}")
    allm = sum(L["DPNL"][t].loc[BEG:FIN].sum() for t in P2)
    out.append(f"  marks inside windows {os_.usd.sum() / 1e3:+,.0f}k, outside {(allm - os_.usd.sum()) / 1e3:+,.0f}k (all marks {allm / 1e3:+,.0f}k)")
    held = pd.DataFrame({t: (L["POSD"][t].loc[BEG:FIN] != 0) for t in P2}).fillna(False)
    lng = pd.DataFrame({t: (L["POSD"][t].loc[BEG:FIN] > 0) for t in P2}).fillna(False)
    out.append(f"  participation: markets held mean {held.sum(axis=1).mean():.1f} (10-22 {held.loc[:'2022'].sum(axis=1).mean():.1f}, 23-26 {held.loc['2023':].sum(axis=1).mean():.1f});"
               f" long share of held market-days {lng.values.sum() / held.values.sum():.0%}; by class held share " +
               ", ".join(f"{g} {held[L_].values.mean():.0%}" for g, L_ in GROUPS.items()))
    out.append("  P&L by class (long / short, k): " + "; ".join(f"{g} {EP[(EP.cls == g) & (EP.s > 0)].pnl.sum() / 1e3:+,.0f}/{EP[(EP.cls == g) & (EP.s < 0)].pnl.sum() / 1e3:+,.0f}" for g in GROUPS))
    out.append("  markets ever traded: " + " ".join(f"{t}:{int((EP.tk == t).sum())}" for t in ROOTS))
# ---- joint view: windows where M1 was aligned vs A2-D
if "M1" in LED and "A2D" in LED:
    a, m = LED["A2D"]["OPP"], LED["M1"]["OPP"]
    out.append("== same windows, A2-D vs M1: share of windows with alignment >= 50%: "
               f"A2D {(a.al >= 0.5).mean():.0%}, M1 {(m.al >= 0.5).mean():.0%}; M1 never positioned {int((~m.anyp).sum())} of {len(m)}"
               f" (in markets M1 traded at some point: {int((~m.anyp & OPW.tk.isin(LED['M1']['EP'].tk.unique())).sum())})")
MVM_OUT = "\n".join(out)
print(MVM_OUT)
