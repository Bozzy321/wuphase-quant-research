# Prospective shadow registration: CE-003 structural CTA arms (registered 2026-12-01 Sydney, about 02:30, before the
# first forward decision of these arms at 11:00 Sydney)

Mandates 2026-11-30e s2 and s8, 2026-12-01 s1 ("preserve all three prospective candidates as registered").
Experiment: experiments/CE-003-structural-cta (registration.md, results.md). The 2009 to 2026 history is inspected and
selection biased; these records are the only evidence that can count for the combined architecture.

## Strategies (all three registered together; none is chosen on history)
| name | rule | cfg differences from CE-M1-R0 |
|---|---|---|
| CE-M1-R0 | CE-002 CAP M1 at USD 1M: CE-002 eligibility (fixed registered capital, point in time candidates and micros, monthly frozen set, at most two per driver, at least 2 contracts at unit forecast), 12-month sign decided monthly, monthly hold with mandatory daily actions, R0 sizing (sign IDM, cap 2.5) | none |
| CE-M1-R1 | as CE-M1-R0 with R1 actual exposure sizing (RA-001 amendment 1) | RA_ARM = "R1" |
| CE-M3-R1 | monthly sign, daily resizing under R1 with the 10% buffer, mandatory actions daily | RA_ARM = "R1", SF_HOLD = "DAILY" |
Starting capital USD 1,000,000 (RA_CAPITAL). Each daily run re-simulates from 2009-06-01 to the run date, as for the
five existing strategies. Diagnostic records; they are not alternatives to A2-D and do not change any frozen strategy.

## Code (frozen from this registration)
QC project 40226788 "WuPhase Shadow CE-003 (prospective record)", shadow harness v3.1-CE:
* main.py ck 180663161 (src/main_shce.py), built by src/mk_shce.py from v3.1 main ck
  179019055 with the RA-001 capital switch and sizing hook and the CE-002 eligibility hooks (their end of run
  performance reports left out).
* wplib.py ck 190549196 (src/wplib_shce.py), from shadow wplib v2.1 ck 188404346 plus the capital switch and a record
  size rule: QC keeps at most 50 custom runtime statistics, and 30 markets (micros included) would need 63 SH keys, so
  the SH and SH o lines are written for markets that are in the frozen eligible set, held, targeted or ordered at the
  decision, and every other market is named in one "SH idle" line (flat, not eligible, no target, no order).
* wpra.py ck 46671746 and wpce.py ck 34987195 (the RA-001 and CE-002 research modules, unchanged).
* wpcfg.py: generated daily by runner.js (cecfg): the CE-003 research cfg (experiments/CE-003-structural-cta/src/
  c3_cfgs.json) with OUT = 8 and the run date as END. Tested equal to the research cfg for three end dates.
Projects 40209177, 40216607, 40220392 and 40220395 and their records are not modified.

## Verification before registration
* Trade identity through history: the shadow harness with END 2026-10-31 against the research backtests
  (experiments/CE-003-structural-cta): every order identical in time, contract, quantity, fill price and tag, and the
  same final equity: CE-M1-R0 3,936 orders, 2,503,317 (1c85a2fb vs 6acf7bd5); CE-M1-R1 4,124 orders, 2,922,929
  (2968b630 vs 71ba983d); CE-M3-R1 4,923 orders, 2,745,820 (e684e7b7 vs 6c822e19). These runs used wplib ck 188307232
  (before the record size rule, which changes reporting only).
* Live day (run date 2026-11-30, last decision 2026-11-27 19:00 New York, data through 2026-11-27): research harness
  (project 40226658) against shadow harness, same END: every order identical and the same final equity:
  CE-M1-R0 3,964 orders, 2,437,671 (d46ca4d9 vs 413d1820); CE-M1-R1 4,159 orders, 2,828,438 (d508dd46 vs 254d798b);
  CE-M3-R1 4,967 orders, 2,660,507 (242dad96 vs 9604e77d).
