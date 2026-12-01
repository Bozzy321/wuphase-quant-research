# FRONTIER-001 research-node ESTIMATE, part 2: one-at-a-time control removals at matched ex-ante risk (registration
# section 2). Runs in the fr001.ipynb kernel after fr_rn.py (reuses its arrays). Result text in FR_OUT2 (o_fr002.py).
# Controls: IDM cap (2.5 -> none), notional cap (2x -> none), overshoot rule (M1 monthly hold resize above 1.5x -> none),
# hold (M1 monthly hold -> daily resize with buffer), R1 sizing (instead of R0), forecast cap (BASE 2 -> none), buffer
# (BASE 10% -> 0). Re-match: if mean ex-ante held risk differs from the baseline's by more than 3%, rerun once at
# TV = 0.10 x H_base / H_cf. Measures: CAGR, vol, Sharpe, maxDD, Calmar, monthly skew, worst 12m, costs, B1/B2 50%
# drawdown risk, and exceptional winners: the arm's own top 5% holding spells (share of positive spell P&L, kept share
# = final / peak).
import math
import numpy as np

FBU = np.full((T, NM), np.nan)
for t_ in TK:
    j = J[t_]
    df = FRD[t_]["df"]
    df = df[df.index >= pd.Timestamp(START)]
    m = FRD[t_]["mult"]
    dcd = df["dc"].fillna(0.0).values * m
    vb, v = np.zeros(len(df)), None
    for i, x in enumerate(dcd):
        q = x * x
        v = q if v is None else (1 - 1 / 61.0) * v + q / 61.0
        vb[i] = v
    c = df["close"].values
    sdp = np.sqrt(vb) / m
    fb = np.full(len(df), np.nan)
    for i in range(261, len(df)):
        if vb[i] > 0:
            fb[i] = SCALE_MAIN * float(np.mean([(c[i] - c[i - h]) / (sdp[i] * math.sqrt(h)) for h in SPEEDS]))
    ix = cal.get_indexer(df.index)
    g = ix >= 0
    FBU[ix[g], j] = fb[g]
FBU = ff(FBU)
for mk, p in PAR.items():
    if mk in J and p in J:
        FBU[:, J[mk]] = FBU[:, J[p]]


def units2(fam, idmcap=2.5, fcap=True, r1=False):
    Fsrc = F_M1 if fam == "M1" else (F_B if fcap else FBU)
    U = np.zeros((T, NM)); U1 = np.zeros((T, NM)); Fm = None
    for t in range(T):
        if fam == "M1":
            if first[t] or Fm is None:
                Fm = Fsrc[t].copy()
            Ft = Fm
        else:
            Ft = Fsrc[t]
        keys = [k for k in ACTD[t] if Ft[J[k]] == Ft[J[k]] and SD[t, J[k]] > 0 and PX[t, J[k]] == PX[t, J[k]]]
        if not keys:
            continue
        idx = [J[k] for k in keys]
        a = weights(keys)
        av = np.array([a[k] for k in keys])
        F = Ft[idx]
        C = corr(t, idx)
        if C is None:
            C = np.eye(len(idx))
        if r1:
            d = av * F
            q = math.sqrt(max(float(d @ C @ d), 0))
            mF = min(float(np.mean(np.abs(F))), 2.0)
            k_ = mF / q if q > 0 else 0.0
            U[t, idx] = k_ * d / math.sqrt(252) / SD[t, idx]
            U1[t, idx] = k_ * av / math.sqrt(252) / SD[t, idx]
        else:
            xh = av * np.sign(F)
            pv = math.sqrt(max(float(xh @ C @ xh), 0))
            idm = min(idmcap, 1 / pv) if pv > 0 else 1.0
            U[t, idx] = av * F * idm / math.sqrt(252) / SD[t, idx]
            U1[t, idx] = av * idm / math.sqrt(252) / SD[t, idx]
    return U, U1


def sim2(fam, U, U1, tv, ncap=2.0, ovx=False, hold="M", buf=0.10):
    E = 1e6
    eq = np.zeros(T); cost = 0.0; pos = np.zeros(NM); H = np.zeros(T); PN = np.zeros((T, NM)); HP = np.zeros((T, NM))
    for t in range(T):
        if t > 0:
            pn = pos * DC[t]
            PN[t] = pn
            E += float(pn.sum())
            rl = RL[t] & (pos != 0)
            if rl.any():
                c_ = 2 * np.abs(pos[rl]) * (tick[rl] * mult[rl] + fee[rl])
                PN[t, rl] -= c_
                E -= float(c_.sum()); cost += float(c_.sum())
        cap = np.where(PX[t] > 0, ncap * E / (np.abs(PX[t]) * mult), 0.0) if ncap else np.full(NM, np.inf)
        tgt = np.clip(tv * E * U[t], -cap, cap)
        n1 = np.minimum(tv * E * U1[t], cap)
        want = np.round(tgt)
        new = pos.copy()
        for j in np.where((want != pos))[0]:
            cur, w = pos[j], want[j]
            if fam == "M1" and hold == "M" and not first[t] and cur != 0 and w != 0 and np.sign(w) == np.sign(cur) \
                    and abs(cur) <= cap[j] and (ovx or abs(cur) <= 1.5 * abs(w)):
                continue
            if abs(tgt[j] - cur) > max(buf * n1[j], 0.5):
                new[j] = w
        d = np.abs(new - pos)
        if d.any():
            c_ = d * (tick * mult + fee)
            PN[t] -= c_
            E -= float(c_.sum()); cost += float(c_.sum())
        eq[t] = E
        pos = new
        HP[t] = pos
        if E < 1e4:   # ruin: equity below 1% of start; the run stops and stays at that level
            eq[t:] = max(E, 1.0)
            break
        idx = np.where(pos != 0)[0]
        if len(idx) and E > 0:
            h = pos[idx] * SD[t, idx]
            C = corr(t, list(idx)) if len(idx) > 1 else np.eye(1)
            if C is None:
                C = np.eye(len(idx))
            H[t] = math.sqrt(max(float(h @ C @ h), 0)) * math.sqrt(252) / E
    return eq, cost, H, PN, HP


