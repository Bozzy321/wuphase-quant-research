# SB-003 forecast lag vs volatility-scaling lag (EXPLORATORY, research node, 2026-11-30)

Simulation (cell5.py) in the SB-001 kernel: 20 discovery markets, 2010-2022, A2-D-like exploratory forecast
(established trends keep direction with a 0.5 floor). Position in contracts, continuous (no rounding), = forecast used /
sigma used; P&L = position x price change. Variants differ only in how often the forecast and the sizing volatility are
refreshed (D daily; W at the first session of each ISO week; a direction flip always updates). Each market's P&L is
normalised by its own mean held risk, then averaged across markets. Sharpe compares at matched risk. Not a LEAN result.

| Variant | Sharpe c 0 | Sharpe c 0.02 | turnover |
|---|---|---|---|
| DD daily forecast, daily vol | +0.77 | +0.69 | 0.131 |
| WW weekly forecast, weekly vol | +0.74 | +0.70 | 0.070 |
| DW daily forecast, weekly vol | +0.78 | +0.70 | 0.131 |
| WD weekly forecast, daily vol | +0.73 | +0.69 | 0.075 |
Yearly differences vs DD (c 0): WW -0.40 (t -0.87), DW +0.13 (t +0.50), WD -0.59 (t -1.17). DW held risk / DD held risk
0.999 (a weekly volatility lag does not raise average held risk in a single market).

## Reading
1. In single markets with continuous positions, neither forecast lag nor volatility-scaling lag reproduces the weekly
   gain seen in LEAN (W1 vs W0 +1.86 pp/yr, mostly gross). Weekly forecasts are slightly worse before costs; the
   volatility lag is neutral. H-VOLLAG-001 is not supported in this representation: ARCHIVE as stated.
2. What the simulation leaves out is where the LEAN effect must live: the portfolio layer (daily changes in the
   instrument diversification multiplier and correlations rescale every position at once; group allocation), the
   notional cap, and integer contracts with the 0.5-contract buffer floor. New exploratory hypothesis H-PORTLAYER-001:
   the weekly gain comes from not re-scaling established positions for daily portfolio-level (IDM, correlation)
   changes. Test (exploratory): decompose A2-D's daily resizes into forecast, volatility, IDM/correlation and rounding
   components (the RESIZE-001 measurement copy already tags orders; an extra report would attribute them).
3. Practical point that survives: weekly refreshing halves turnover at almost no gross cost, so execution frequency is
   a cost lever independent of the mechanism question.
