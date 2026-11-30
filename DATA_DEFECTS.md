# Data-defect register

| ID | Found | Defect | Evidence | Affected | Treatment |
|---|---|---|---|---|---|
| DD-001 | 2026-10-27 | QuantConnect JPY futures quoted 100x too large for about 18 months | CTA-BASE-001 builds 1-7 (chat record) | CTA-BASE-001 builds before the unit repair | point-in-time unit repair against same-day spot (build 8) |
| DD-002 | 2026-11-28 | OPEN_INTEREST continuous series maps to thin off-cycle contracts: flat closes on 20-21% of FX sessions, 12% SI, 7% HG; mapped contract has no bar on 20% of FX sessions | CTA-BASE-002 V1-D2 data check (backtest 28e04a59...) | frozen B forecasts and risk in FX, SI, HG; R1 risk-engine rejections in FX and SI | DATAFIX: series built from the liquid contract the roll rule selects (C1). Frozen B kept unchanged as the historical reference |
| DD-003 | 2026-11-28 | Frozen B buffer bypassed on every sign change and sized as 10% of the current target (vanishes near F = 0) | code review, V1-D2 attribution | frozen B oscillation | BUFFIX (C1): 10% of the |F| = 1 position, no sign override. Effect small; oscillation comes from the forecast itself |
| DD-004 | 2026-11-28 | Independent ledger differs from LEAN by -4,457 at the end (max 126,620) although holdings and fees match exactly | V1-D2 | measurement only | open, unexplained; hypothesis: valuation timing around rolls |
| DD-005 | 2026-11-28 | QuantConnect rejects files over 64,000 characters without failing the compile of the previous file | backtest fe945719... ran stale code | one invalid run | upload read-back check mandatory; sources split across main/wplib/wpcfg |
| DD-006 | 2026-11-30 | Invalid assumption: CTA code assumed QC futures data begin 2009-06; they begin 2007-01 (ES 1998). 2007-01 to 2009-05 was never used and is now reserved untouched history for new candidates | SB-004 |
