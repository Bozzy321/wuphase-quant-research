# WuPhase CTA-LIFE L2 run knobs (edited per run)
POLICY = "BASE"                 # BASE (corrected multi-horizon) | A1a | A1b | A2D | A2S | A2DS | A3 (= A1b + A2DS)
LVL = 1.0                       # probation and graduation level in fixed-at-entry monthly vol units (sensitivity 0.5, 2.0)
FLOOR = 0.5                     # established hold floor in forecast units (A2D, A2DS)
OUT = 0                         # output part: 1 entry study, 2 lifecycle attribution, 3 mature winners + cohort, 4 policy summary
BASE_COHORT = []                # fixed baseline top-5% cohort: (market, entry yyyymmdd, exit yyyymmdd, base window P&L), filled from the BASE run
ENTRY = "F0"                    # F0 original entry | Q05 entry qualification (see wplib L3 protocol)
QTH = 0.5                       # qualification level (fixed; no other value is run)
REBAL = "DAILY"                 # DAILY original | WEEKLY discretionary resizing of established positions on the first decision of each week
REBAL_DOW = None                # None: first decision of each ISO week (frozen); 1..4 = first decision on/after Tue..Fri (robustness only)
GUARD = False                   # True: weekly + ex-ante risk guard (CTA-WEEKLY-RISK-001 W2)
COST_MULT = 1.0                 # slippage ticks multiple on trades (CTA-COST-STRESS-001)
ROLL_MULT = 1.0                 # slippage ticks multiple on roll legs (CTA-COST-STRESS-001)
