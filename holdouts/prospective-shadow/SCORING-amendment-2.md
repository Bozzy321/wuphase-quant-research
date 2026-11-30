# Prospective scoring, amendment 2: recorded order intentions (committed 2026-11-30 17:10 Sydney, before any
# prospective outcome has been computed). Supersedes amendment 1 item 2 (target minus held is not an order).

1. The order is what the policy actually submitted, not target minus held. Buffers, weekly holds and monthly holds mean
   most target changes produce no order.
2. Reporting-only harness change (shadow harness v2.1 for A2D/BASE/WEEKLY, v3.1 for M1/D1): each SH market line adds
   the quantity actually submitted at the decision ("ord", 0 when the policy skipped), the contract it was submitted in,
   and whether it was mandatory (roll, expiry, forced flat, notional cap, overshoot rule) or discretionary. The portfolio
   line already carries the decision timestamp. v2.1 and v3.1 must reproduce v2 and v3 trade-identically (same equity
   path and holdings on the same date) before they replace them; the switch date is logged in the RUNBOOK.
3. Until v2.1/v3.1 are live (records from 2026-11-30 up to the switch): the submitted order is read as the change in
   held quantity and contract between consecutive records, which is the policy's own result including every skip. This
   relies on the later record's re-simulation; any record where QC data revision is flagged (LOG.md) has its order
   marked "unverified" and scored with a sensitivity excluding it.
4. Scoring ledger (continuous, one row per market per session): position before execution, submitted order and its
   contract, fill price (next regular-session opening quote on the order side plus 1 tick, contract multiplier from QC
   symbol properties), commission, position after execution, valuation close, P&L. Trades the policy did not submit are
   never created.
5. Nothing else in SCORING.md or amendment 1 changes.
