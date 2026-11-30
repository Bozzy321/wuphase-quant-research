# A2-D ledger completion (research node, exploratory). Inputs: a2d_x0..a2d_x11.py written by a2d_export.js from the BD2
# order list (project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102): closed episodes with fill-based P&L, open
# episodes, the root-level position path (net contracts after each fill group, by fill date) and end-of-run contract
# holdings. Needs wp_load.py globals (P2 Panama-adjusted closes, MULT, SIG, SD, G, FSYM).
# Measures (all P&L in USD; path marks are close to close on the Panama series, so the fill-day open-to-close piece and
# the exit-day gap are not in the path; the final value is always the exact fill-based P&L):
#  MFE = max(0, best path mark, final), MAE = min(0, worst path mark, final), giveback = MFE - final,
#  capture = final / MFE (MFE > 0), entry risk R$ = entry contracts x multiplier x EWMA daily price sigma at the decision
#  date (one daily sigma of the entry position), P&L per R$.
#  SB-008 state at entry (decision date, point in time): slow S = sign(sum r over 250 sessions), fast F = sign(sum r 20).
#  Open episodes valued independently: fill cash flows minus fees plus held contracts at the last QC daily close of each
#  held contract on or before 2026-10-31 (contract-level history), compared with the residual method.
import json, math
G = {t: g for g, L_ in GROUPS.items() for t in L_}   # restore market-to-class map (an earlier study reused the name)
T_ALL = ""
for k in range(12):
    exec(open(f"a2d_x{k}.py").read()); T_ALL += T
def _ck(s):
    h = 0
    for i, ch in enumerate(s): h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
    return h
X = json.loads(T_ALL); CK = _ck(json.dumps(X, separators=(",", ":")))
D = lambda s: pd.Timestamp(s[:4] + "-" + s[4:6] + "-" + s[6:8]) if s else pd.NaT
def parse_ep(txt, is_open):
    rows = []
    for row in txt.split(";"):
        a = row.split(",")
        rows.append(dict(tk=a[0], d0=D(a[1]), f0=D(a[2]), d1=D(a[3]), f1=D(a[4]), s=int(a[5]), val=float(a[6]), fee=float(a[7]),
                         n=int(a[8]), maxq=float(a[9]), q0=float(a[10]), open=is_open))
    return rows
EP = pd.DataFrame(parse_ep(X["EP"], False) + parse_ep(X["OP"], True))
PATH = pd.DataFrame([r.split(",") for r in X["PATH"].split(";")], columns=["tk", "d", "pos"])
PATH["d"] = PATH.d.map(D); PATH["pos"] = PATH.pos.astype(float)
HELD = [r.split(",") for r in X["HELD"].split(";")]
# ---- open episode valuation from QC contract history
END = pd.Timestamp("2026-10-31"); mtm = {}; used = []
for sym, sid, q in HELD:
    tk = next(t for t in ["NKD", "RTY", "6E", "6J", "6B", "6A", "ES", "NQ", "ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"] if sym.startswith(t))
    s_ = Symbol(SecurityIdentifier.parse(sid), sym)
    h = qb.history(s_, datetime(2026, 9, 1), datetime(2026, 11, 2), Resolution.DAILY)
    c = h.reset_index().set_index("time")["close"].astype(float); c.index = pd.to_datetime(c.index).normalize(); c = c.loc[:END]
    px = float(c.iloc[-1]); mtm[tk] = mtm.get(tk, 0.0) + float(q) * px * MULT[tk]; used.append((sym, float(q), str(c.index[-1].date()), px))
EP["pnl"] = np.where(EP.open, EP.val - EP.fee + EP.tk.map(mtm).fillna(0.0), EP.val)
# ---- daily position and USD marks per market
POSD, DPNL = {}, {}
for tk in P2:
    p = P2[tk]; s_ = PATH[PATH.tk == tk].groupby("d").pos.last()
    pos = s_.reindex(p.index.union(s_.index)).ffill().reindex(p.index).fillna(0.0)
    POSD[tk] = pos; DPNL[tk] = pos.shift(1) * p.diff() * MULT[tk]
LASTD = max(P2[t].index[-1] for t in P2)
out = [f"episodes closed {(~EP.open).sum()} open {EP.open.sum()} | input checksum {CK} | path rows {len(PATH)}",
       f"closed P&L {EP[~EP.open].pnl.sum():,.0f}; open episodes marked independently {EP[EP.open].pnl.sum():,.0f}; total {EP.pnl.sum():,.0f}"
       f" vs final equity minus capital 5,628,780 (residual method gave open = 2,198,989); difference {EP.pnl.sum() - 5628780:,.0f}",
       "open marks used (contract, qty, date, close): " + "; ".join(f"{a} {b:+.0f} {c} {d:.6g}" for a, b, c, d in used)]
