# SIMPLE-001 arm configs (s1cfg.py per arm). Combined arms are added after the standalone runs by the registered rule.
import json
ARMS = {}
for u in "AB":
    for r, t in [(0.0025, "025"), (0.005, "050"), (0.01, "100"), (0.02, "200")]:
        ARMS[f"S-{u}-{t}"] = dict(UNIV=u, RISK=r, CE_TV=0.0)
ARMS["CE-P"] = dict(UNIV="A", RISK=0.0, CE_TV=0.10)
ARMS["SMOKE"] = dict(UNIV="B", RISK=0.01, CE_TV=0.10, END=(2011, 12, 31))


def cfg(name, a):
    end = a.get("END", (2026, 10, 31))
    return (f"# SIMPLE-001 cfg {name}\nARM = \"{name}\"\nUNIV = \"{a['UNIV']}\"\nRISK = {a['RISK']!r}\nCE_TV = {a['CE_TV']!r}\n"
            f"START = (2009, 6, 1)\nEND = {end!r}\n")


def ck(t):
    h = 0
    for i, ch in enumerate(t):
        h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
    return h


if __name__ == "__main__":
    out = {k: cfg(k, a) for k, a in ARMS.items()}
    json.dump(out, open("s1cfgs.json", "w"), indent=1)
    for f in ("main.py", "s1stats.py"):
        t = open(f).read()
        print(f, len(t), ck(t))
    for k, v in out.items():
        print(k, ck(v))
