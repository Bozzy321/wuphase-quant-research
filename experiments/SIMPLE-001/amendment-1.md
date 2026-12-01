# SIMPLE-001 amendment 1 (2026-12-01, before any code was uploaded or any run): data basis for FX

The coordinator relayed the data-integrity result (research/data-layer/README.md, commit fa2908b): signals built from the
contract the roll rule holds (CYCLE months, roll 5 business days before last trade or first notice, back-adjusted at
rolls; the DATAFIX construction) are clean in all 34 audited markets, FX included. The SIMPLE-001 harness already builds
every signal (100-session closes, ATR(20)) that way and never reads a QC continuous series for signals. The FX mask in
the registration ("no new FX entries before 2017-03, 6M before 2018-12") is therefore withdrawn: FX markets trade from
2010-07 like every other market. This changes the data basis only; no rule, parameter, universe or arm changes.
The GE treatment stays (QC's GE data are stale from 2023-06-16 at contract level, a documented limit). NKD fills stay
capped to the bar's traded range (DD-007), as registered.
