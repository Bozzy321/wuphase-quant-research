# Prospective scoring, amendment 1: execution-aligned P&L (committed 2026-11-30 16:30 Sydney, before any prospective
# outcome has been computed or looked at). Supersedes SCORING.md items 2 to 4 where they differ.

Why: a record is a decision-time snapshot (held contracts q_held and target q_tgt at the 19:00 New York decision). The
orders implied by it execute at the next regular-session open (EX-001: next session's opening quote on the order side
plus 1 tick), so "previous quantity x price change" mis-states P&L on any day a position changes.

1. Scoring boundary. Prospective P&L starts at the first execution after the strategy's first recorded_utc. For
   2026-11-30 records (recorded about 03:20 to 04:45 UTC on Monday 30 November) that is the regular-session open of
   Monday 30 November in New York or Chicago: exposure before that open is not scored. A market whose record shows no
   position and no target change contributes nothing until its first recorded change.
2. Execution reconstruction (deterministic, from the record plus market prices observed after the decision, never from
   later strategy re-simulations): for each market, order quantity = round(q_tgt) - q_held as recorded, unless the
   record shows no change. Fill price = the opening ask (buy) or bid (sell) of the contract named in the record at the
   next regular session after the decision, plus 1 tick, read from QC quote bars. Commission = the harness's measured
   fee per contract for that market. If QC has no opening quote for that contract, the fill is taken at the first
   regular-session quote that exists, and the case is listed.
3. Daily P&L per market between valuation close c(t-1) and c(t): q_before x (fill price - c(t-1)) + q_after x
   (c(t) - fill price) - commission x |order|, where q_before = position before the fill and q_after = after. With no
   order: q x (c(t) - c(t-1)). Valuation closes are the contract's regular-session closes from QC, read once at scoring
   and stored with the score.
4. Rolls. A roll is recorded as a change of contract name between consecutive records. It is scored as two fills at the
   same next-session open (sell old, buy new, each side opening quote plus 1 tick and commission), using the two
   contracts' own quotes. The records' cumulative "pnl" field is NOT used (it is a re-simulated value that later data
   revisions can change). Costs are charged once per side; the harness's own roll slippage is not added again.
5. Missing records. Positions from the last record are held through the gap with no discretionary trades. Mandatory
   events inside a gap are applied by the frozen rules: if the held contract reaches the harness roll date, the roll is
   executed at that day's next-session open as in item 4; if it would expire, the roll date always comes first by
   construction. The first record after the gap supplies the next target; its order is filled at the next open as in
   item 2. Each gap, and each mandatory event applied inside one, is listed. A sensitivity drops all gap days.
6. Required record content (from the next harness change, reporting only): decision timestamp, held contract and
   quantity, target quantity, and the contract the order would trade. Present records already contain these (SH lines:
   contract, q, tgt, bar time; portfolio decision time). Fill prices are not stored by the shadow run because they occur
   after it; item 2 reconstructs them from QC quotes and stores them with the score.
7. Consistency report: scored P&L versus each record's own equity change, explained case by case, never forced to match.
