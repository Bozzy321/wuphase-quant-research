# SB-001 Stream B exploratory market study (EXPLORATORY; research node; discovery markets and 2009-06..2022-12 only)
# Independent of the CTA's trades. Exploratory representations, not the strategy's exact forecasts.
# A1 asymmetric exposure persistence: inside established trends, does weakening or disagreeing fast information predict
#    lower forward directional return per unit risk?  A2 remaining opportunity vs distance travelled and age.
# A3 contract granularity at different capital levels.  No ObjectStore, no reserved data, QC data only.
from AlgorithmImports import *
import numpy as np
import pandas as pd
import math

qb = QuantBook()
GROUPS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
          "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
G = {t: g for g, L in GROUPS.items() for t in L}
SP = (20, 60, 130, 260)
E_ = math.sqrt(2 / math.pi)
SC_MAIN = 1 / (E_ * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SP for b in SP)) / len(SP))
SL = (130, 260)
SC_SLOW = 1 / (E_ * math.sqrt(sum(math.sqrt(min(a, b) / max(a, b)) for a in SL for b in SL)) / len(SL))
P, MULT = {}, {}
for tk in G:
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2009, 6, 1), datetime(2023, 1, 1), Resolution.DAILY)
    if h is None or len(h) == 0:
        print("no data", tk)
        continue
    h = h.reset_index()
    s = h.groupby("time")["close"].last().astype(float)
    s.index = pd.to_datetime(s.index).normalize()
    P[tk] = s[~s.index.duplicated()]
    MULT[tk] = float(qb.securities[f.symbol].symbol_properties.contract_multiplier)
print("markets", len(P), {k: len(v) for k, v in P.items()})

rows = []
for tk, p in P.items():
    d = p.diff()
    var = (d ** 2).ewm(alpha=1 / 61, adjust=False).mean()
    sd = np.sqrt(var)
    fs = {}
    for hh in SP:
        fs[hh] = ((p - p.shift(hh)) / (sd * math.sqrt(hh))).clip(-4, 4)
    F = (SC_MAIN * sum(fs[hh] for hh in SP) / 4).clip(-2, 2)
    Fs = (SC_SLOW * (fs[130] + fs[260]) / 2).clip(-2, 2)
    dsg = np.sign(Fs)
    U = sd * math.sqrt(21)
    df = pd.DataFrame(dict(p=p, sd=sd, U=U, F=F, Fs=Fs, d=dsg))
    # trend age and progress since the slow sign last changed (point in time)
    age = np.zeros(len(df)); prog = np.zeros(len(df)); start_p = np.nan; start_u = np.nan; a = 0; last = 0
    for i, (pi, di, ui) in enumerate(zip(df.p.values, df.d.values, df.U.values)):
        if di != last or not np.isfinite(start_p):
            a, start_p, start_u, last = 0, pi, ui, di
        else:
            a += 1
        age[i] = a
        prog[i] = di * (pi - start_p) / start_u if start_u and np.isfinite(start_u) and start_u > 0 else np.nan
    df["age"], df["prog"] = age, prog
    for hh in (21, 63, 130):
        df[f"R{hh}"] = df.d * (df.p.shift(-hh) - df.p) / df.U
    df["volr21"] = df.sd.shift(-21) / df.sd
    df["dF5"] = df.d * (df.F - df.F.shift(5))
    df["dFa"] = df.d * df.F
    df["tk"], df["g"], df["y"] = tk, G[tk], df.index.year
    rows.append(df.iloc[300:])
D = pd.concat(rows)
D = D[(D.y >= 2010) & (D.y <= 2022)]
EST = D[(D.age >= 21) & (D.prog >= 1) & (D.d != 0)].dropna(subset=["R21", "R63"])
print("sessions", len(D), "established", len(EST), "share", round(len(EST) / len(D), 3))


