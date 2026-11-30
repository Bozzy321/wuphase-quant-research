# Generates the EVAL harness wpcfg.py exactly as the browser helper __mkev does (byte-identical; verify by ck).
import json
import sys

UNIV = json.load(open(__file__.replace("mkev.py", "universes_js.json")))
ERA = {"DISC": dict(START="(2009, 6, 1)", END="(2022, 12, 31)", YR="2010, 2022, 2016", RF="None"),
       "B": dict(START="(2009, 6, 1)", END="(2026, 10, 31)", YR="2023, 2026, 2025", RF="(2023, 1, 1)")}


def js(o):
    return json.dumps(o, separators=(",", ":"))


def mkev(u, era, POLICY="A2D", OUT=4, REBAL="DAILY", COST_MULT="1.0", ROLL_MULT="1.0"):
    U, E = UNIV[u], ERA[era]
    return "\n".join([
        f"# WuPhase CTA EVAL harness cfg (generated; universe {u}, era {era})",
        f'POLICY = "{POLICY}"', "LVL = 1.0", "FLOOR = 0.5", f"OUT = {OUT}", "BASE_COHORT = []", 'ENTRY = "F0"', "QTH = 0.5",
        f'REBAL = "{REBAL}"', "REBAL_DOW = None", "GUARD = False", f"COST_MULT = {COST_MULT}", f"ROLL_MULT = {ROLL_MULT}",
        f"START, END = {E['START']}, {E['END']}", f"YR0, YR1, HALF_SPLIT = {E['YR']}", f"REPORT_FROM = {E['RF']}",
        f"MARKETS = {js(U['MARKETS'])}", f"PHYSICAL = set({js(U['PHYSICAL'])})", f"CYCLE = {js(U['CYCLE'])}",
        f"NEXT_MONTH_CONTRACT = set({js(U['NEXT'])})", ""])


if __name__ == "__main__":
    print(mkev(*sys.argv[1:3]))
