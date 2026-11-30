# SB-008 cells 20 and 21 (drift controls). Cell 20 used a trailing 750-session drift that OVERLAPS the 250-session
# signal window; it removes the momentum signal itself, so its uniformly negative "adjusted" results are an artefact and
# are not reported as findings. Cell 21 is the corrected control.
dr2 = {}
for tk, (r, sig) in SIG.items():
    r = r.dropna(); dr2[tk] = r.shift(250).rolling(500, min_periods=250).mean()   # sessions t-750 .. t-251 only
X['drift2'] = [dr2[t].asof(d) for t, d in zip(X.tk, X.d)]
X['R60adj2'] = X.R60 - X.S * X.drift2 * 60 / math.sqrt(60)
for st in ['bull aligned', 'bear aligned', 'fast-up in slow-down', 'fast-down in slow-up']:
    D = X[(X.state == st) & X.drift2.notna()]
    print(f'{st:22s} R60 {cl(D, "R60")} adj2 {cl(D, "R60adj2")} | 10-22 {cl(D[D.era == "10-22"], "R60adj2")} | 23-26 {cl(D[D.era == "23-26"], "R60adj2")}')
