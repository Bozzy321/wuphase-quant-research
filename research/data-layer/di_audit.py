# DI-001 audit (Part 1a and 1b, narrowed 2026-12-01e to defects that can change a backtest). Research node, QC data only.
# Needs wp_data.py (exec'd into globals) and qb. Markets: DI_TKS (set before exec). Only result tables leave QC.
#
# Fixed rules, stated before running:
# * Truth for any day d: the change of the contract the series is mapped to on d, measured inside that contract from its
#   own previous bar (individual QC contract bars from future_history). Mapping per mode from QC's SymbolChangedEvent
#   history for that mode.
# * stale-map day: the mapped contract has no bar of its own on d (QC fills the continuous series forward).
# * discontinuity: |series change - truth change| > 3 daily sd (sd = EWMA, alpha 1/61, of the clean series' changes,
#   lagged one day); log changes for BACKWARDS_RATIO. RAW is expected to jump at every roll and is reported separately.
# * signal disagreement: share of days 2010-2026 on which sign(p - p[252]) of a continuous series differs from the same
#   signal on the clean series (wp_data.build), and the same for the 20/60/130/260 blend sign.
# * clean series big day: |dc| / lagged sd >= 6; FX check: the next cycle contract's own change the same day in the same
#   sd units; "agree" = same sign and ratio between 0.5 and 2.
# * multiplier and tick versus exchange specification (wp_data.SPEC).
from AlgorithmImports import *
import numpy as np, pandas as pd, time as _t, gc
if "qb" not in globals():
    qb = QuantBook()
exec(open("wp_data.py").read(), globals())
MODES = ["LAST_TRADING_DAY", "OPEN_INTEREST", "FIRST_DAY_MONTH", "OPEN_INTEREST_ANNUAL"]
NORMS = ["RAW", "BACKWARDS_RATIO", "BACKWARDS_PANAMA_CANAL", "FORWARD_PANAMA_CANAL"]
NAB = {"RAW": "RAW", "BACKWARDS_RATIO": "BR", "BACKWARDS_PANAMA_CANAL": "BP", "FORWARD_PANAMA_CANAL": "FP",
       "LAST_TRADING_DAY": "LTD", "OPEN_INTEREST": "OI", "FIRST_DAY_MONTH": "FDM", "OPEN_INTEREST_ANNUAL": "OIA"}
A0, A1 = datetime(2008, 1, 1), datetime(2026, 11, 1)
DI_E = globals().get("DI_E", {})
DI_RES = globals().get("DI_RES", {})


def _sd(x):
    return np.sqrt((x ** 2).ewm(alpha=1 / 61, adjust=False).mean()).shift(1)


def _cont(sym, mode, norm):
    h = qb.history(sym, A0, A1, Resolution.DAILY, data_mapping_mode=getattr(DataMappingMode, mode),
                   data_normalization_mode=getattr(DataNormalizationMode, norm), contract_depth_offset=0).reset_index()
    h["d"] = pd.to_datetime(h["time"]).dt.normalize()
    return h.groupby("d")["close"].last().astype(float)


def _map(sym, mode, days):
    e = qb.history(SymbolChangedEvent, sym, datetime(2007, 1, 1), A1, Resolution.DAILY,
                   data_mapping_mode=getattr(DataMappingMode, mode)).reset_index()
    t = pd.to_datetime(e["time"]).dt.normalize().values
    new = [pd.Timestamp(SecurityIdentifier.parse(str(s)).date).normalize() for s in e["newsymbol"]]
    old0 = pd.Timestamp(SecurityIdentifier.parse(str(e["oldsymbol"].iloc[0])).date).normalize()
    s = pd.Series(new, index=pd.DatetimeIndex(t))
    s = s[~s.index.duplicated(keep="last")]
    m = s.reindex(s.index.union(days)).ffill().reindex(days)
    return m.fillna(old0), len(s[(s.index >= "2010-01-01")])