def winners(PN, HP, i0):
    sp = []
    for j in range(NM):
        s, sg, acc, pk = None, 0, 0.0, 0.0
        for t in range(i0, T):
            x = int(np.sign(HP[t - 1, j])) if t > 0 else 0
            if s is not None and x != sg:
                acc += PN[t, j]
                pk = max(pk, acc)
                sp.append((acc, pk))
                s = None
            if s is None and x != 0:
                s, sg, acc, pk = t, x, 0.0, 0.0
            if s is not None:
                acc += PN[t, j]
                pk = max(pk, acc)
        if s is not None:
            sp.append((acc, pk))
    sp.sort(key=lambda x: -x[0])
    k = max(1, int(math.ceil(0.05 * len(sp))))
    top = sp[:k]
    pos_ = sum(x[0] for x in sp if x[0] > 0)
    return len(sp), sum(x[0] for x in top) / max(pos_, 1), sum(x[0] for x in top) / max(sum(x[1] for x in top), 1)


def bootp(mr, shock):
    rng = np.random.default_rng(1)
    L, n = 120, 4000
    st = rng.integers(0, len(mr) - 11, size=(n, 10))
    P = mr[(st[:, :, None] + np.arange(12)[None, None, :]).reshape(n, -1)]
    if shock:
        mu = mr.mean()
        w0 = rng.integers(0, L - 23, size=n)
        for i in range(n):
            P[i, w0[i]:w0[i] + 24] = mu + 2 * (P[i, w0[i]:w0[i] + 24] - mu)
    W = np.cumprod(1 + np.maximum(P, -0.999), axis=1)
    dd = (W / np.maximum.accumulate(np.maximum(W, 1), axis=1) - 1).min(axis=1)
    return 100 * float(np.mean(dd <= -0.5))


def summ(nm, eq, cost, H, PN, HP, tv):
    i0 = int(np.argmax(H > 0))
    E = eq[i0:]; D = cal[i0:]
    r = E[1:] / E[:-1] - 1
    n = len(r)
    cg = 100 * ((E[-1] / E[0]) ** (252 / n) - 1)
    dd = E / np.maximum.accumulate(E) - 1
    uw, best = 0, 0
    for x in dd:
        uw = uw + 1 if x < 0 else 0
        best = max(best, uw)
    me = pd.Series(E, index=D).groupby(D.to_period("M")).last().values
    mr = np.r_[me[0] / E[0] - 1, me[1:] / me[:-1] - 1]
    x = mr - mr.mean()
    cm = np.r_[0, np.cumsum(np.log1p(mr))]
    w12 = 100 * (math.exp(float((cm[12:] - cm[:-12]).min())) - 1)
    ns, sh5, kept = winners(PN, HP, i0)
    return (f"{nm} TV {tv:.4f} H {100 * H[i0:].mean():.2f}% CAGR {cg:+.2f} vol {100 * r.std() * math.sqrt(252):.2f} Sh {r.mean() / r.std() * math.sqrt(252):.2f} "
            f"DD {100 * dd.min():.1f} Cal {cg / (-100 * dd.min()):.2f} uw {best} sk {float((x ** 3).mean() / x.std() ** 3):+.2f} w12 {w12:+.1f} "
            f"cost {100 * cost / (n / 252) / E.mean():.2f} B1 {bootp(mr, False):.1f} B2 {bootp(mr, True):.1f} spells {ns} top5 {sh5:.2f} kept {kept:.2f}"), H[i0:].mean()


ARMS2 = [("M1-BASE", "M1", {}, {}), ("M1-IDMX", "M1", dict(idmcap=1e9), {}), ("M1-NCX", "M1", {}, dict(ncap=0)),
         ("M1-OVX", "M1", {}, dict(ovx=True)), ("M1-HD", "M1", {}, dict(hold="D")), ("M1-R1", "M1", dict(r1=True), {}),
         ("B-BASE", "B", {}, {}), ("B-FCX", "B", dict(fcap=False), {}), ("B-IDMX", "B", dict(idmcap=1e9), {}),
         ("B-NCX", "B", {}, dict(ncap=0)), ("B-BUF0", "B", {}, dict(buf=0.0)), ("B-R1", "B", dict(r1=True), {})]
out2, HB = ["FR research-node ESTIMATE part 2: control removals (H = mean ex-ante held risk; B1/B2 = P(DD>=50%) in 120 months, %)"], {}
for nm, fam, ua, sa in ARMS2:
    U, U1 = units2(fam, **ua)
    line, h = summ(nm, *sim2(fam, U, U1, 0.10, **sa), 0.10)
    out2.append(line)
    if nm.endswith("BASE"):
        HB[fam] = h
    elif abs(h / HB[fam] - 1) > 0.03:
        tv = round(0.10 * HB[fam] / h, 4)
        line, h2 = summ(nm + "@", *sim2(fam, U, U1, tv, **sa), tv)
        out2.append(line)
FR_OUT2 = "\n".join(out2)
print(FR_OUT2)
