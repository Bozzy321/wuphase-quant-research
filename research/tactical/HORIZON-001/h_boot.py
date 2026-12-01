# HORIZON-001 method checks on the research node: S3 = the mechanical machinery on real data, S2 = 10 month-block
# bootstrap surrogates of real daily increments (definitions.md, Question 4). Needs wp_load (MULT), e1_core loader,
# h_lib.py, h_null.py, wp_io (save). Only result tables leave QC.
import numpy as np, pandas as pd
_c = open("e1_core.py").read(); exec(_c[:_c.index("_t0 = _t.time()")], globals())
exec(open("h_lib.py").read(), globals()); exec(open("h_null.py").read(), globals())
EDAT = globals().get("EDAT", {})
for _tk in HMK:
    if _tk not in EDAT:
        EDAT[_tk] = eload(_tk)
REAL = {tk: dict(df=EDAT[tk]["df"], tick=EDAT[tk]["tick"], mult=MULT[tk]) for tk in HMK}
S3 = run_null(REAL, "S3")
OB = null_report([S3], "S3 real data, mechanical entries (one history; intervals are the real-data month-block intervals)")
S2 = []
for _sd in range(10):
    S2.append(run_null(boot(_sd, EDAT, MULT), "S2"))
OB += null_report(S2, "S2 month-block bootstrap of real increments (trends longer than a month destroyed)")
HZB_OUT = "\n".join(OB)
save("o_hzb", HZB_OUT)
print(HZB_OUT)
