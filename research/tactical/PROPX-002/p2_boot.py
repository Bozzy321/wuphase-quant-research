# PROPX-002 N2: calendar-month block bootstrap of real days, the unchanged MOVES-001 mboot function (taken verbatim from
# m_boot.py on the node), 10 seeds, followed by the PROPX-002 pair states and summaries. Needs p2_real.py globals.
import numpy as np, pandas as pd, math
_src = open("m_boot.py").read()
exec(_src[_src.index("def mboot"):_src.index("BR, BE = [], []")], globals())
BR = []
for _sd in range(10):
    SUR = mboot(_sd, P2DAT)
    PR = {tk: prep(tk, d["df"], d["tick"], d["mult"]) for tk, d in SUR.items()}
    pr = pstates(PR)
    S = summarise2(collect2(PR, pr), ci=False, outs=("F20", "F60")); S["seed"] = _sd; BR.append(S)
A = pd.concat(BR).groupby(["grp", "cell", "out"], sort=False).agg(ev_m=("ev", "mean"), ev_s=("ev", "std"), n_m=("n", "mean")).reset_index()
lines = ["PROPX-002 N2 month-block bootstrap of real days, 10 seeds: EV mean (sd across seeds) n mean"]
for r in A.itertuples():
    lines.append(f"{r.grp:9s} {r.cell:6s} {r.out} {r.ev_m:+.3f}({r.ev_s:.3f}) n{r.n_m:.0f}")
P2BOOT_OUT = "\n".join(lines)
print(P2BOOT_OUT[:2000])
