# MOVES-001 data repair and rerun (post-outcome sensitivity; the registered definitions are unchanged).
# m_post3 showed 41 single-day level shifts of 8 to 39 daily sd in the QC FX continuous series (6E 6J 6B 6A, 2010-2017),
# always on the Friday or Monday after a mid-quarter serial-month expiry (mid Feb, May, Aug, Nov), none reversing, each
# with a 1.5% to 11% jump in the RAW front/next ratio: unadjusted contract switches, not market moves.
# Repair v1 (|r| >= 8 and ratio change >= 0.01) was incomplete (m_post4: the r condition is circular, later jumps surface
# once the EWMA sd falls). Repair v2 (used here): in FX markets, a non-roll day with |change of ln(front/next)| >= 0.01 is treated
# as an unadjusted switch: open, high, low and close from that day on are shifted by minus that day's close change (the
# day's change becomes zero) and the day is flagged as a roll (so the spread change window excludes it). Then m_real.py,
# m_boot.py and m_a2d.py run unchanged on the repaired data with output suffix _fx.
import numpy as np, pandas as pd
MDAT0 = globals().get("MDAT0") or {k: dict(v, df=v["df"].copy()) for k, v in MDAT.items()}
MDATF, FIXN = {}, {}
for tk, d in MDAT0.items():
    df = d["df"].copy()
    if tk in ("6E", "6J", "6B", "6A"):
        C = df.close.values; dC = np.diff(C, prepend=np.nan)
        sd = np.sqrt(pd.Series(dC ** 2).ewm(alpha=1 / 61, adjust=False).mean().values); sp = np.r_[np.nan, sd[:-1]]
        r = dC / sp; ds = pd.Series(df.spr.values).diff().values
        hit = np.flatnonzero((np.abs(np.nan_to_num(ds)) >= 0.01) & ~df.roll.values.astype(bool))
        for i in hit:
            j = dC[i]
            for c in ("open", "high", "low", "close"):
                v = df[c].values.copy(); v[i:] = v[i:] - j; df[c] = v
            rl = df.roll.values.copy(); rl[i] = True; df["roll"] = rl
        FIXN[tk] = [str(df.index[i].date()) for i in hit]
    MDATF[tk] = dict(d, df=df)
MDAT = MDATF; MSUF = "_fx2"
MFIX_OUT = "repaired days: " + "; ".join(f"{k} {len(v)}: {','.join(v)}" for k, v in FIXN.items())
save("o_mvfix" + MSUF, MFIX_OUT)
for _f, _v, _n in (("m_real.py", "MV2_OUT", "o_mvrun_fx2"), ("m_boot.py", "MVB_OUT", "o_mvbootrun_fx2"), ("m_a2d.py", "MA2D_OUT", "o_mva2drun_fx2"), ("m_post4.py", "MPOST4_OUT", "o_mvpost4run_fx2")):
    run(_f, _v, _n)
