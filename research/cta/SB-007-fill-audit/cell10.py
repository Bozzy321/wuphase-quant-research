# SB-007 cell 10: fills priced at a quote open that lies far outside the same bar's traded range (suspect quote prints)
R9["gap_out"] = np.where(R9.fp > R9.hi, R9.fp / R9.hi - 1, np.where(R9.fp < R9.lo, R9.fp / R9.lo - 1, 0.0))
for th in (0.002, 0.01, 0.03):
    s = R9[R9.gap_out.abs() > th]
    print("outside traded range by > %.1f%%: %d of %d; years %s" % (th * 100, len(s), len(R9), s.groupby("y").size().to_dict()))
print(R9[R9.gap_out.abs() > 0.01][["tkr", "y", "fp", "ao", "bo", "o", "lo", "hi", "gap_out"]].to_string())
