# wpcfg.py for the CE-002 harness: RA cfg (arm R0 sizing) with the ten micro contracts added to their parents' asset
# classes (same contract cycles and roll rules as the parent), CE_MODE CAP (eligibility rule) or REF (no filter), and
# the forecast (BASE multi-speed, or M1: 12-month sign, monthly decisions and monthly hold, as in H-SLOWFREQ-001).
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "RA-001-risk-architecture", "src"))
from mkcfg_ra import cfg as racfg, U
MICRO = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC",
         "SI": "SIL", "CL": "MCL"}


def cfg(mode, capital, forecast="BASE"):
    c = racfg("R0", capital)
    mk = {g: L + [MICRO[t] for t in L if t in MICRO] for g, L in U["MARKETS"].items()}
    cy = dict(U["CYCLE"])
    for p, m in MICRO.items():
        cy[m] = U["CYCLE"][p]
    c = c.replace("MARKETS = " + json.dumps(U["MARKETS"]), "MARKETS = " + json.dumps(mk))
    c = c.replace("CYCLE = " + json.dumps(U["CYCLE"]), "CYCLE = " + json.dumps(cy))
    c = c.replace('NEXT_MONTH_CONTRACT = set(["CL", "NG"])', 'NEXT_MONTH_CONTRACT = set(["CL", "NG", "MCL"])')
    c = c.replace("# WuPhase RA research cfg (arm R0,", f"# WuPhase CE-002 cfg (mode {mode}, forecast {forecast},")
    if forecast == "M1":
        c = c.replace('SF_SIGNAL = "MAIN"', 'SF_SIGNAL = "TS12M"').replace('SF_FREQ = "DAILY"', 'SF_FREQ = "MONTHLY"')
        c = c.replace('SF_HOLD = "DAILY"', 'SF_HOLD = "MONTHLY"')
    assert "MES" in c and "MCL" in c
    return c + f'CE_MODE = "{mode}"\n'


if __name__ == "__main__":
    def ck(s):
        h = 0
        for i, ch in enumerate(s):
            h = (h + ord(ch) * ((i % 97) + 1)) % 1000000007
        return h
    out = {}
    for fc in ("BASE", "M1"):
        for cap in (1000000, 100000, 250000, 500000):
            k = f"CAP_{fc}_{cap}"
            out[k] = cfg("CAP", cap, fc)
        out[f"REF_{fc}_1000000"] = cfg("REF", 1000000, fc)
    json.dump({k: dict(cfg=v, ck=ck(v)) for k, v in out.items()}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ce_cfgs.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, ck(v), len(v))
