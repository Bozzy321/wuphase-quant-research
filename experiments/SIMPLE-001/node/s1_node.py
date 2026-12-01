# SIMPLE-001 research-node estimate (2026-12-01). Registered system (experiments/SIMPLE-001/registration.md plus
# amendment-1) simulated on the clean held-contract chain (research/data-layer/wp_data.py), not native LEAN.
# Run in the QC research environment (project 40208954) with: exec(open('s1_node.py').read())
# Needs s1_wp_data.py (= research/data-layer/wp_data.py) and s1n_stats.py (= SIMPLE-001 src/s1stats.py) in the project; qb = QuantBook().
# Approximations (stated in the results): fills at the stitched next open (always inside the bar's range); fees USD 2.00
# per standard contract side and 0.50 per micro side (all in), plus 1 tick per contract side, rolls charged 2 sides;
# micros from listing + 63 business days (MJY never, as in CE-002), sized by the exchange multiplier ratio; margin per
# contract approximated as 5 x ATR(20) x dollars per point; universe B eligibility from held and next cycle contract
# volumes (XS-002 rule 3, carry count approximated by days with a next-contract close); broad markets use fixed listed
# cycles instead of the XS-002 liquidity rule.
import math, traceback
import numpy as np, pandas as pd
from datetime import date, datetime
from AlgorithmImports import *

if "qb" not in globals():
    qb = QuantBook()
exec(open("s1_wp_data.py").read(), globals())   # repo research/data-layer/wp_data.py at fa2908b+ (ck 39365168)
exec(open("s1n_stats.py").read(), globals())
PID_OUT = 40208954


def s1save(name, text):
    body = "OUT = " + repr(text) + "\n"
    r = api.add_project_file(PID_OUT, name + ".py", body)
    if not r.success:
        r = api.update_project_file_content(PID_OUT, name + ".py", body)
    return r.success


A20 = ["ES", "NQ", "RTY", "NKD", "ZT", "ZF", "ZN", "ZB", "6E", "6J", "6B", "6A", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]
B28 = ["ES", "NQ", "RTY", "ZT", "ZF", "ZN", "GE", "6E", "BTC", "VX", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS", "HE",
       "LE", "RB", "HO", "KE", "ZM", "ZL", "GF", "SB", "BZ"]
ALL12 = tuple(range(1, 13))
BCYC = {"GE": ((3, 6, 9, 12), "rates"), "BTC": (ALL12, "crypto"), "VX": (ALL12, "vol"), "RB": (ALL12, "energy"),
        "HO": (ALL12, "energy"), "BZ": (ALL12, "energy"), "HE": ((2, 4, 5, 6, 7, 8, 10, 12), "ags"),
        "LE": ((2, 4, 6, 8, 10, 12), "ags"), "GF": ((1, 3, 4, 5, 8, 9, 10, 11), "ags"), "KE": ((3, 5, 7, 9, 12), "ags"),
        "ZM": ((1, 3, 5, 7, 8, 9, 10, 12), "ags"), "ZL": ((1, 3, 5, 7, 8, 9, 10, 12), "ags"), "SB": ((3, 5, 7, 10), "ags")}
for _t, (_c, _g) in BCYC.items():
    CYCLE[_t] = _c
    GROUP[_t] = _g
MICRO = {"ES": ("MES", 0.1, 1.25), "NQ": ("MNQ", 0.1, 0.5), "RTY": ("M2K", 0.1, 0.5), "6E": ("M6E", 0.1, 1.25),
         "6B": ("M6B", 0.1, 0.625), "6A": ("M6A", 0.1, 1.0), "GC": ("MGC", 0.1, 1.0), "SI": ("SIL", 0.2, 5.0),
         "CL": ("MCL", 0.1, 1.0), "BTC": ("MBT", 0.02, 0.5)}
MSTART = {"MES": "2019-05-01", "MNQ": "2019-05-01", "M2K": "2019-05-01", "M6E": "2009-03-01", "M6B": "2009-03-01",
          "M6A": "2009-03-01", "MGC": "2010-10-01", "SIL": "2013-06-01", "MCL": "2021-07-01", "MBT": "2021-05-01"}
MAVAIL = {m: pd.Timestamp(np.busday_offset(np.datetime64(s), 63, roll="forward")) for m, s in MSTART.items()}
FEE_STD, FEE_MIC = 2.0, 0.5
N_BRK, N_ATR, K_STOP, MARGIN_CEIL, RISK_CEIL, K_MARGIN = 100, 20, 4.0, 0.50, 20.0, 5.0
T_FROM, GE_CUT, T_END = pd.Timestamp("2010-07-01"), pd.Timestamp("2023-04-01"), pd.Timestamp("2026-10-30")


