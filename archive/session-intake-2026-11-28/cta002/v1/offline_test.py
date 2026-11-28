import sys, types, math, numpy as np
# load only the pure-python engine part of main.py
src = open('main.py').read()
head = src.split("class CtaBase002V1")[0].replace("from AlgorithmImports import *", "")
g = {}
exec(compile(head, 'engine', 'exec'), g)
Risk, Forecasts, verdict = g['Risk'], g['Forecasts'], g['verdict']
rng = np.random.default_rng(7)
def garch(n, w=0.02, a=0.08, b=0.90):
    h, out = w/(1-a-b), []
    for _ in range(n):
        r = math.sqrt(h)*rng.standard_normal()
        out.append(r); h = w + a*r*r + b*h
    return out
def run(rets, years_per=252):
    R, F = Risk(), Forecasts()
    for i, r in enumerate(rets):
        F.step(r, R, 2009 + i // years_per)
    return F
# 1. GARCH with fast clustering: sigma* should beat slow EWMA at h5
F = run(garch(252*14))
for h in (5, 21):
    yS = {y: a[1]/a[2]-a[0]/a[2] for (y,hh),a in F.acc.items() if hh==h and a[2]>20}
    yH = {y: a[4]/a[5]-a[3]/a[5] for (y,hh),a in F.acc.items() if hh==h and a[5]>20}
    print("GARCH h", h, "S-B:", verdict(yS), "| H-B:", verdict(yH), "| fallbacks", F.fallback)
# 2. iid constant vol (null): S should NOT beat B (noisier), expect REJECTED or INCONCLUSIVE
F = run(list(rng.standard_normal(252*14)))
for h in (5, 21):
    yS = {y: a[1]/a[2]-a[0]/a[2] for (y,hh),a in F.acc.items() if hh==h and a[2]>20}
    print("IID   h", h, "S-B:", verdict(yS))
# 3. look-ahead: forecasts made up to cut must be identical when the future is scrambled
x = garch(3000); y = x[:2000] + list(rng.standard_normal(1000)*5)
R1, F1, R2, F2 = Risk(), Forecasts(), Risk(), Forecasts()
s1, s2 = [], []
for i in range(3000):
    F1.step(x[i], R1, 2009+i//252); F2.step(y[i], R2, 2009+i//252)
    if i < 2000:
        s1.append((R1.star(), R1.vb, R1.adverse(1), F1.beta[21] is None or tuple(np.round(F1.beta[21],12))))
        s2.append((R2.star(), R2.vb, R2.adverse(1), F2.beta[21] is None or tuple(np.round(F2.beta[21],12))))
print("no look-ahead (states identical before cut):", s1 == s2)
# 4. adverse vol reacts to down moves only
R = Risk()
for r in [0.5]*50: R.update(r)
up_only = R.adverse(1); R2 = Risk()
for r in [-0.5]*50: R2.update(r)
print("adverse for a long: after only up moves", round(up_only,4), "(falls back to sigma*", round(R.star(),4), "); after only down moves", round(R2.adverse(1),4))
# 5. positive control: volatility jumps in spells (fast regime changes) -> sigma* should beat the slow EWMA
def spells(n):
    out, vol, left = [], 1.0, 0
    for _ in range(n):
        if left == 0:
            vol = rng.choice([0.6, 1.0, 2.5], p=[0.4, 0.4, 0.2]); left = int(rng.integers(10, 40))
        left -= 1; out.append(vol * rng.standard_normal())
    return out
F = run(spells(252*14))
for h in (5, 21):
    yS = {y: a[1]/a[2]-a[0]/a[2] for (y,hh),a in F.acc.items() if hh==h and a[2]>20}
    yH = {y: a[4]/a[5]-a[3]/a[5] for (y,hh),a in F.acc.items() if hh==h and a[5]>20}
    print("SPELLS h", h, "S-B:", verdict(yS), "| H-B:", verdict(yH))
