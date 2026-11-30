# SB-007 cell 11: list for P&L impact (joined to CHK; R9 rows align with CHK, n 380)
R9["lf"] = [c[2] for c in CHK]
import json
print(json.dumps([[r.tkr, r.lf, r.fp, r.o] for r in R9[R9.gap_out.abs() > 0.01].itertuples()]))
