# MOVES-001 post-outcome check 3 (after the FX repair): the remaining FX abrupt episodes. For each, the largest day in
# the development window: date, r, change of ln(front/next), and whether it falls on days 12-19 of Feb/May/Aug/Nov
# (mid-quarter serial expiry window). Also the count of FX days with |r| >= 4 inside versus outside that window.
import numpy as np, pandas as pd
o = ["MOVES-001 FX abrupt episodes after repair: tk start | largest day date r ratio-change serial-window"]
E = ep_table(MPRE)
for e in E[(E.typ == "abrupt") & E.tk.isin(["6E", "6J", "6B", "6A"])].itertuples():
    P = MPRE[e.tk]; df = MDAT[e.tk]["df"]; w = e.d * np.nan_to_num(P["r"][e.ts + 1:e.ts + 61]); j = e.ts + 1 + int(np.argmax(w))
    dt = P["dates"][j]; sw = dt.month in (2, 5, 8, 11) and 12 <= dt.day <= 19
    o.append(f"{e.tk} {e.date.date()} | {dt.date()} r {P['r'][j]:+.1f} ratio {(df.spr.values[j] - df.spr.values[j - 1]) * 1e4:+.0f}bp sw {sw}")
for tk in ("6E", "6J", "6B", "6A"):
    P = MPRE[tk]; d = P["dates"]; r = np.abs(np.nan_to_num(P["r"])); m = (d >= MD0)
    sw = np.array([(x.month in (2, 5, 8, 11)) and (12 <= x.day <= 19) for x in d])
    o.append(f"{tk}: |r|>=4 days in serial window {int(((r >= 4) & sw & m).sum())} of {int((sw & m).sum())} days; outside {int(((r >= 4) & ~sw & m).sum())} of {int((~sw & m).sum())}")
MPOST4_OUT = "\n".join(o)
save("o_mvpost4" + globals().get("MSUF", ""), MPOST4_OUT)
print(MPOST4_OUT)
