# Generates wpcfg.py for the H-SLOWFREQ-001 harness: the evaluation cfg (mkev) plus the SF switches and window.
import sys
sys.path.insert(0, "/home/claude/work/wuphase-quant-research/validation/A2D-v1-EVAL/src")
from mkev import mkev

ARMS = {  # SF_SIGNAL, SF_FREQ, SF_HOLD, SF_CONSTRUCT, POLICY
    "M1": ("TS12M", "MONTHLY", "MONTHLY", "CLASS", "BASE"),
    "M2": ("TS12M", "MONTHLY", "MONTHLY", "EQUAL", "BASE"),
    "M3": ("TS12M", "MONTHLY", "DAILY", "CLASS", "BASE"),
    "D1": ("TS12M", "DAILY", "DAILY", "CLASS", "BASE"),
    "A": ("MAIN", "DAILY", "DAILY", "CLASS", "A2D"),
}
WIN = {"W1": ("(2007, 1, 1)", "(2009, 5, 31)", "2008, 2009, 2009", "(2008, 1, 2)"),
       "CAL": ("(2009, 6, 1)", "(2022, 12, 31)", "2010, 2022, 2016", "None"),
       "B": None}


def mksf(arm, win, out, scalar="1.0", riskx="1.5"):
    sig, freq, hold, cons, pol = ARMS[arm]
    era = "B" if win == "B" else "DISC"
    c = mkev("DISC", era, POLICY=pol, OUT=out)
    if WIN.get(win):
        st, en, yr, rf = WIN[win]
        c = c.replace("START, END = (2009, 6, 1), (2022, 12, 31)", f"START, END = {st}, {en}")
        c = c.replace("YR0, YR1, HALF_SPLIT = 2010, 2022, 2016", f"YR0, YR1, HALF_SPLIT = {yr}")
        c = c.replace("REPORT_FROM = None", f"REPORT_FROM = {rf}")
    c = c.replace("# WuPhase CTA EVAL harness cfg (generated; universe DISC, era", f"# WuPhase H-SLOWFREQ-001 cfg arm {arm} window {win} (universe DISC, era")
    return c + (f'SF_SIGNAL = "{sig}"\nSF_FREQ = "{freq}"\nSF_HOLD = "{hold}"\nSF_CONSTRUCT = "{cons}"\n'
                f"SF_SCALAR = {scalar}\nSF_RISKX = {riskx}\n")


if __name__ == "__main__":
    print(mksf(*sys.argv[1:4]))
