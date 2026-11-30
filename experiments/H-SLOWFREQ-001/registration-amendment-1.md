# H-SLOWFREQ-001 amendment 1 (committed 2026-11-30, before any run; window W1 still unread)

Implementation details fixed before running, so none of them can be chosen from results.
1. Harness: src/main_sf.py = evaluation harness R2 (main ck 213660460) with switches SF_SIGNAL, SF_FREQ, SF_HOLD,
   SF_CONSTRUCT, SF_SCALAR, SF_RISKX (defaults reproduce R2 exactly). Leading documentation comments removed to stay under
   QC's 64,000 character file limit. wplib unchanged (ck 173536243). main_sf ck 179420756, 54,374 chars.
2. Faithfulness check before W1: main_sf with default switches runs the Stage B A2-D configuration (already inspected)
   and must reproduce BD2's final equity 15,628,779.50 and fees 714,396.79 exactly. No new information is read.
3. Arms: M1 = TS12M, MONTHLY signal, MONTHLY hold, CLASS construction. M2 = TS12M, MONTHLY, MONTHLY, EQUAL. M3 = TS12M,
   MONTHLY signal, DAILY hold (daily resizing with the 10% buffer). D1 = TS12M, DAILY, DAILY, CLASS. A = A2D-v1 policy
   with default switches (= frozen logic). All arms POLICY BASE ENTRY F0 except A (POLICY A2D).
4. Mandatory daily risk management in the monthly-hold arms (M1, M2): a held position is changed between monthly
   decisions only if it is beyond the notional cap, if the roll or expiry rules force it, or if held contracts exceed
   SF_RISKX = 1.5 times the current target (risk overshoot from volatility rising). Positions below target are not
   topped up between decisions. 1.5 is set here, not tuned.
5. M2 scalar: SF_SCALAR is set from one calibration run of M2 with SF_SCALAR 1.0 on 2009-06 to 2022-12 (inspected data):
   SF_SCALAR = 0.10 / realised annual vol of that run. Used unchanged in W1.
6. W1 run: START 2007-01-01, END 2009-05-31, report window from 2008-01-02. A market trades only once it has 261
   sessions of history (lookback) and 120 risk observations, so first decisions fall in January 2008 or later for
   markets whose QC data begin 2007-01-03, and later for any market with shorter history. Each market's first signal
   date is reported ("Z sf first") and disclosed with the results.
7. Each arm runs twice in W1 with different report groups (OUT 4: trade and cost tables; OUT 6: risk, margin,
   concentration). Equity must be identical between the two runs of an arm.
8. Execution sensitivity (EX-001): the native runs use the harness execution (next regular-session open plus 1 tick).
   An overnight-fill sensitivity is a separate, later research-node estimate and does not enter the decision rule.
