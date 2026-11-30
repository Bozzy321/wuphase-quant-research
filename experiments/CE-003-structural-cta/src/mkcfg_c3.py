# wpcfg.py for CE-003. CE-M1-R0 is CE-002's CAP M1 1M cfg unchanged (ck 4336234). CE-M1-R1 changes RA_ARM to R1.
# CE-M3-R1 also changes SF_HOLD to DAILY (monthly signal, daily resizing with the 10% buffer: M3 of H-SLOWFREQ-001).
# STRESS variants (cost stress reruns, if run) set COST_MULT and ROLL_MULT; nothing else differs.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(D, "..", "..", "CE-002-capital-portfolios", "src"))
from mkcfg_ce import cfg as cecfg


def ck(s):
    h = 0
    for i, ch in enumerate(s):
        h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
    return h


def cfg(arm, cost=1):
    c = cecfg("CAP", 1000000, "M1")
    if arm == "CE-M1-R0":
        pass
    elif arm == "CE-M1-R1":
        c = c.replace('RA_ARM = "R0"', 'RA_ARM = "R1"')
    elif arm == "CE-M3-R1":
        c = c.replace('RA_ARM = "R0"', 'RA_ARM = "R1"').replace('SF_HOLD = "MONTHLY"', 'SF_HOLD = "DAILY"')
    else:
        raise SystemExit(arm)
    if cost != 1:
        c = c.replace("COST_MULT = 1.0", f"COST_MULT = {cost:.1f}").replace("ROLL_MULT = 1.0", f"ROLL_MULT = {cost:.1f}")
    return c


if __name__ == "__main__":
    out = {a: cfg(a) for a in ("CE-M1-R0", "CE-M1-R1", "CE-M3-R1")}
    json.dump({k: dict(cfg=v, ck=ck(v)) for k, v in out.items()}, open(os.path.join(D, "c3_cfgs.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, ck(v), len(v))
