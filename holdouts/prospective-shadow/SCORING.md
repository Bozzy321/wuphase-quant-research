# Prospective scoring specification (fixed 2026-11-30, before any prospective outcome is known)

Applies to A2D, BASE, WEEKLY, M1 and D1. Separate from discovery: nothing here is read for research until a scoring
checkpoint, and the first checkpoint (12 months) is an initial reading, not validation of a multi-year CTA.

1. Inputs: only saved records (records/<date>/<S>.json). From each record: per market the contract held, held quantity
   q, price px and bar time; the portfolio line (equity, margin, gross, ex-ante risk); the record timestamps.
2. Daily P&L between consecutive records t-1 and t, per market: q(t-1) x (px(t) - px(t-1)) x multiplier, computed only
   when the contract is the same in both records. When the contract changed (a roll), the old contract's price at t is
   not in the record, so the roll day is scored with the difference in the record's per-market cumulative P&L field
   ("pnl"), which LEAN computed from the actual roll fills.
3. Costs: for every change in held quantity between records, |delta q| x (1 tick + the market's measured fee) per side,
   rolls counted as two sides, the same model as the harness.
4. Missing observations (a scheduled date with no record, or FAILED): no trades are inferred. Positions from the last
   record are treated as held until the next record; the P&L over the gap uses the next record's prices; the position
   change at the next record is costed once. Every gap is listed with its length; a sensitivity drops all gap periods.
5. Revisions: if a later record's eq6 disagrees with an earlier record (QC data revision), the earlier record stands
   for scoring; the revision is listed (records/LOG.md).
6. Comparison of recorded P&L with each record's own equity change is reported as a consistency check; differences are
   explained (holidays, rolls, data revisions), not reconciled away.
7. H-SLOWFREQ-001 W2: M1 minus A2D and M1 minus D1 by month with t; adoption conditions as registered (12 months
   minimum, M1 minus A2D above zero and drawdown no worse than 1.5x A2D's).