def ytest(sub, base, col):
    # bucket mean minus established mean, per year (pooled over markets), t across years
    a = sub.groupby("y")[col].mean()
    b = base.groupby("y")[col].mean()
    x = (a - b).dropna()
    t = x.mean() / (x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 2 and x.std(ddof=1) > 0 else float("nan")
    return x.mean(), t


def table(name, buckets):
    print(f"\n== {name} ==  (R in entry vol units U; excess = bucket minus all established, per year, t across years)")
    print(f"{'bucket':>22} {'n':>7} {'R21':>7} {'R63':>7} {'R130':>7} {'x63':>7} {'t63':>6} {'volr21':>7} {'R63/volr':>8}")
    for lab, m in buckets:
        sub = EST[m]
        if len(sub) < 50:
            print(f"{lab:>22} {len(sub):>7} (too few)")
            continue
        x63, t63 = ytest(sub, EST, "R63")
        print(f"{lab:>22} {len(sub):>7} {sub.R21.mean():+7.3f} {sub.R63.mean():+7.3f} {sub.R130.mean():+7.3f} "
              f"{x63:+7.3f} {t63:+6.2f} {sub.volr21.mean():7.3f} {(sub.R63 / sub.volr21).mean():+8.3f}")


table("A1a fast agreement inside established trends", [
    ("all established", EST.dFa > -99),
    ("d*F >= 1", EST.dFa >= 1), ("0.5 <= d*F < 1", (EST.dFa >= 0.5) & (EST.dFa < 1)),
    ("0 <= d*F < 0.5", (EST.dFa >= 0) & (EST.dFa < 0.5)), ("-0.5 <= d*F < 0", (EST.dFa >= -0.5) & (EST.dFa < 0)),
    ("d*F < -0.5", EST.dFa < -0.5)])
table("A1b 5-session forecast change in trend direction", [
    ("dF5 <= -0.5", EST.dF5 <= -0.5), ("-0.5 < dF5 <= -0.15", (EST.dF5 > -0.5) & (EST.dF5 <= -0.15)),
    ("|dF5| < 0.15", EST.dF5.abs() < 0.15), ("0.15 <= dF5 < 0.5", (EST.dF5 >= 0.15) & (EST.dF5 < 0.5)),
    ("dF5 >= 0.5", EST.dF5 >= 0.5)])
table("A2a progress since slow sign change (U)", [
    ("1-2 U", (EST.prog >= 1) & (EST.prog < 2)), ("2-4 U", (EST.prog >= 2) & (EST.prog < 4)),
    ("4-8 U", (EST.prog >= 4) & (EST.prog < 8)), (">= 8 U", EST.prog >= 8)])
table("A2b age of slow sign (sessions)", [
    ("21-60", (EST.age >= 21) & (EST.age <= 60)), ("61-130", (EST.age > 60) & (EST.age <= 130)),
    ("131-260", (EST.age > 130) & (EST.age <= 260)), ("> 260", EST.age > 260)])
print("\nA1 by class, d*F < 0 minus all established, R63:")
for g in GROUPS:
    s, b = EST[(EST.g == g) & (EST.dFa < 0)], EST[EST.g == g]
    if len(s) > 50:
        print(f"  {g:7s} n {len(s):5d} disagree R63 {s.R63.mean():+.3f} vs all {b.R63.mean():+.3f}")

# A3 contract granularity: contracts held at |F| = 1 under the frozen sizing (10% target vol, 6 groups, IDM ~2)
print("\n== A3 contract granularity at |F| = 1 (2022 and 2016 medians; IDM 2 assumed) ==")
for yr in (2016, 2022):
    out = []
    for K in (1e5, 5e5, 1e6, 1e7):
        n_ = []
        for tk, p in P.items():
            s = p[p.index.year == yr]
            if len(s) < 100:
                continue
            sdp = s.diff().std()
            risk_c = sdp * MULT[tk] * math.sqrt(252)
            a = 1 / (6 * len(GROUPS[G[tk]]))
            n_.append(K * 0.10 * 2.0 * a / risk_c)
        n_ = np.array(n_)
        Fg = np.linspace(0.25, 2, 36)
        err = np.mean([np.mean(np.abs(np.round(n_ * f) - n_ * f) / (n_ * f)) for f in Fg])
        out.append(f"K ${K:,.0f}: median {np.median(n_):.2f} contracts; <1 contract {np.mean(n_ < 1):.0%}; <3 {np.mean(n_ < 3):.0%}; "
                   f"mean rounding error {err:.0%}")
    print(yr, "\n  " + "\n  ".join(out))