* Those shadow runs exposed a record defect: with 30 markets the record needs 63 SH keys, QC kept only the first 50
  custom statistics, and the SH o lines of the later markets were silently missing. The record size rule above
  (wplib ck 190549196) fixes it; it changes reporting only (sh_report), and a local run of sh_report on a mock state
  produced 22 SH keys with no error. Three QC runs with the fixed wplib were started (first c0f38ae733a3490d31550b4e35d1edd9
  in project 40226788) but could not be read before the browser connection was lost; the first scheduled record is
  therefore also the first observed record in the fixed format. If it shows "SH error" or a missing SH o line for a
  recorded market, it is saved as FAILED with the reason and the harness is corrected under a dated amendment.

## Forward record
* First forward decision of these arms: the decision at 19:00 New York on 2026-11-30 (11:00 Sydney 2026-12-01). Nothing
  before it is prospective. The first RECORDED decision is the decision in the first scheduled record that includes
  these arms; if the scheduled task is not updated before its 2026-12-01 Sydney run, the first record falls on a later
  date and the earlier decisions are a visible gap, never back-filled. check_gaps.py starts these columns on
  2026-12-01 (Sydney record date) and shows "n/a" before.
* Order in each daily run: after A2D, BASE, WEEKLY, M1, D1: CE-M1-R0, CE-M1-R1, CE-M3-R1 (runner.js __SH.order).
* Saving: save_record.py unchanged (records/<date>/<strategy>.json, append only).

## Scoring rule (fixed now)
SCORING.md with amendments 1 and 2 applies unchanged: execution aligned (orders as recorded in the SH o lines,
filled at the next regular session open plus 1 tick, measured fees), no back-fill, gaps visible, revisions flagged and
the earlier record standing. Markets not recorded in a given record are, by construction, flat with no order (named in
SH idle). Comparisons: each arm against the others and against M1 by month with t, information only; no arm is
selected before 12 months of records, and the first checkpoint is a reading, not a validation.

## Runner and log changes (this registration)
* runner.js ck 24720719 -> 33760637: PROJ gains V3CE (project 40226788 with the four checksums above); STRAT gains the
  three CE arms; cfg routes CE arms to cecfg and every other strategy to cfg0, which is the previous cfg function
  unchanged (output tested byte-identical for A2D, BASE, WEEKLY, M1 and D1 at three end dates); new __SH.order list.
  verify() with no argument now also checks project 40226788. Nothing about the five existing entries changed.
* check_gaps.py ck 9633454 -> 10811202: STRATS gains the three CE arms with START 2026-12-01; before that date their
  cells read "n/a". The five existing columns and their rules are unchanged.

## 2026-12-01 (about 10:30 Sydney, before any CE record): record format observed on QC
The three runs with wplib ck 190549196 (project 40226788: c0f38ae733a3490d31550b4e35d1edd9 CE-M1-R0,
508a6c40faff3c468b3c3da6e1bdcac5 CE-M1-R1, f71422b12cf0bdee7e5ecd689937d9c2 CE-M3-R1; decision 2026-11-27) each produced
29 custom statistics (25 SH keys), no "SH error", 10 market lines each with its SH o line, an SH idle line naming the
other 20 markets (10 + 20 = 30, no overlap), every market held or targeted in the earlier full run recorded, and eq6 and
portfolio lines identical to the pre-fix runs (same equity 2,437,671; 2,828,438; 2,660,507). The CE-M1-R0 record,
chunked as runner.js does, was saved by an unmodified copy of save_record.py into a scratch path (25 SH keys read back);
the other two passed the same encode and decode round trip. No order was submitted on that decision, so an SH o line
with orders has been observed in this format only in the v2.1/v3.1 runs (order-kinds-2026-11-30.md) and a local mock.
No code or checksum changes. runner.js gained a completeness warning in poll() (below).

## 2026-12-01: runner.js completeness warning (reporting only)
runner.js ck 33760637 -> 37780948. poll() adds a "warn" list to the record JSON, and " WARNING ..." to its return text,
when "SH error" is present, when there are fewer SH o lines than market lines, or when the order entries in the SH o
lines do not add up to the "orders N" of SH orders. It never stops a run. cfg generation is unchanged for all eight
strategies. Tested on real records: no warning on v2.1/v3.1 records with 8, 9 and 13 orders and on the three CE
records; a warning on the truncated pre-fix CE record (23 market lines, 19 SH o lines).
