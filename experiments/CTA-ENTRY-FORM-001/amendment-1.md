# Amendment 1 (2026-11-28, before any stage-1 output was seen)
1. Execution environment: the research node (R2-8) is occupied by another session's project ("WuPhase Track B Cross
   Market"). Per instructions it is not interrupted. Stage 1 therefore runs as a no-trade measurement inside a native
   LEAN backtest (R2 copy, OUT = 7), using the same DATAFIX contract series and sigma as the strategy. Trading in that run
   is the corrected base and is irrelevant to the measurement. Still EXPLORATORY.
2. Operational definitions (clarifications, not tuning): E1 breakout = first close beyond the prior 60-session high (low)
   after the last breakout in the opposite direction (a flip, Donchian style), so repeated new highs inside one move are
   not counted as new opportunities. E0 = the current forecast representation: a sign change of the combined forecast F.
   E4 resets its trend extreme on each event and on each change of the f130/f260 agreed direction.
3. Null: for each event, the average forward move of all sessions of the same market and year, signed by the event's
   direction (the expected value of a random-date entry). Excess = event move minus null; yearly means, t across years.
4. Units: monthly volatility at the event (daily price sigma x sqrt 21); costs: 2 sides x (2 ticks + measured fee).
