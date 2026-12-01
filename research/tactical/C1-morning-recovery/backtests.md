# C1 backtest register (project 40263354 "WuPhase C1 Morning Recovery", code research/tactical/C1-morning-recovery/src)
| backtest | code commit | cfg | status |
|---|---|---|---|
| cf3c33ec7e9e09c701350237932be57a | 8e73faa | A, 2024-Q1 | smoke test (harness debug only) |
| b7716dacf1b6aef5bea13dcd1afa49d7 | b52cf17 | A, 2024-Q1 | smoke test |
| e79631e730ef7e5c952481c582b91f58 | 3aaf717 | A, 2024-Q1 | smoke test (fill trace) |
| a2b745e096b9860fa8ea7a17f7fb9e4b | 70ea7e7 | A, 2024-Q1 | smoke test (amendment 1; ledger equals QC net) |
| 5fd3bf78e6ed5c73b8b9fc28937e625d | 235eade | A, 2010-2026 | VOID (amendment 2: 5 of 10 markets never traded); net +145,889 seen |
| ccaa568d9ca83ec429102eb2aed62c77 | fd4bb52 | B, 2010-2026 | VOID (same defect), not read |
| 93eafe223923cf7885ee599ccc5649e6 | 7be403c | A, 2024-Q1 | smoke test (first fix attempt; zero trades) |
| 3c1cdca01d2687ef178767c4e2a7a3e7 | dbbf9ae | A, 2024-Q1 | smoke test (amendment 2; 10 of 10 signals traded, ledger equals QC net) |
| c223fc9d2c4bb6b7f5b9809986540744 | dbbf9ae | A, 2010-2026 | FINAL arm A (results/armA-c223fc9d.txt) |
| ce1748ad098c43efa1f631eaf0889014 | dbbf9ae | B, 2010-2026 | FINAL arm B |
| 976b77a1032c6dc6aa2146f84a401977 | dbbf9ae | C, 2010-2026 | FINAL arm C |

## Combined book (amendment 3), project 40273524 "WuPhase C1 Combined Book CE-M1-R0", code combo/ at 2cd115f
| backtest | cfg | status |
|---|---|---|
| 3832266a275eec1de278c7827d9c6efd | CAP_M1_1000000 with START/END 2024-01..2024-02 | smoke test (C1 10 trades, routing checked) |
| 23e4a37b0107f2acb9c530144e40a325 | CAP_M1_1000000 (ck 4336234), 2009-06-01..2026-10-31 | FINAL combined run |
Reference: CE-M1-R0 alone = project 40220870 backtest 522d33a0e8bfdc14297edefce91b834a (read only).