def s1_prep(tk):
    P, sym, tick, mult = panel(tk)
    df = build(P, tk)
    df = df[df.index <= T_END]
    cyc = CYCLE[tk]
    exps = sorted(e for e in P.expiry.unique() if contract_month(tk, e)[1] in cyc)
    V = P[P.expiry.isin(exps)].pivot_table(index="d", columns="expiry", values="volume", aggfunc="last")
    nxt = {e: (exps[i + 1] if i + 1 < len(exps) else None) for i, e in enumerate(exps)}
    vn = []
    for d, e in zip(df.index, df.held):
        e2 = nxt.get(e)
        x = np.nan
        if e2 is not None and d in V.index and e2 in V.columns:
            x = V.at[d, e2]
        vn.append(x)
    df["vnext"] = vn
    c = df.close
    tr = np.maximum(df.high, c.shift(1)) - np.minimum(df.low, c.shift(1))
    df["atr"] = tr.rolling(N_ATR).mean()
    df["hh"] = c.shift(1).rolling(N_BRK).max()
    df["ll"] = c.shift(1).rolling(N_BRK).min()
    v = df.vol.fillna(0.0)
    vx = df.vnext.fillna(0.0)
    df["elig"] = ((np.arange(len(df)) + 1 >= 252) & (v.rolling(252).median() >= 1000) & (vx.rolling(252).median() >= 100)
                  & (df.vnext.notna().astype(float).rolling(252).sum() >= 126))
    return dict(df=df, tick=tick, mult=mult)


def s1_elig_monthly(D):
    """Eligibility frozen at the first session of each month (XS-002 rule 3), forward filled within the month."""
    df = D["df"]
    m = df.index.to_period("M")
    first = ~m.duplicated()
    e = df.elig.where(first).ffill().fillna(False).astype(bool)
    return e


def s1_sim(DATA, U, r, univ):
    dates = sorted(set().union(*[set(DATA[t]["df"].index) for t in U]))
    rows = {t: DATA[t]["df"] for t in U}
    elig = {t: (s1_elig_monthly(DATA[t]) if univ == "B" else pd.Series(True, index=DATA[t]["df"].index)) for t in U}
    idx = {t: {d: i for i, d in enumerate(rows[t].index)} for t in U}
    arr = {t: {k: rows[t][k].values for k in ("open", "close", "atr", "hh", "ll", "roll")} for t in U}
    el = {t: elig[t].values for t in U}
    E = 1_000_000.0
    pos, pend, trades = {}, {}, []
    eq, mr, cnt = [], [], {}
    costf = 0.0

    def bump(k):
        cnt[k] = cnt.get(k, 0) + 1

    def unit(t, d):
        mult, tick = DATA[t]["mult"], DATA[t]["tick"]
        if t in MICRO and d >= MAVAIL[MICRO[t][0]]:
            m, ratio, tk_usd = MICRO[t]
            return mult * ratio, tk_usd, FEE_MIC, True
        return mult, tick * mult, FEE_STD, False

    for d in dates:
        pnl = 0.0
        live = [t for t in U if d in idx[t]]
        for t in live:
            i = idx[t][d]
            A = arr[t]
            o, c = A["open"][i], A["close"][i]
            cp = A["close"][i - 1] if i > 0 else c
            p = pend.pop(t, None)
            T = pos.get(t)
            if p is not None and p[0] == "exit" and T is not None:
                g = T["side"] * T["n"] * T["dpp"] * (o - cp) - T["n"] * (T["fee"] + T["tk"])
                pnl += g
                T["pnl"] += g
                costf += T["n"] * (T["fee"] + T["tk"]) / E
                T["d1"] = d
                pos.pop(t)
                continue
            if T is not None:
                g = T["side"] * T["n"] * T["dpp"] * (c - cp)
                if A["roll"][i]:
                    g -= 2 * T["n"] * (T["fee"] + T["tk"])
                    costf += 2 * T["n"] * (T["fee"] + T["tk"]) / E
                pnl += g
                T["pnl"] += g
            if p is not None and p[0] == "entry":
                T = p[1]
                g = T["side"] * T["n"] * T["dpp"] * (c - o) - T["n"] * (T["fee"] + T["tk"])
                costf += T["n"] * (T["fee"] + T["tk"]) / E
                pnl += g
                T["pnl"] += g
                pos[t] = T
                trades.append(T)
        E += pnl
        # decisions on today's close
        for t in live:
            i = idx[t][d]
            A = arr[t]
            T = pos.get(t)
            if T is None or t in pend:
                continue
            c, a = A["close"][i], A["atr"][i]
            s = T["side"]
            if s * (c - T["best"]) > 0:
                T["best"] = c
            if np.isfinite(a):
                T["stop"] = max(T["stop"], T["best"] - K_STOP * a) if s > 0 else min(T["stop"], T["best"] + K_STOP * a)
            if s * (c - T["stop"]) <= 0:
                pend[t] = ("exit",)
                bump("exit_stop")
            elif t == "GE" and d >= GE_CUT:
                pend[t] = ("exit",)
                bump("exit_GE")
        if d >= T_FROM:
            orisk, marg = 0.0, 0.0
            for t, T in pos.items():
                i = idx[t].get(d)
                ct = arr[t]["close"][i] if i is not None else T["last"]
                T["last"] = ct
                at = arr[t]["atr"][i] if i is not None else T["a0"]
                if t not in pend:
                    orisk += max(0.0, T["side"] * (ct - T["stop"])) * T["n"] * T["dpp"]
                marg += K_MARGIN * (at if np.isfinite(at) else T["a0"]) * T["dpp"] * T["n"]
            for t in sorted(live):
                if t in pos or t in pend:
                    continue
                i = idx[t][d]
                A = arr[t]
                c, a, hh, ll = A["close"][i], A["atr"][i], A["hh"][i], A["ll"][i]
                if not (np.isfinite(a) and np.isfinite(hh) and a > 0):
                    continue
                side = 1 if c > hh else (-1 if c < ll else 0)
                if side == 0:
                    continue
                bump("signals")
                if not el[t][i]:
                    bump("skip_inelig")
                    continue
                if t == "GE" and d >= GE_CUT:
                    bump("skip_ge")
                    continue
                dpp, tk_usd, fee, mic = unit(t, d)
                per = K_STOP * a * dpp
                n = math.floor(r * E / per) if per > 0 else 0
                if n < 1:
                    bump("skip_size")
                    continue
                if orisk + n * per > RISK_CEIL * r * E:
                    bump("skip_risk")
                    continue
                m_ = K_MARGIN * a * dpp * n
                if marg + m_ > MARGIN_CEIL * E:
                    bump("skip_margin")
                    continue
                T = dict(t=t, side=side, n=n, dpp=dpp, tk=tk_usd, fee=fee, best=c, stop=c - side * K_STOP * a, a0=a,
                         last=c, d0=d, d1=None, pnl=0.0, mic=mic)
                pend[t] = ("entry", T)
                orisk += n * per
                marg += m_
                bump("entries")
                if mic:
                    bump("entries_micro")
            mr.append(marg / E)
        eq.append((d.date(), E))
        if E <= 0:
            bump("ruin")
            break
    D = [x for x, v in eq if x >= T_FROM.date()]
    Ev = np.array([v for x, v in eq if x >= T_FROM.date()])
    o = compute(D, Ev, [T["pnl"] for T in trades], costf, mr)
    lng = sum(T["pnl"] for T in trades if T["side"] > 0)
    sht = sum(T["pnl"] for T in trades if T["side"] < 0)
    by = {}
    for T in trades:
        by[T["t"]] = by.get(T["t"], 0.0) + T["pnl"]
    return o, cnt, lng, sht, by


