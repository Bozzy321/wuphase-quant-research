# H-SLOWFREQ-001 preflight (2026-11-30, before W1 results are read)

QC project 40215805 "WuPhase H-SLOWFREQ-001 (SF1 harness)": main ck 179420756, wplib ck 173536243, cfg read back and
checksummed before every compile.

1. Faithfulness (amendment 1 s2): SF1 with default switches on the Stage B A2-D configuration (cfg ck 3203813),
   backtest 8baf8e079a7363d091db25a98fdb356b: final equity 15,628,779.50, fees 714,396.79, orders 42,447, errors 0.
   Identical to BD2. PASS.
2. M2 calibration (amendment 1 s5): M2 with SF_SCALAR 1.0 on 2009-06 to 2022-12 (cfg ck 3225659), backtest
   f8e6263e94b6be3ee096fbbbcc134b77: realised vol 3.76%, ex-ante held mean 3.41%; 163 monthly decisions; 56,857 skipped
   daily changes (20,051 contracts not traded); 87 zero-zone trades. SF_SCALAR = 0.10 / 0.0376 = 2.66 (rounded to two
   decimals), fixed for W1. Note: at scalar 1.0 many positions are one or two contracts, so rounding depresses
   realised risk; the W1 realised volatility of M2 is reported against the 10% aim.
3. W1 batch launched 04:19 UTC: arms M1, M2, M3, D1, A, each with OUT 4 and OUT 6 (cfg M1 OUT 4 ck 3228477 equals the
   Python generator).
