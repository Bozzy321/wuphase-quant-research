# wpcfg.py for FRONTIER-001. Family M1 = CE-003 CE-M1-R0 cfg (ck 4336234, identical to CE-002 CAP M1 1M); family BASE =
# CE-002 CAP_BASE_1000000 cfg (the multi-speed blend at 1M on the same eligible set); A2D = BASE cfg with POLICY "A2D"
# (lifecycle only). FR keys appended; at FR_TV 0.10 with the default controls the risk settings equal CE-002/CE-003.
# Usage: python3 mkcfg_fr.py [ARM=TV ...] (extra arms with a re-matched vol target, e.g. M1-IDMX=0.0952)
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
X = os.path.abspath(os.path.join(D, "..", ".."))


def ck(s):
    h = 0
    for i, ch in enumerate(s):
        h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
    return h


M1 = json.load(open(os.path.join(X, "CE-003-structural-cta/src/c3_cfgs.json")))["CE-M1-R0"]["cfg"]
BASE = json.load(open(os.path.join(X, "CE-002-capital-portfolios/src/ce_cfgs.json")))["CAP_BASE_1000000"]["cfg"]
DEF = dict(FR_TV="0.10", FR_CLIP="2.0", FR_IDMCAP="2.5", FR_NOTIONAL="2.0", FR_BUFFER="0.10", FR_MARGIN_LIM="0.50",
           FR_FXMASK="None")
CF = {"IDMX": ("FR_IDMCAP", "1e9"), "NCX": ("FR_NOTIONAL", "1e9"), "FCX": ("FR_CLIP", "1e9"), "BUF0": ("FR_BUFFER", "0.0")}


def rep1(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b)


def cfg(arm, tv=None):
    fam, *rest = arm.split("-")
    c = {"M1": M1, "B": BASE, "A2D": rep1(BASE, 'POLICY = "BASE"', 'POLICY = "A2D"')}[fam]
    d = dict(DEF)
    for r in rest:
        if r.startswith("TV"):
            d["FR_TV"] = f"0.{r[2:]}"
        elif r in CF:
            d[CF[r][0]] = CF[r][1]
        elif r == "OVX":
            c = rep1(c, "SF_RISKX = 1.5", "SF_RISKX = 1e9")
        elif r == "HD":
            c = rep1(c, 'SF_HOLD = "MONTHLY"', 'SF_HOLD = "DAILY"')
        elif r == "R1":
            c = rep1(c, 'RA_ARM = "R0"', 'RA_ARM = "R1"')
        elif r == "FXM":
            d["FR_FXMASK"] = "(2017, 3, 1)"
        else:
            raise SystemExit(arm)
    if tv is not None:
        d["FR_TV"] = tv
    c = c.replace("# WuPhase CE-002 cfg", f"# WuPhase FRONTIER-001 cfg {arm} (from CE-002 cfg)")
    return c + "".join(f"{k} = {v}\n" for k, v in d.items())


ARMS = ([f"M1-TV{t}" for t in ("05", "10", "15", "20", "25", "30")] + [f"B-TV{t}" for t in ("05", "10", "15", "20", "25", "30")]
        + ["M1-IDMX", "M1-NCX", "M1-OVX", "M1-HD", "M1-R1", "B-FCX", "B-IDMX", "B-NCX", "B-BUF0", "B-R1", "A2D-TV10"])

if __name__ == "__main__":
    p = os.path.join(D, "fr_cfgs.json")
    out = json.load(open(p)) if os.path.exists(p) else {}
    for a in ARMS:
        for x in (a, a + "-FXM"):
            if x not in out:
                c = cfg(x)
                out[x] = dict(cfg=c, ck=ck(c))
    for e in sys.argv[1:]:
        a, tv = e.split("=")
        nm = f"{a}@{tv}"
        c = cfg(a, tv)
        out[nm] = dict(cfg=c, ck=ck(c))
    json.dump(out, open(p, "w"), indent=1)
    for k, v in out.items():
        print(k, v["ck"], len(v["cfg"]))
