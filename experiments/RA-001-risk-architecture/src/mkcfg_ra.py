# wpcfg.py for the RA research harness (RA-001 and CE-002). Base: the shadow runner cfg (same universe, roll rules,
# costs), POLICY BASE, daily decisions, SF switches at their defaults (SF1 reproduces the evaluation harness), OUT 6.
import json, sys
U = {"MARKETS": {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
                 "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]},
     "PHYSICAL": ["ags", "metals", "rates"],
     "CYCLE": {"ES": [3, 6, 9, 12], "NQ": [3, 6, 9, 12], "RTY": [3, 6, 9, 12], "NKD": [3, 6, 9, 12], "ZT": [3, 6, 9, 12],
               "ZF": [3, 6, 9, 12], "ZN": [3, 6, 9, 12], "ZB": [3, 6, 9, 12], "6E": [3, 6, 9, 12], "6J": [3, 6, 9, 12],
               "6B": [3, 6, 9, 12], "6A": [3, 6, 9, 12], "GC": [2, 4, 6, 8, 10, 12], "SI": [3, 5, 7, 9, 12],
               "HG": [3, 5, 7, 9, 12], "CL": list(range(1, 13)), "NG": list(range(1, 13)), "ZW": [3, 5, 7, 9, 12],
               "ZC": [3, 5, 7, 9, 12], "ZS": [1, 3, 5, 7, 11]},
     "NEXT": ["CL", "NG"]}


def cfg(arm, capital, start=(2009, 6, 1), end=(2026, 10, 31), yr1=2026, extra=None):
    L = [f"# WuPhase RA research cfg (arm {arm}, capital {capital})", 'POLICY = "BASE"', "LVL = 1.0", "FLOOR = 0.5", "OUT = 6",
         "BASE_COHORT = []", 'ENTRY = "F0"', "QTH = 0.5", 'REBAL = "DAILY"', "REBAL_DOW = None", "GUARD = False",
         "COST_MULT = 1.0", "ROLL_MULT = 1.0", f"START, END = {tuple(start)}, {tuple(end)}",
         f"YR0, YR1, HALF_SPLIT = 2010, {yr1}, 2016", "REPORT_FROM = None",
         "MARKETS = " + json.dumps(U["MARKETS"]), "PHYSICAL = set(" + json.dumps(U["PHYSICAL"]) + ")",
         "CYCLE = " + json.dumps(U["CYCLE"]), "NEXT_MONTH_CONTRACT = set(" + json.dumps(U["NEXT"]) + ")",
         'SF_SIGNAL = "MAIN"', 'SF_FREQ = "DAILY"', 'SF_HOLD = "DAILY"', 'SF_CONSTRUCT = "CLASS"', "SF_SCALAR = 1.0",
         "SF_RISKX = 1.5", f'RA_ARM = "{arm}"', f"RA_CAPITAL = {capital}"] + (extra or [])
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    print(cfg(sys.argv[1], int(sys.argv[2])), end="")
