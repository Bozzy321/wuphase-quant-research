# PROPX-002 results: PROPX on markets the discovery study never touched (2026-12-01)

Registration committed at 84cc4b4 before any outcome. Code p2_core.py, p2_fx.py, p2_real.py, p2_boot.py (node, project
40208954, own notebook propx002.ipynb) and p2_null.py (local, synthetic data), all at 84cc4b4; QC copies checksummed
against the repo, and m_core.py and m_boot.py on QC are identical to MOVES-001's. QC data only, no Object Store, no
optimiser, no backtest. Raw tables in outputs/ (real.txt, n2-block-bootstrap.txt, n1-random-walk.txt, probe.txt).

## Verdict
NOT CONFIRMED. The pooled test meets three of the four registered conditions and fails the month-block bootstrap.

| condition (pooled F20, seven pairs) | result | met |
|---|---|---|
| EV > 0, month-block 95% interval excludes zero | +1.01 vol units [+0.22, +1.88], 2,087 ON pair-days, 84 distinct triggers | yes |
| positive in at least two periods with data | 2010-16 -0.21 (968), 2017-22 +1.98* (937), 2023-26 +1.66 (182) | yes |
| above N1 random-walk mean + 2 sd | N1 -0.04 (sd 0.44), z +2.4 | yes |
| above N2 month-block bootstrap mean + 2 sd | N2 -0.28 (sd 0.85), z +1.5 | no |

Money at 1 risk unit (USD 1,000 per daily sd): +1,008 per ON pair-day over 20 sessions, about +6,200 a year if one unit
were added on every ON pair-day (124 a year). That is about half the discovery's +1.90 per ON day, on a sample that a
month-level reshuffle of the same data reproduces too often to call it a confirmed effect.

## What was tested
Seven pairs fixed by economic logic before outcomes: energy leading US short rates (CL>GE, BZ>GE, RB>GE, D opposite to
the leader) and the 10-year leading four currencies the study never used (ZN>6C, ZN>6S, ZN>6M, ZN>6N, D with the leader).
PROPX rule, thresholds, outcomes, matched controls and surrogates unchanged from MOVES-001. Fed funds (ZQ), SOFR (SR3,
SR1), ICE Brent, the dollar index and Bund/Bobl have no QC data, so the rates family rests on one follower, Eurodollar,
which QC carries only to 2023-03 (stale after the SOFR conversion). The rates family therefore has no 2023-26 cell.

## By family and pair (F20 EV in vol units, [month-block 95%], ON pair-days)
| cell | all | 2010-16 | 2017-22 | 2023-26 | F60 all | N1 z | N2 z |
|---|---|---|---|---|---|---|---|
| pooled | +1.01 [+0.22, +1.88]* (2,087) | -0.21 | +1.98* | +1.66 | +1.89 [-0.09, +3.93] | +2.4 | +1.5 |
| rates family (GE) | +0.98 [-0.35, +2.67] (903) | -0.22 | +2.34 | none | +2.80 | +2.0 | +1.0 |
| FX family | +0.97 [-0.06, +2.04] (1,184) | -0.26 | +1.72 | +1.66 | +1.21 | +1.7 | +2.0 |
| CL>GE | +1.52 [+0.01, +3.78]* (293) | -0.05 | +3.57* | none | +4.91 | | |
| BZ>GE | +0.96 [-0.48, +2.92] (304) | -0.64 | +3.48* | none | +2.60 | | |
| RB>GE | +0.45 [-0.78, +1.65] (306) | +0.02 | +0.55 | none | +1.05 | | |
| ZN>6C | +1.24 [-0.02, +2.52] (305) | +0.63 | +1.65 | +1.83 | +0.94 | | |
| ZN>6S | +0.66 [-0.78, +2.36] (270) | -0.34 | +0.92 | +3.04* | +0.67 | | |
| ZN>6M | +0.77 [-0.64, +2.34] (319) | -0.96 | +1.39 | +1.96 | +1.40 | | |
| ZN>6N | +1.22 [-0.23, +2.74] (290) | -0.16 | +2.82 | +0.22 | +1.77 | | |

Readings (not binding; they cannot rescue the pooled test):
* Every pair has a positive full-sample point estimate, but only CL>GE excludes zero, and only just.
* 2010-16 is flat or negative in both families. The discovery's 2010-16 cell (+1.52, rates leg) does not repeat on Eurodollar.
* Year concentration: 2020 (rates +14.2 on 41 ON days: oil collapsed in March 2020 while the Fed cut to zero, so the
  long Eurodollar position paid enormously) and 2022 (+4.7) carry much of the result. Without 2022 the pooled F20 is +0.71;
  without 2020 +0.86. 2010, 2014, 2015 and 2025 are negative.
* Side asymmetry: short +1.80* against long +0.32. The discovery was positive on both sides.
* F60 is +1.89 with an interval touching zero; it sits beyond both surrogates (N1 z +2.2, N2 z +4.0). F60 was registered as a
  reading only, so this cannot change the verdict.
* N2's spread (sd 0.85, against 0.31 in MOVES-001) is wide mainly because the Eurodollar front contract barely moves in the
  zero-rate years, so resampled months give very noisy vol-unit outcomes there. That is a property of the only short-rate
  market QC has, and it is why a single-follower rates family cannot carry a confirmation.

## Data findings (step 1, before outcomes)
* DD-008 is wider than recorded: the serial-expiry level shifts are in 6C (10 days of 8 to 20 sd, to 2017-02) and in 6M
  (to 2018-11-19, later than the 2017-03 cut). 6S and 6N show none at 8 sd. 6L and 6Z are worse.
* The DD-008 alternative works: contract-level series from individual QC contracts (p2_fx.py: nearest quarterly, roll 5
  business days before expiry, changes measured inside one contract) leave only known events at 6 sd or more (SNB 2011 and
  2015, Mexican and US elections, March 2020, April 2025). It would let the 2010-16 FX history be used again.
* QC's GE continuous series is stale from 2023-06-16 (100% unchanged days from 2024) but still returns rows to 2026.

## Conclusion
PROPX did not confirm out of sample under its registered rule. On new markets the effect has the predicted sign and
about half the discovery size, it is absent in 2010-16, rests heavily on 2020 and 2022, and a month-block reshuffle of the
same data produces it too often. H-PROPX-001 should not move to a native test or a sleeve on this evidence. The only
remaining route is the prospective shadow record named in the MOVES-001 candidate, scored on the original and these
seven pairs from 2026-12-01 onward. No native USD 1M test spec is proposed, because the pass rule was not met.

## Proposed log entries (for research/hypotheses/LOG.md and DATA_DEFECTS.md; not edited here)
* H-PROPX-001: NOT CONFIRMED 2026-12-01 (PROPX-002, registered at 84cc4b4). Untouched pairs CL/BZ/RB>GE and ZN>6C/6S/6M/6N:
  pooled F20 +1.01 [+0.22, +1.88], periods -0.21 / +1.98* / +1.66, N1 z +2.4 passes, N2 z +1.5 fails; half the discovery
  size, nothing in 2010-16, 2020 and 2022 carry it, short side only. Not for native testing; prospective shadow only.
  research/tactical/PROPX-002/results.md.
* DD-008 extension: the serial-expiry shifts reach 6M to 2018-11-19 (and are in 6C to 2017-02); dropping FX before
  2017-03 does not clean 6M. Contract-level series (research/tactical/PROPX-002/p2_fx.py) remove them; candidate repair
  for every FX study.
* New data note: QC has no ZQ, SR3, SR1, ICE Brent, DX, FGBL or FGBM data; GE continuous is stale after 2023-06-16.
