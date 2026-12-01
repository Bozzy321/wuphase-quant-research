# MOVES-001 post-outcome data check 2: the 8+ sd single days (none reverse within 3 sessions). For each: date, r, the
# Panama close change and the RAW front close change in daily sd, the roll flag, and the RAW front/next ratio change.
# Needs m_real.py globals. Exploratory.
import numpy as np, pandas as pd
o = ["MOVES-001 8+ sd days: tk date r | Panama dC/sd, RAW front dC/sd, RAW next dC/sd | roll flag | weekday"]
for t, P in MPRE.items():
    df = MDAT[t]["df"]; r = np.nan_to_num(P["r"]); sdp = np.r_[np.nan, P["sd"][:-1]]
    big = np.flatnonzero((np.abs(r) >= 8) & (P["dates"] >= MD0))
    if not len(big):
        continue
    c0 = np.exp(df["spr"].values)  # front / next ratio
    for i in big:
        pc = (df.close.values[i] - df.close.values[i - 1]) / sdp[i]
        o.append(f"{t} {P['dates'][i].date()} r {r[i]:+.1f} | ratio chg {np.log(c0[i] / c0[i - 1]) * 1e4:+.0f}bp | roll {bool(df.roll.values[i])} prev-roll {bool(df.roll.values[i - 1])} | {P['dates'][i].day_name()[:3]} | next r {r[i + 1] if i + 1 < len(r) else np.nan:+.1f}")
MPOST3_OUT = "\n".join(o)
save("o_mvpost3", MPOST3_OUT)
print(MPOST3_OUT)
