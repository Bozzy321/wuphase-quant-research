# MOVES-001 post-outcome diagnostics (NOT part of the registered candidate rule; written after o_mv1/o_mvrun were read).
# Needs m_real.py globals. (1) TSCHG: where the large negative EV comes from (class, market, days to the next roll, sign of
# D), and whether the front-month effect is a calendar-spread convergence (outcome in the NEXT contract instead of the
# front). (2) Abrupt episodes in FX: market, date and largest 3-session block, to check for data artefacts (one-bar
# spikes that reverse). (3) VOLUP short side by class. Only small tables leave QC.
import numpy as np, pandas as pd
o = ["MOVES-001 post-outcome diagnostics (exploratory, after the registered results were read)"]
# (1) TSCHG
rows = []
for t, P in MPRE.items():
    df = MDAT[t]["df"]; roll = df.roll.values; n = P["n"]
    nxt = np.full(n, 9999); last = 9999
    for i in range(n - 1, -1, -1):
        if roll[i]:
            last = i
        nxt[i] = last - i
    on = P["st"]["TSCHG"] & P["valid"] & (P["dTS"] != 0)
    for i in np.flatnonzero(on):
        d = int(P["dTS"][i])
        rows.append(dict(tk=t, cls=MCLS[t], d=d, per=per_of([P["dates"][i]])[0], nxt=nxt[i], f20=P["F"][(20, d)][i], f20t=P["F"][(20, int(P["T12"][i]))][i]))
X = pd.DataFrame(rows)
o.append(f"TSCHG ON days {len(X)}; mean F20 in D {X.f20.mean():+.2f}; by D: long {X[X.d > 0].f20.mean():+.2f} (n {int((X.d > 0).sum())}) short {X[X.d < 0].f20.mean():+.2f} (n {int((X.d < 0).sum())})")
o.append("  by class: " + "; ".join(f"{c} n{len(g)} {g.f20.mean():+.2f}" for c, g in X.groupby("cls")))
o.append("  by market: " + "; ".join(f"{c} {len(g)} {g.f20.mean():+.2f}" for c, g in X.groupby("tk")))
X["nb"] = pd.cut(X.nxt, [-1, 5, 10, 20, 40, 10000], labels=["<=5", "6-10", "11-20", "21-40", ">40"])
o.append("  by sessions to next roll: " + "; ".join(f"{c} n{len(g)} {g.f20.mean():+.2f}" for c, g in X.groupby("nb", observed=True)))
# front vs next: F20 of the NEXT contract (RAW depth 1 close changes, no roll in the window) in direction D
rows = []
for t, P in MPRE.items():
    df = MDAT[t]["df"]; spr = df["spr"].values; C = P["C"]; roll = df.roll.values; sd = P["sd"]
    # front RAW close = Panama close + constant between rolls; next close change = front change - spread change (in logs)
    on = P["st"]["TSCHG"] & P["valid"] & (P["dTS"] != 0)
    for i in np.flatnonzero(on):
        j = i + 20
        if j >= P["n"] or roll[i + 1:j + 1].any():
            continue
        d = int(P["dTS"][i])
        dfront = C[j] - C[i]
        dsp = spr[j] - spr[i]
        rows.append(dict(tk=t, d=d, front=d * dfront / sd[i], spread=d * dsp))
Y = pd.DataFrame(rows)
if len(Y):
    o.append(f"  no-roll 20-session windows: n {len(Y)}; front move in D {Y.front.mean():+.2f} vol units (close to close); spread change in D {Y.spread.mean() * 1e4:+.1f} bp (reversal of the trigger if negative)")
# (2) FX abrupt episodes
E = ep_table(MPRE)
A = E[(E.typ == "abrupt")]
o.append(f"abrupt episodes {len(A)}; by market: " + "; ".join(f"{c} {len(g)}" for c, g in A.groupby("tk")))
for e in A.itertuples():
    P = MPRE[e.tk]; w = e.d * np.nan_to_num(P["r"][e.ts + 1:e.ts + 61]); b3 = np.convolve(w, np.ones(3), "valid"); j = int(np.argmax(b3))
    top = np.sort(w)[::-1][:3]
    o.append(f"  {e.tk} {str(e.date.date())} d{e.d:+d} M {e.M:.1f} J3 {e.J3:.2f} block at +{j + 1} top days {' '.join(f'{x:.1f}' for x in top)}")
MPOST_OUT = "\n".join(o)
save("o_mvpost", MPOST_OUT)
print(MPOST_OUT[:2000])