def audit(tk):
    t0 = _t.time(); o = []
    P, sym, tick, mult = panel(tk)
    E = build(P, tk)
    DI_E[tk] = E
    P = P[["expiry", "d", "close", "volume"]].copy()
    P["pc"] = P.groupby("expiry")["close"].shift(1)
    P["pd"] = P.groupby("expiry")["d"].shift(1)
    K = P.set_index(["expiry", "d"])
    sdc = _sd(E.dc); sdl = _sd(E.lr)
    r = E.dc / sdc
    sm, st = SPEC.get(tk, (np.nan, np.nan))
    yrs = (E.index[-1] - E.index[0]).days / 365.25
    o.append(f"{tk} clean: {E.index[0].date()}..{E.index[-1].date()} n{len(E)} rolls/yr {E.roll.sum()/yrs:.1f} gap {int(E.gap.sum())} stale {int(E.stale.sum())} "
             f"qout {int(E.qout.sum())} wide {int(E.wide.sum())} volsh med {E.volsh.median():.2f} <0.25 {np.mean(E.volsh < 0.25):.1%} | "
             f"mult {mult:g} spec {sm:g} {'OK' if abs(mult - sm) < 1e-9 * max(1, sm) else 'MISMATCH'} tick {tick:g} spec {st:g} {'OK' if abs(tick - st) < 1e-12 else 'DIFF'}")
    big = r[(r.abs() >= 6) & (E.index >= "2009-06-01")]
    if len(big):
        parts = []
        for d, v in big.items():
            h = E.held.at[d]; cyc = CYCLE[tk]
            nxt = sorted(e for e in P.expiry.unique() if e > h and contract_month(tk, e)[1] in cyc)
            nv = ""
            if nxt and (nxt[0], d) in K.index:
                k = K.loc[(nxt[0], d)]
                if np.isfinite(k.pc) and k.pd == E.index[E.index.get_loc(d) - 1]:
                    rn = (k.close - k.pc) / sdc.at[d]
                    ag = (np.sign(rn) == np.sign(v)) and 0.5 <= abs(rn / v) <= 2
                    nv = f" next{rn:+.0f}{'A' if ag else 'X'} v{int(k.volume) if np.isfinite(k.volume) else -1}"
                else:
                    nv = " next-nobar"
            else:
                nv = " next-nobar"
            parts.append(f"{d.date()} {v:+.0f}{'R' if E.roll.at[d] else ''}{nv}")
        o.append(f"  big days (|r|>=6): " + "; ".join(parts))
    days = E.index
    sgC = np.sign(E.close - E.close.shift(252))
    blC = sum(np.sign(E.close - E.close.shift(h_)) for h_ in (20, 60, 130, 260))
    for mode in MODES:
        try:
            mp, nsw = _map(sym, mode, days)
        except Exception as ex:
            o.append(f"  {NAB[mode]}: map error {str(ex)[:120]}"); continue
        keys = list(zip(mp.values, days))
        have = np.array([k in K.index for k in keys])
        cc = np.full(len(days), np.nan); pcc = np.full(len(days), np.nan); pdd = np.full(len(days), np.datetime64("NaT"), dtype="datetime64[ns]")
        vv = np.full(len(days), np.nan)
        idx = np.flatnonzero(have)
        if len(idx):
            sub = K.loc[[keys[i] for i in idx]]
            cc[idx] = sub.close.values; pcc[idx] = sub.pc.values; pdd[idx] = sub["pd"].values; vv[idx] = sub.volume.values
        prev_day = np.r_[np.datetime64("NaT"), days.values[:-1]]
        ok = have & np.isfinite(pcc) & (pdd == prev_day)
        tdc = pd.Series(cc - pcc, index=days); tlr = pd.Series(np.log(cc / pcc), index=days)
        cyc_bad = np.array([contract_month(tk, e)[1] not in CYCLE[tk] for e in mp.values])
        totv = P.groupby("d").volume.sum().reindex(days).values
        vsh = vv / totv
        line = (f"  {NAB[mode]}: switches/yr {nsw/16.8:.1f} off-cycle days {cyc_bad[days >= '2010-01-01'].mean():.1%} stale-map {int((~have)[days >= '2010-01-01'].sum())} "
                f"(off-cycle {int((~have & cyc_bad)[days >= '2010-01-01'].sum())}) volsh med {np.nanmedian(vsh):.2f}")
        for norm in NORMS:
            try:
                a = _cont(sym, mode, norm).reindex(days)
            except Exception as ex:
                line += f" | {NAB[norm]} err"; continue
            if norm == "BACKWARDS_RATIO":
                err = (np.log(a).diff() - tlr) / sdl
            else:
                err = (a.diff() - tdc) / sdc
            err = err[ok & (days >= "2010-01-01")]
            rollday = pd.Series(mp.values, index=days).ne(pd.Series(mp.values, index=days).shift(1)).reindex(err.index)
            n3 = int((err.abs() > 3).sum()); n3r = int(((err.abs() > 3) & rollday).sum())
            yy = sorted(set(err.index[err.abs() > 3].year))
            seg = f" | {NAB[norm]} d3 {n3} (roll {n3r}) max {err.abs().max():.0f}" + (f" yrs {yy[0]}-{yy[-1]}" if yy else "")
            if norm in ("BACKWARDS_PANAMA_CANAL", "BACKWARDS_RATIO"):
                sg = np.sign(a - a.shift(252)); bl = sum(np.sign(a - a.shift(h_)) for h_ in (20, 60, 130, 260))
                w = (days >= "2010-01-01") & sg.notna() & sgC.notna()
                seg += f" sgn12 dis {np.mean(sg[w] != sgC[w]):.1%} blend dis {np.mean(np.sign(bl[w]) != np.sign(blC[w])):.1%}"
                if mode == "LAST_TRADING_DAY" and norm == "BACKWARDS_PANAMA_CANAL" and n3:
                    top = err.abs().sort_values(ascending=False).index[:3]
                    seg += " top " + ",".join(f"{d.date()}:{err[d]:+.0f}/clean{r.get(d, np.nan):+.1f}" for d in top)
            line += seg
            del a
        o.append(line)
    DI_RES[tk] = "\n".join(o)
    del P, K; gc.collect()
    return DI_RES[tk] + f"\n  ({_t.time()-t0:.0f}s)"


_o = []
for _tk in DI_TKS:
    try:
        _o.append(audit(_tk))
    except Exception as _ex:
        import traceback
        _o.append(f"{_tk}: ERROR {traceback.format_exc()[-600:]}")
DIAUD_OUT = "\n".join(_o)
print(DIAUD_OUT)
