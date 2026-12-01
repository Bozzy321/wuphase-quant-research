# MOVES-001 real data (definitions.md at 35987f7). Research node, QC data only. Needs wp_io.py (save) and m_core.py.
# Loads the 20 markets (Panama OHLC depth 0; RAW depth 0 and 1 closes and volume; OpenInterest depth 0 and 1), builds
# states, episodes and outcomes with m_core, and keeps MDAT / MPRE / MREC in the kernel for m_boot.py and m_a2d.py.
# QC returns no contract expiry for continuous series (probe o_mdiag: expiry level 1899-12-30), so the spread is not
# annualised (definitions fallback). Open interest is lagged one session (publication timing unknown: conservative).
from AlgorithmImports import *
import numpy as np, pandas as pd, math, time as _t
exec(open("m_core.py").read(), globals())
if "qb" not in globals():
    qb = QuantBook()
_LTD = DataMappingMode.LAST_TRADING_DAY


def _hist(s, norm, dep):
    h = qb.history(s, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY, data_mapping_mode=_LTD,
                   data_normalization_mode=norm, contract_depth_offset=dep).reset_index()
    h["d"] = pd.to_datetime(h["time"]).dt.normalize()
    cols = [c for c in ("open", "high", "low", "close", "volume") if c in h.columns]
    return h.groupby("d")[cols].last().astype(float)


def mload(tk):
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=_LTD, contract_depth_offset=0)
    s = f.symbol; tick = float(qb.securities[s].symbol_properties.minimum_price_variation)
    P = _hist(s, DataNormalizationMode.BACKWARDS_PANAMA_CANAL, 0)
    R0 = _hist(s, DataNormalizationMode.RAW, 0); R1 = _hist(s, DataNormalizationMode.RAW, 1)
    df = P[["open", "high", "low", "close"]].dropna()
    v0 = R0["volume"].reindex(df.index) if "volume" in R0 else pd.Series(np.nan, index=df.index)
    v1 = R1["volume"].reindex(df.index).fillna(0.0) if "volume" in R1 else 0.0
    df["vol"] = v0 + v1
    ois = []
    for dep in (0, 1):
        try:
            x = qb.history(OpenInterest, s, datetime(2008, 1, 1), datetime(2026, 11, 1), Resolution.DAILY, data_mapping_mode=_LTD,
                           data_normalization_mode=DataNormalizationMode.RAW, contract_depth_offset=dep).reset_index()
            x["d"] = pd.to_datetime(x["time"]).dt.normalize()
            ois.append(x.groupby("d")["openinterest"].last().astype(float))
        except Exception:
            ois.append(None)
    if ois[0] is not None:
        o0 = ois[0].reindex(df.index.union(ois[0].index)).ffill().reindex(df.index)
        o1 = ois[1].reindex(df.index.union(ois[1].index)).ffill().reindex(df.index).fillna(0.0) if ois[1] is not None else 0.0
        df["oi"] = (o0 + o1).shift(1)
    else:
        df["oi"] = np.nan
    c0 = R0["close"].reindex(df.index); c1 = R1["close"].reindex(df.index)
    df["spr"] = np.log(c0 / c1)
    df["roll"] = ((c0.diff() - df["close"].diff()).abs() > 0.5 * tick).fillna(False)
    return dict(df=df, tick=tick, mult=float(qb.securities[s].symbol_properties.contract_multiplier))


_t0 = _t.time()
MDAT = globals().get("MDAT", {})
for _tk in MMK:
    if _tk not in MDAT:
        MDAT[_tk] = mload(_tk)
