# C1 amendment 2 (2026-12-01, after the first full arm A run, before arms B and C)

Defect: the stale-data guard of amendment 1 compared the algorithm clock (New York) with the contract's last data
timestamp, which QC keeps in the exchange's own time zone for some markets. Every entry in ZN, ZB, 6E, 6J and ZC was
skipped as "stale" (500 skips); only CL, ES, GC, NKD and NQ traded. The run (backtest 5fd3bf78e6ed5c73b8b9fc28937e625d,
net +145,889 on 649 trades) therefore does not implement the registered universe and is VOID as a test of C1. Its
result was seen before this fix; that is recorded here. A run of arm B with the same defect (ccaa568d) is void too.
Fix (implementation only): the guard compares the contract's last data end time with the contract's own exchange-local
clock (both exchange time). A first attempt that used the arrival time recorded in on_data skipped every entry, because
scheduled events run before on_data in the same minute (smoke test 93eafe22, 2024-Q1, zero trades); replaced. No signal, sizing, exit, arm or criterion changes. All three arms are rerun with this code.
