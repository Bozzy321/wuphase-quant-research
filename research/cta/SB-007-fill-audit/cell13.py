# SB-007 cell 13: P&L effect of fills outside the traded range, Stage A A2-D sample (R9 from cell 12, QTY aligned with CHK)
spdb = SymbolPropertiesDatabase.from_data_folder()
mult = []
for sid, tkr, lf, fp, sl in CHK:
    s_ = Symbol(SecurityIdentifier.parse(sid), tkr)
    mult.append(float(spdb.get_symbol_properties(s_.id.market, s_, SecurityType.FUTURE, "USD").contract_multiplier))
R9["q"] = QTY; R9["m"] = mult
near = np.where(R9.fp > R9.hi, R9.hi, np.where(R9.fp < R9.lo, R9.lo, R9.fp))
R9["eff_bound"] = -(R9.fp - near) * R9.q * R9.m          # minimum correction: move the fill to the nearest traded price
R9["eff_open"] = np.where(R9.gap_out != 0, -(R9.fp - R9.o) * R9.q * R9.m, 0.0)   # value outside fills at the traded open
print("sample fills", len(R9), "outside traded range", int((R9.gap_out != 0).sum()))
print("effect on strategy P&L of outside fills (USD): to nearest bound %+.0f, to traded open %+.0f" % (R9.eff_bound.sum(), R9.eff_open.sum()))
print("by market (to bound):", R9.groupby("root").eff_bound.sum().round(0).to_dict())
print("abs effect per sampled fill (to bound) mean %.0f; |q*m*fp| mean notional %.0f" % (R9.eff_bound.abs().mean(), (R9.q.abs() * R9.m * R9.fp).mean()))
