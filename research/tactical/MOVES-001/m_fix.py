# MOVES-001 data repair and rerun (post-outcome sensitivity; the registered definitions are unchanged).
# m_post3 showed 41 single-day level shifts of 8 to 39 daily sd in the QC FX continuous series (6E 6J 6B 6A, 2010-2017),
# always on the Friday or Monday after a mid-quarter serial-month expiry (mid Feb, May, Aug, Nov), none reversing, each
# with a 1.5% to 11% jump in the RAW front/next ratio: unadjusted contract switches, not market moves.
# v3 (used here): repairs v1 and v2 failed. v1 (|r| >= 8 and ratio change >= 0.01) was incomplete (m_post4: the r condition is circular, later jumps surface
# once the EWMA sd falls); v2 (any non-roll FX day with a ratio change >= 0.01) hit 247 days in 6E alone, i.e. it also
# zeroed genuine moves whenever the next contract is stale. v3 drops FX data before 2017-03-01 (last artefact 2017-02-13);
# FX then enters the analysis after its 252-session warm-up (about 2018-03). The text below describes v1 and v2.
# v2: in FX markets, a non-roll day with |change of ln(front/next)| >= 0.01 is treated
# as an unadjusted switch: open, high, low and close from that day on are shifted by minus that day's close change (the
# day's change becomes zero) and the day is flagged as a roll (so the spread change window excludes it). Then m_real.py,
# m_boot.py and m_a2d.py run unchanged on the repaired data with output suffix _fx.
import numpy as np, pandas as pd
MDAT0 = globals().get("MDAT0") or {k: dict(v, df=v["df"].copy()) for k, v in MDAT.items()}
MDATF, FIXN = {}, {}
for tk, d in MDAT0.items():
    df = d["df"].copy()
    if tk in ("6E", "6J", "6B", "6A"):
        FIXN[tk] = [f"dropped {int((df.index < '2017-03-01').sum())} days before 2017-03-01"]
        df = df[df.index >= "2017-03-01"]
    MDATF[tk] = dict(d, df=df)
MDAT = MDATF; MSUF = "_fx3"
MFIX_OUT = "repaired days: " + "; ".join(f"{k} {len(v)}: {','.join(v)}" for k, v in FIXN.items())
save("o_mvfix" + MSUF, MFIX_OUT)
for _f, _v, _n in (("m_real.py", "MV2_OUT", "o_mvrun_fx3"), ("m_boot.py", "MVB_OUT", "o_mvbootrun_fx3"), ("m_a2d.py", "MA2D_OUT", "o_mva2drun_fx3"), ("m_post4.py", "MPOST4_OUT", "o_mvpost4run_fx3")):
    run(_f, _v, _n)
