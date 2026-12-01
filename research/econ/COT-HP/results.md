# ECON-001 / COT-HP results (2026-12-01): NULL, no native test

Registration: registration.md (d48be91, before outcomes). Code ec_cot.py (7615e17), run once on the research node
(project 40208954, econ001.ipynb). Raw table: outputs/o_eccot.txt. QC data only, no Object Store, no optimiser.

## Verdict
The hedging-pressure strategy fails every registered condition for a native test, so none was run.

| condition | result | met |
|---|---|---|
| net Sharpe >= 0.3 | -0.07 (gross -0.01) | no |
| alpha on TSMOM, t >= 2 | -0.35 Sharpe equivalent, t -1.9 | no |
| above the null 95th percentile | 95th 0.16; 31% of shifted signals do at least as well | no |
| positive in two of three periods | -0.17 / -0.03 / +0.04 | no |

## What the numbers say
* The signal is mostly trend in another form: z correlates 0.34 with the 12-month sign and 0.37 with the 13-week move.
  With those controls its coefficient on next-week return is -0.013 vol units per unit z (t -0.6); the 12-month sign
  keeps its own (+0.071, t 2.4). The identically built TSMOM book earned Sharpe 0.52 over the same weeks.
* No asset class rescues it (best equity +0.16, all others between -0.09 and +0.06).
* Extremes: when hedgers were very short (z >= 1.5) the long earned +0.11 vol units the next week, the same as an
  ordinary long week (+0.10). When hedgers were very long, the short lost (-0.02). That is asset drift, not a premium.
* The crowding-reversal reading is this book with the sign flipped: gross Sharpe +0.01 before costs, nothing to trade.
* Timing: the aligned move between the Tuesday reference date and Friday publication is about zero (-0.001 per unit),
  so nothing was being priced in before release either; there is simply no information in the level.
* Money: at USD 1M with a 10% vol target the book would have lost roughly 0.7% a year after costs; profitable only in
  2013, 2020, 2022 and 2024.

## Investment decision
Do not trade COT hedging pressure or its reversal on these 20 markets. Invalidation of this null would need a
different, separately registered definition (for example the TFF leveraged-fund or disaggregated managed-money split),
which the 2026-12-01e reset does not justify on this evidence. No shared-book test with CE-M1-R0 was run because the
standalone gate failed.

## Proposed LOG entry (not edited here)
* H-COT-HP-001 | hedging pressure from CFTC COT (minus z of commercial net / open interest, 156 weeks, weekly reset)
  adds return beyond trend | ECON-001 (literature: de Roon et al. 2000; Basu and Miffre 2013; Wang 2003) |
  TESTED-NEGATIVE 2026-12-01: net Sharpe -0.07, alpha on TSMOM t -1.9, null 95th 0.16, periods -0.17/-0.03/+0.04;
  extremes equal plain drift; reversal reading also null | research/econ/COT-HP/results.md
