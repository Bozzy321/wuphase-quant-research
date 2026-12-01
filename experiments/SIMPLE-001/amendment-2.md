# SIMPLE-001 amendment 2 (2026-12-01, before any native SIMPLE-001 run completed): native queue cut

Instruction from the coordinator (keep the single backtest node for the frontier): native runs are cut to SMOKE (code
check, 2009-06 to 2011-12), the registered-selected arm and COMBO. No rule or parameter changes.
* Selection: applied to the research-node estimate (results-node.md): highest r with P(DD 50% in 5y) below 5% is 1.0% in
  both universes; B has the lower probability, so S* = S-B-100. The other seven arms are covered by the research-node
  estimate only (no native confirmation).
* CE-P (the CE-M1 port code check) and CE-VS are not run natively. COMBO therefore uses v_CE = 10.10%, CE-M1-R0's
  published realised vol (CE-002), in place of CE-P's, and v_S = the realised vol of the native S-B-100 run. COMBO:
  universe B, SIMPLE sleeve r = 1.0% / sqrt(2), CE sleeve target 10% x (v_S / 10.10%) / sqrt(2). Because the CE port is
  not checked against CE-M1-R0, every COMBO number is labelled "against the unchecked CE-M1 proxy". CE-VS is reported
  only as returns scaling of CE-M1-R0 (approximate).