_tl = _t.time() - _t0
MPRE = {tk: prep(tk, d["df"], d["tick"], d["mult"]) for tk, d in MDAT.items()}
MCR = cross(MPRE)
MREC = collect(MPRE)
MSUM = summarise(MREC, MPRE, ci=True)
o = [f"MOVES-001 real data. loaded {len(MDAT)} markets in {_tl:.0f}s. Units: PS/PA percentage points, F vol units; [month-block 95%]; * excludes 0."]
o.append("data: " + " ".join(f"{tk}:{d['df'].index[0].date()}/{len(d['df'])}/v{int(MPRE[tk]['avail']['vol'])}o{int(MPRE[tk]['avail']['oi'])}s{int(MPRE[tk]['avail']['spr'])}/rolls{int(d['df'].roll.sum())}" for tk, d in MDAT.items()))
for s in STATES:
    on = sum(int((MPRE[t]["st"][s] & MPRE[t]["valid"]).sum()) for t in MPRE); tot = sum(int(MPRE[t]["valid"].sum()) for t in MPRE)
    o.append(f"state {s}: ON market-days {on} ({on / tot:.1%} of valid)")
mc = pd.Series(MCR["mc"], index=MCR["UD"])
o.append("mean pairwise 60d correlation by period: " + " ".join(f"{p} {mc[(per_of(mc.index) == p)].mean():+.3f}" for p in PERS) + f"; CORRHI share by period " + " ".join(f"{p} {MCR['hi'][per_of(MCR['UD']) == p].mean():.0%}" for p in PERS))
for r in MSUM.itertuples():
    k = 100 if r.out in ("PS", "PA") else 1
    star = "*" if (r.lo > 0 or r.hi < 0) else ""
    usd = ""
    if r.out == "F20":
        usd = f" usd/day {r.ev * 1000:+,.0f} usd/yr {r.ev / 20 * r.peryr * 1000:+,.0f}"
    o.append(f"{r.state:6s} {r.cell:6s} {r.out:3s} n{r.n:6d} ev {r.ev * k:+.3f} [{r.lo * k:+.3f},{r.hi * k:+.3f}]{star} ctl {r.ctl * k:+.3f}{usd}")
# direction-only reading for directional states: ON days, outcome in D minus outcome in T12 (no control)
for s in sorted(DIRECTIONAL):
    a = []; agree = []
    for t, P in MPRE.items():
        dr = {"PROPC": P["dPROPC"], "PROPX": P["dPROPX"], "TSCHG": P["dTS"]}[s]
        on = P["st"][s] & P["valid"] & (dr != 0)
        for i in np.flatnonzero(on):
            a.append(P["F"][(20, int(dr[i]))][i] - P["F"][(20, int(P["T12"][i]))][i]); agree.append(dr[i] == P["T12"][i])
    a = np.array(a, float)
    o.append(f"direction reading {s}: share D equal to T12 {np.mean(agree):.0%}; F20 in D minus F20 in T12 on ON days {np.nanmean(a):+.3f}")
MV1_OUT = "\n".join(o)
save("o_mv1" + globals().get("MSUF", ""), MV1_OUT)
# ---- episodes and CTA proxy
E = ep_table(MPRE)
o = [f"MOVES-001 episodes (starts 2010-01 to 2026-07, full 60-session window). total {len(E)}; per market-year {len(E) / (sum(((MPRE[t]['dates'] >= MD0) & (MPRE[t]['dates'] <= MD1)).sum() for t in MPRE) / 252):.2f}"]
yrsP = {"10-16": 7.0, "17-22": 6.0, "23-26": 3.6}
for p in PERS:
    x = E[E.per == p]
    o.append(f"  {p}: n {len(x)} ({len(x) / yrsP[p]:.1f}/yr) abrupt {int((x.typ == 'abrupt').sum())} mixed {int((x.typ == 'mixed').sum())} gradual {int((x.typ == 'gradual').sum())}; long {int((x.d > 0).sum())} short {int((x.d < 0).sum())}; J3 median {x.J3.median():.3f}; first-5 share {x.f5.mean():.3f}; jump start {x.jump10.mean():.0%}")
o.append(f"  all: abrupt {int((E.typ == 'abrupt').sum())} mixed {int((E.typ == 'mixed').sum())} gradual {int((E.typ == 'gradual').sum())}; J3 median {E.J3.median():.3f}; first-5 share {E.f5.mean():.3f}; jump start {E.jump10.mean():.0%}; mean move {E.M.mean():.2f}")
for c in MGRP:
    x = E[E.tk.isin(MGRP[c])]
    o.append(f"  {c}: n {len(x)} abrupt {int((x.typ == 'abrupt').sum())} mixed {int((x.typ == 'mixed').sum())} gradual {int((x.typ == 'gradual').sum())} long {int((x.d > 0).sum())} short {int((x.d < 0).sum())}")
