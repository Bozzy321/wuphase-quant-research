# Decomposition of the gap between fill-based P&L (closed + open marked) and close-to-close marks of the actual position
# path, per market. Bar labels checked on ES18Z26: a decision at the close of bar D fills at the OPEN of bar D+1, and the
# fill date in the order list is bar D+1. Marks switch to the new position at the close of the fill bar, so
# fills - marks = intraday leg (change in contracts x (close - open) of the fill bar, Panama series, which equals the
# contract's own move within the bar) - fees + residual (fill price vs bar open, roll spreads, contract vs mapped series).
OPN = {}
for tk in P2:
    h = qb.history(FSYM[tk], datetime(2009, 6, 1), datetime(2026, 11, 1), Resolution.DAILY).reset_index()
    o = h.groupby("time")["open"].last().astype(float); o.index = pd.to_datetime(o.index).normalize()
    OPN[tk] = o[~o.index.duplicated()].reindex(P2[tk].index)
rows, tot = [], np.zeros(5)
for tk in P2:
    p = P2[tk]; pos = POSD[tk]; dpos = pos.diff().fillna(pos)
    intr = (dpos * (p - OPN[tk])).fillna(0.0) * MULT[tk]
    e = EP[EP.tk == tk]; fills = e.pnl.sum(); marks = DPNL[tk].fillna(0.0).sum(); fees = e.fee.sum()
    res_ = fills - (marks + intr.sum() - fees)
    v = np.array([fills, marks, intr.sum(), fees, res_]); tot += v
    rows.append(f"{tk:3s} fills {fills / 1e3:+7,.0f}k marks {marks / 1e3:+7,.0f}k intraday leg {intr.sum() / 1e3:+7,.0f}k "
                f"(10-22 {intr.loc[:'2022'].sum() / 1e3:+,.0f}k, 23-26 {intr.loc['2023':].sum() / 1e3:+,.0f}k) fees {fees / 1e3:5,.0f}k residual {res_ / 1e3:+6,.0f}k")
rows.append(f"ALL fills {tot[0] / 1e3:+,.0f}k marks {tot[1] / 1e3:+,.0f}k intraday {tot[2] / 1e3:+,.0f}k fees {tot[3] / 1e3:,.0f}k residual {tot[4] / 1e3:+,.0f}k")
# intraday leg split by whether the trade added to or cut the position, and by direction of the overnight gap
I_add, I_cut, I_gapwith, I_gapagainst = 0.0, 0.0, 0.0, 0.0
for tk in P2:
    p = P2[tk]; pos = POSD[tk]; prev = pos.shift(1).fillna(0.0); dpos = pos - prev
    intr = (dpos * (p - OPN[tk])).fillna(0.0) * MULT[tk]
    add = (np.sign(dpos) == np.sign(pos)) & (pos.abs() > prev.abs())
    gap = (OPN[tk] - p.shift(1)); gw = np.sign(gap) == np.sign(dpos)
    I_add += intr[add].sum(); I_cut += intr[~add & (dpos != 0)].sum(); I_gapwith += intr[gw & (dpos != 0)].sum(); I_gapagainst += intr[~gw & (dpos != 0)].sum()
rows.append(f"intraday leg: trades adding risk {I_add / 1e3:+,.0f}k, cutting or flipping {I_cut / 1e3:+,.0f}k; when the overnight gap was in the trade's direction {I_gapwith / 1e3:+,.0f}k, otherwise {I_gapagainst / 1e3:+,.0f}k")
GAP_OUT = "\n".join(rows)
