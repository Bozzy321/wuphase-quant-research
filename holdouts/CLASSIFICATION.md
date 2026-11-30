# Reserved evaluation data: exposure history and classification (recorded 2026-11-28)

## 1. Time period 2023-01-01 onward: PREVIOUSLY INSPECTED PERIOD, UNSEEN CANDIDATE POLICIES
* CTA-BASE-001 (research notebook, builds up to 8) ran with END = None and printed whole-period books, yearly returns
  and crisis tables through 2025/2026 for the 20-market universe (ES NQ RTY ZT ZF ZN ZB 6E 6J 6B 6A CL BZ NG GC SI HG
  ZC ZW ZS).
* CTA-BASE-002 V0 and V0.1 validation pilots (backtests 0d4f3d03..., 1b22c2f5...) ran 2009-2025.
* No CTA-BASE-002 V1, C1, L1, L2 or L3 result (including A2-D and A2-D + weekly) has been computed on any date after
  2022-12-31.
* Interpretation: a test on 2023+ is a test of unseen policies on a period whose general CTA behaviour was seen. It is
  not pristine independent validation.

## 2. Ten reserved markets (6C 6S ZL ZM HO RB PL PA YM HE): RESERVED, EXPOSURE PARTLY UNCERTAIN
* Never loaded by CTA-BASE-001 or any CTA-BASE-002 run (source review of both).
* Referenced by older QuantConnect projects (scan of all 63 projects on 2026-11-28):
  * 31011308 "Crying Fluorescent Pink Sheep" (May 2026) research.ipynb: ZL ZM HO RB PL PA
  * 25158736 "Futures" (Sep 2025) main.py: YM
  * 23369759 "Volatility breakout" (Jun 2025) main.py: YM
* Whether those results were inspected is not established. Until it is, the group is "reserved, uncertain exposure"
  for ZL ZM HO RB PL PA YM and "reserved, no known exposure" for 6C 6S HE.

## 3. Prospective record: GENUINELY PROSPECTIVE
* Starts at the freeze of A2-D (primary) and A2-D + weekly (challenger). Protocol in holdouts/prospective-shadow/.
* Outcomes are not fed back into discovery research. Any candidate change starts a new version and a new record.

Reserved datasets stay closed during discovery. Opening either needs the frozen evaluation protocol.

## 4. Status after the A2D-v1 evaluation (2026-11-30): BOTH HISTORICAL DATASETS NOW INSPECTED
Stage A (reserved markets 2009-2022) and Stage B (20 markets 2023-01-01 to 2026-10-31) were run on 2026-11-30. Both are
inspected data for all later research and cannot be presented as holdouts. Untouched validation remaining: the
prospective record (from its first operational record) and any genuinely untouched historical source identified later.

## 5. UNTOUCHED HISTORY FOUND: QC futures 2007-01-03 to 2009-05-31 (recorded 2026-11-30, before any strategy result in it)
No CTA research run has used these dates (all runs started 2009-06-01). After a 260-session warm-up, about 2008-01 to
2009-05 is evaluable, including the 2008 crisis. Reserved for validating NEW candidates (not A2D-v1, whose evaluation is
complete) under a protocol committed before use. Data checks (no strategy results) are allowed; strategy runs are not.

## 6. Update 2026-11-30: 2007-01 to 2009-05 consumed
H-SLOWFREQ-001 window W1 (registered) ran on 2007-01-03 to 2009-05-31 for its five arms, including A2D-v1 as an
information arm. From now on this window is INSPECTED for all purposes. No untouched historical futures data remain on
QC for the 20 discovery markets; the prospective record is the only untouched validation. Longer histories would have
to come from a genuinely new source (not QC futures), which has not been found.
