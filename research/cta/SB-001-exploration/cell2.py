# cell 2: re-emit SB-001 tables into a file in the project folder (outputs were not rendered in the editor)
import io, contextlib, os
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print("markets", len(P), "sessions", len(D), "established", len(EST), "share", round(len(EST) / len(D), 3))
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
    print("\nA1 by class, d*F < 0 vs all established, R63:")
    for g in GROUPS:
        s, b = EST[(EST.g == g) & (EST.dFa < 0)], EST[EST.g == g]
        if len(s) > 50:
            print(f"  {g:7s} n {len(s):5d} disagree R63 {s.R63.mean():+.3f} vs all {b.R63.mean():+.3f}")
    print("\n== A3 contract granularity at |F| = 1 (IDM 2 assumed) ==")
    for yr in (2016, 2022):
        out = []
        for K in (1e5, 5e5, 1e6, 1e7):
            n_ = []
            for tk, p in P.items():
                s = p[p.index.year == yr]
                if len(s) < 100:
                    continue
                risk_c = s.diff().std() * MULT[tk] * math.sqrt(252)
                n_.append(K * 0.10 * 2.0 * (1 / (6 * len(GROUPS[G[tk]]))) / risk_c)
            n_ = np.array(n_)
            Fg = np.linspace(0.25, 2, 36)
            err = np.mean([np.mean(np.abs(np.round(n_ * f) - n_ * f) / (n_ * f)) for f in Fg])
            out.append(f"K {K:,.0f}: median {np.median(n_):.2f} contracts; <1 {np.mean(n_ < 1):.0%}; <3 {np.mean(n_ < 3):.0%}; rounding error {err:.0%}")
        print(yr, "\n  " + "\n  ".join(out))
SB001_OUT = buf.getvalue()
with open("sb001_out.txt", "w") as fh:
    fh.write(SB001_OUT)
print(os.getcwd(), len(SB001_OUT))
print(SB001_OUT)