S1N_OUT = []
try:
    if "S1DATA" not in globals():
        S1DATA = {}
    for t in sorted(set(A20 + B28)):
        if t not in S1DATA:
            try:
                S1DATA[t] = s1_prep(t)
            except Exception:
                S1N_OUT.append(f"LOADERR {t} " + traceback.format_exc()[-200:])
    S1N_OUT.append("loaded " + " ".join(f"{t}:{len(S1DATA[t]['df'])}:{S1DATA[t]['df'].index[0].date()}" for t in sorted(S1DATA)))
    s1save("s1n_out", "\n".join(S1N_OUT))
    for univ, U in (("A", A20), ("B", B28)):
        U = [t for t in U if t in S1DATA]
        for r, nm in ((0.0025, "025"), (0.005, "050"), (0.01, "100"), (0.02, "200")):
            arm = f"N-{univ}-{nm}"
            o, cnt, lng, sht, by = s1_sim(S1DATA, U, r, univ)
            S1N_OUT += lines(arm, o)
            S1N_OUT.append(f"S1D|{arm}|long {lng:.0f} short {sht:.0f}|" + " ".join(f"{k}:{v}" for k, v in sorted(cnt.items())))
            S1N_OUT.append(f"S1P|{arm}|" + " ".join(f"{k}:{v / 1e3:.0f}" for k, v in sorted(by.items())))
            S1N_OUT.append(f"S1M|{arm}|" + ",".join(f"{100 * x:.2f}" for x in o["mret"]))
            s1save("s1n_out", "\n".join(S1N_OUT))
    S1N_OUT.append("DONE")
except Exception:
    S1N_OUT.append("ERROR " + traceback.format_exc()[-1500:])
print(s1save("s1n_out", "\n".join(S1N_OUT)), len(S1N_OUT))