# ---- per episode excursions, risk, state
rec = []
for i, e in EP.iterrows():
    tk = e.tk; dp = DPNL[tk]; end = e.f1 if not e.open else LASTD + pd.Timedelta(days=1)
    seg = dp[(dp.index > e.f0) & (dp.index < end)].fillna(0.0); path = seg.cumsum()
    best = max(0.0, path.max() if len(path) else 0.0, e.pnl); worst = min(0.0, path.min() if len(path) else 0.0, e.pnl)
    sd = SD[tk].asof(e.d0); R = e.q0 * MULT[tk] * sd if sd == sd else np.nan
    r = SIG[tk][0].dropna(); rr = r.loc[:e.d0]
    S = np.sign(rr.iloc[-250:].sum()) if len(rr) >= 250 else 0.0; F = np.sign(rr.iloc[-20:].sum()) if len(rr) >= 20 else 0.0
    rx = r.loc[:e.f1] if not e.open else r
    Sx = np.sign(rx.iloc[-250:].sum()) if len(rx) >= 250 else 0.0
    post = r.loc[e.f1:].iloc[1:61] if not e.open else r.iloc[0:0]
    rec.append(dict(MFE=best, MAE=worst, give=best - e.pnl, R=R, S=S, F=F, Sx=Sx, pathlast=path.iloc[-1] if len(path) else 0.0,
                    post60=e.s * post.sum() / math.sqrt(60) if len(post) == 60 else np.nan, nd=len(seg)))
EP = pd.concat([EP, pd.DataFrame(rec, index=EP.index)], axis=1)
EP["cls"] = EP.tk.map(G); EP["per"] = np.where(EP.d0 >= "2023-01-01", "23-26", "10-22"); EP["side"] = np.where(EP.s > 0, "long", "short")
EP["pR"] = EP.pnl / EP.R; EP["mfeR"] = EP.MFE / EP.R; EP["maeR"] = EP.MAE / EP.R
EP["state"] = np.select([(EP.S > 0) & (EP.F > 0), (EP.S < 0) & (EP.F < 0), (EP.S < 0) & (EP.F > 0), (EP.S > 0) & (EP.F < 0)],
                        ["bull aligned", "bear aligned", "fast-up in slow-down", "fast-down in slow-up"], "none")
c_ = EP[~EP.open]
out.append(f"path vs fill check (closed): corr of last path mark and fill P&L {np.corrcoef(c_.pathlast, c_.pnl)[0, 1]:.3f}; sum fill {c_.pnl.sum():,.0f} vs sum path {c_.pathlast.sum():,.0f}")
def agg(x):
    w = x[x.MFE > 0]
    return (f"n {len(x):4d} | P&L {x.pnl.sum() / 1e3:+9,.0f}k | mean P&L/R {x.pR.mean():+6.2f} (median {x.pR.median():+5.2f}) | win {(x.pnl > 0).mean():.0%}"
            f" | MFE/R {x.mfeR.mean():5.1f} MAE/R {x.maeR.mean():+5.1f} | giveback {x.give.sum() / 1e3:,.0f}k | capture (sum P&L / sum MFE) {x.pnl.sum() / w.MFE.sum():+.2f}")
out.append("== all episodes (closed + open marked), by period and side ==")
for per in ("10-22", "23-26"):
    for sd_ in ("long", "short"):
        out.append(f"{per} {sd_:5s} " + agg(EP[(EP.per == per) & (EP.side == sd_)]))
out.append("== open episodes only ==")
for _, e in EP[EP.open].iterrows():
    out.append(f"  {e.tk:3s} {e.side:5s} from {e.d0.date()} P&L {e.pnl / 1e3:+7,.0f}k MFE {e.MFE / 1e3:7,.0f}k giveback {e.give / 1e3:6,.0f}k P&L/R {e.pR:+6.1f} state {e.state}")
out.append("== by SB-008 state at entry, side and period (P&L k, n, mean P&L/R, win share) ==")
for st in ("bull aligned", "bear aligned", "fast-up in slow-down", "fast-down in slow-up"):
    cells = []
    for per in ("10-22", "23-26"):
        for sd_ in ("long", "short"):
            x = EP[(EP.state == st) & (EP.per == per) & (EP.side == sd_)]
            cells.append(f"{per} {sd_} {x.pnl.sum() / 1e3:+,.0f}k n{len(x)} {x.pR.mean():+.1f}R {(x.pnl > 0).mean():.0%}")
    out.append(f"{st:21s} " + " | ".join(cells))
out.append("== by class, side and period (P&L k / mean P&L per R / n) ==")
for c in GROUPS:
    out.append(f"{c:7s} " + " | ".join(f"{per} {sd_} {EP[(EP.cls == c) & (EP.per == per) & (EP.side == sd_)].pnl.sum() / 1e3:+,.0f}k "
               f"{EP[(EP.cls == c) & (EP.per == per) & (EP.side == sd_)].pR.mean():+.1f}R n{len(EP[(EP.cls == c) & (EP.per == per) & (EP.side == sd_)])}"
               for per in ("10-22", "23-26") for sd_ in ("long", "short")))
A2D_OUT = "\n".join(out)
print(A2D_OUT)