for typ in ("abrupt", "mixed", "gradual"):
    for d in (1, -1):
        x = E[(E.typ == typ) & (E.d == d)]
        o.append(f"  {typ} {'long' if d > 0 else 'short'}: n {len(x)} by period " + "/".join(str(int((x.per == p).sum())) for p in PERS))
CT, Bk, Bo, SC = cta_by_type(MPRE)
o.append(f"CTA proxy (mechanical A2-D blend, constant risk, costs 1.5 ticks + fee, rolls not charged); USD per vol unit {SC:,.0f} (book daily sd USD 6,325)")
yrs = 16.83
o.append(f"  book P&L a year USD {Bk.sum() / yrs * SC:+,.0f}; ordinary days {Bo.sum() / yrs * SC:+,.0f}; inside episode spans {(Bk.sum() - Bo.sum()) / yrs * SC:+,.0f}; Sharpe {Bk.mean() / Bk.std() * math.sqrt(252):.2f}")
for p in PERS:
    m = per_of(Bk.index) == p; ny = m.sum() / 252
    o.append(f"  {p}: book {Bk[m].sum() / ny * SC:+,.0f}/yr ordinary {Bo[m].sum() / ny * SC:+,.0f}/yr spans {(Bk[m].sum() - Bo[m].sum()) / ny * SC:+,.0f}/yr")
for typ in ("abrupt", "mixed", "gradual"):
    for p in ("all",) + PERS:
        x = CT[(CT.typ == typ) & ((CT.per == p) if p != "all" else True)]
        if len(x) == 0:
            continue
        o.append(f"  {typ:7s} {p:5s} n {len(x):3d} aligned at start {x.al.mean():.0%} (mean F in move direction {x.fb.mean():+.2f}) | P&L vol units per episode: pre20 {x.pre.mean():+.2f} first5 {x.first5.mean():+.2f} dev60 {x.dev.mean():+.2f} span {x.span.mean():+.2f}"
                 f" | span USD total {x.span.sum() * SC / 1e3:+,.0f}k; capture dev60 / move {x.dev.sum() / x.M.sum():+.2f}")
# start type rates on ON days vs OFF days (descriptive, no controls)
o.append("start-type rates within 20 sessions, ON vs OFF valid days (position direction), descriptive:")
for s in STATES:
    acc = {k: [0, 0, 0, 0] for k in ("abrupt", "gradual")}
    for t, P in MPRE.items():
        n = P["n"]; EPp = P["EP"]
        if s in DIRECTIONAL:
            dr = {"PROPC": P["dPROPC"], "PROPX": P["dPROPX"], "TSCHG": P["dTS"]}[s]
        else:
            dr = P["T12"]
        for typ in acc:
            stt = {1: np.zeros(n), -1: np.zeros(n)}
            for e in EPp[EPp.typ == typ].itertuples() if len(EPp) else []:
                stt[e.d][e.ts] = 1
            fw = {d: pd.Series(stt[d][::-1]).rolling(20, min_periods=1).max().values[::-1] for d in (1, -1)}
            ok = P["valid"] & (np.arange(n) + 79 < n)
            on = P["st"][s] & ok & (dr != 0); off = (~P["st"][s]) & ok
            for i in np.flatnonzero(on):
                acc[typ][0] += fw[int(dr[i])][i]; acc[typ][1] += 1
            for d in (1, -1):
                m_ = off & (P["T12"] == d)
                acc[typ][2] += fw[d][m_].sum(); acc[typ][3] += m_.sum()
    o.append(f"  {s:6s} " + " ".join(f"{typ} ON {a[0] / max(a[1], 1):.2%} OFF {a[2] / max(a[3], 1):.2%}" for typ, a in acc.items()))
MV2_OUT = "\n".join(o)
save("o_mv2" + globals().get("MSUF", ""), MV2_OUT)
print(MV1_OUT[:1500]); print(MV2_OUT[:1500])
