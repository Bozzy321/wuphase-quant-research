# Diagnostic for a2d_ledger.py: per market, fill-based P&L of closed episodes vs the close-to-close path marks of the same
# episodes, the total of all daily marks, and the ratio; plus fee totals. Locates where path and fills disagree.
rows = []
for tk in P2:
    c = EP[(EP.tk == tk) & (~EP.open)]
    rows.append(f"{tk:3s} fills {c.pnl.sum() / 1e3:+8,.0f}k path {c.pathlast.sum() / 1e3:+8,.0f}k all-marks {DPNL[tk].sum() / 1e3:+8,.0f}k fees {c.fee.sum() / 1e3:6,.0f}k "
                f"corr {np.corrcoef(c.pathlast, c.pnl)[0, 1]:.2f} slope {np.polyfit(c.pnl, c.pathlast, 1)[0]:.2f} | P2 last {P2[tk].iloc[-1]:.6g} mult {MULT[tk]:g}")
DIAG_OUT = "\n".join(rows)
