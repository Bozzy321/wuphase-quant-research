# SB-006 Trend character and continuation (EXPLORATORY, research node, 2026-11-30)

Code cell17.py (rerun as 17b with an empty-bucket guard). 20 markets, QC continuous futures, 2010 to 2026-10, returns in
risk units (price change / lagged EWMA sigma). For a past window of L sessions (20 or 60): move size z in vol units and
path efficiency ER = |net move| / sum of absolute daily moves (1 = straight line, 0 = chop). Outcome: continuation over
the next L sessions in the move's direction, in vol units. Sampled every L/2 sessions. ER terciles are computed over the
whole sample, so the bucket edges are descriptive, not a tradable rule. Inspected data throughout; t ignores overlap
across markets (overstated).

## Results: mean continuation in vol units (t, n)
| Lookback = horizon | all | small move, choppy | small, smooth | mid, smooth | big, smooth |
|---|---|---|---|---|---|
| 20 | -0.004 (-0.3, 8,367) | -0.008 (-0.4) | +0.058 (+1.7) | -0.049 (-2.0) | +0.089 (+1.8) |
| 60 | +0.036 (+1.7, 2,833) | -0.046 (-1.4) | +0.278 (+3.0, 182) | +0.072 (+1.5) | +0.221 (+2.6, 212) |
Big, efficient 60-session moves: 2010-22 +0.229 (t 2.5), 2023-26 +0.166 (t 0.7, n 25). Small, choppy 60-session moves:
2010-22 -0.025, 2023-26 -0.106 (t -1.8).
Direction at 60 sessions, by class, up / down: equity +0.26 / -0.45; metals +0.21 / -0.25; rates +0.13 / -0.00; ags
+0.09 / -0.15; energy -0.05 / +0.07; fx -0.14 / +0.23.

## Reading
1. Continuation lives in efficient moves. At 20 sessions there is none on average; at 60 sessions the average is small
   and almost all of it comes from moves that travelled in a straight line. Choppy moves of any size do not continue,
   and in 2023-26 small choppy moves reversed (-0.11). This matches the corrected Stage B diagnosis: A2-D's losses were
   many young trends that failed or oscillated, i.e. entries on inefficient moves.
2. Direction depends on the economics, not on "long is better": equity and metals sell-offs reverse (liquidations get
   bought back, -0.45 and -0.25), while their rallies continue; FX moves against the dollar-quoted currency (down)
   continue. Energy is roughly symmetric. That is consistent with structural drift and with forced selling being
   temporary in assets with a positive risk premium.
3. Hypotheses for the "selective" and "adaptive" families, to be tested natively with rules fixed beforehand:
   H-EFFICIENCY-001: require path efficiency at entry (a fixed ER threshold chosen from theory, not these terciles) and
   keep established efficient trends uncapped; expected effect fewer failed young trades and lower turnover.
   H-LIQUIDATION-001: in assets with a positive risk premium (equity indices, metals), treat sharp down moves as
   liquidation, not trend: do not short them at the medium horizon. Mechanism-based, class-conditioned on economics
   known in advance, not on the label from hindsight.
Neither is adopted. Both need a registered native test on data they have not seen (the prospective record), because
every QC historical window for these markets is now inspected.
