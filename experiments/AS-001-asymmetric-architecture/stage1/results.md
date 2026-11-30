# AS-001 stage 1 results (research node, 2026-11-30)

Exploratory, risk units, 20 discovery markets, 2011-07 to 2026-10 (inspected data), cost 0.02 per unit of risk
turnover, ex-ante risk from the trailing 63-session covariance of r known at the close. Code: as001_stage1.py (run as
committed in project 40208954, node2.ipynb; output saved through the QC files API). Registration and the six
clarifications of mandate 2026-11-30d are implemented as written in the code header. B = equal starting budgets (no
final rescale; aggregate risk may fall). M = every day rescaled to 10% ex-ante risk. CAGR and drawdowns are of the
compounded daily return with 10% ex-ante target; no interest, carry or financing (labelled absent).

## Arms, BLEND20-260 direction
| arm | CAGR | vol | SR | max DD | Calmar | longest underwater (sessions) | worst month / quarter | 2011-22 | 2023-26 | 2011-07..10 / 2020-02..04 / 2022 |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 symmetric (B = M) | 5.51% | 11.0% | 0.54 | -28.6% | 0.19 | 1060 | -7.1% / -12.5% | +186.2% | -18.8% | +8.4 / +11.7 / +23.5% |
| A1 long-only B | 4.23% | 8.3% | 0.54 | -16.7% | 0.25 | 709 | -7.0% / -12.9% | +95.4% | -1.8% | +7.0 / +7.2 / +4.6% |
| A1 long-only M | 5.15% | 10.7% | 0.52 | -22.0% | 0.23 | 1204 | -7.7% / -13.0% | +145.0% | -10.2% | +6.9 / +10.7 / +3.2% |
| A2 80/20 B | 4.49% | 8.6% | 0.55 | -20.0% | 0.22 | 1176 | -6.0% / -10.4% | +129.5% | -13.1% | +6.3 / +10.4 / +7.2% |
| A2 80/20 M | 5.61% | 10.8% | 0.56 | -24.1% | 0.23 | 1176 | -7.5% / -12.9% | +180.9% | -16.0% | +8.1 / +12.3 / +8.9% |
| A3 protective shorts B | 3.83% | 8.4% | 0.49 | -17.3% | 0.22 | 1405 | -7.1% / -13.2% | +89.4% | -4.7% | +7.8 / +9.3 / +5.7% |
| A3 protective shorts M | 4.68% | 10.7% | 0.48 | -22.7% | 0.21 | 1204 | -7.7% / -13.1% | +134.3% | -12.4% | +7.6 / +12.6 / +5.3% |
| A4 defensive cash B | 3.38% | 7.8% | 0.47 | -16.7% | 0.20 | 709 | -7.0% / -12.9% | +72.9% | -2.5% | +7.9 / +7.4 / +5.3% |
| A4 M (relevered = A1 M) | 5.15% | 10.7% | 0.52 | -22.0% | 0.23 | 1204 | | +145.0% | -10.2% | |
Rolling 3-year annualised minimum / median: A0 -10.2% / +7.5%; A1 B -3.1% / +2.9%; A2 B -6.4% / +4.5%; A3 B -3.7% / +2.2%;
A4 B -3.0% / +2.1%. Rolling 5-year minimum: A0 -2.0%, A1 B -1.1%, A2 B -1.7%, A3 B -1.8%, A4 B -1.7%.

Sleeve budgets versus actual share of ex-ante portfolio variance (budget mode, time average): A0 long side 0.53 of
variance; A2 long sleeve 0.98, short sleeve 0.02 (budget 0.8 / 0.2 standalone: the short sleeve diversifies, so it
carries almost no net risk); A3 long 0.99, protective 0.01.
Short sleeves (budget mode): A0 shorts +19.2% compounded (2011-22 +45.4%, 2023-26 -18.0%), +6.8% in the long sleeve's
worst 5% of months (long sleeve -42.1% in those months); A2 shorts +4.2% (+10.6%, -5.9%), +2.7% in those months; A3
protective shorts -5.8% (-3.0%, -2.9%), +0.4% in those months.

Key comparison (A1 budget relevered to each arm's realised max drawdown; full-sample leverage, descriptive only):
A0 5.51% vs A1 x1.81 7.23%; A2 4.49% vs A1 x1.21 5.06%; A3 3.83% vs A1 x1.04 4.39%; A4 3.38% vs A1 x1.00 4.23%.
In 2011-22 alone A0 (+186%) trailed A1 x1.81 (+218%), A2 (+130%) slightly beat A1 x1.21 (+123%); in 2023-26 every short
or defensive arm trailed.

## Arms, 12-month monthly direction (slow variant)
| arm | CAGR | vol | SR | max DD | Calmar | UW | 2011-22 | 2023-26 |
|---|---|---|---|---|---|---|---|---|
| A0 symmetric | 8.02% | 10.6% | 0.78 | -20.1% | 0.40 | 573 | +151.0% | +34.0% |
| A1 B | 4.79% | 9.0% | 0.56 | -17.2% | 0.28 | 633 | +68.1% | +24.1% |
| A1 M | 5.97% | 10.5% | 0.60 | -22.8% | 0.26 | 666 | +93.5% | +28.6% |
| A2 B | 5.46% | 8.1% | 0.69 | -19.1% | 0.29 | 683 | +85.9% | +24.1% |
| A2 M | 7.21% | 10.5% | 0.71 | -22.9% | 0.31 | 683 | +123.6% | +33.6% |
| A3 B | 4.36% | 9.0% | 0.52 | -17.1% | 0.25 | 635 | +58.6% | +23.3% |
| A3 M | 5.55% | 10.6% | 0.56 | -23.4% | 0.24 | 693 | +81.4% | +28.8% |
| A4 B | 4.19% | 8.4% | 0.53 | -16.1% | 0.26 | 725 | +55.6% | +22.4% |
A0 shorts +55.8% (2011-22 +46.7%, 2023-26 +6.2%) and +23.8% in the long sleeve's worst 5% of months (long sleeve
-54.6%). A2 shorts +8.9%; A3 protective shorts -6.4% (-0.2% in those months).
Key comparison: A0 8.02% vs A1 x1.19 5.61%; A2 5.46% vs A1 x1.13 5.35%; A3 4.36% vs A1 x1.00 4.77%; A4 4.19% vs A1 x0.93 4.50%.

## Profit policies (BLEND direction; A0 and A2)
| | CAGR | vol | SR | max DD | Calmar | 2023-26 | top 5% A0-P0 episodes retained (per unit vol) | capture of own MFE on them | giveback | all other episodes |
|---|---|---|---|---|---|---|---|---|---|---|
| A0 P0 | 5.51% | 11.0% | 0.54 | -28.6% | 0.19 | -18.8% | 1.00 (1.00) | 0.66 | 2.30 | -3.53 |
| A0 P1 matched | 4.88% | 11.1% | 0.48 | -31.1% | 0.16 | -22.7% | 1.03 (1.02) | 0.69 | 2.05 | -3.76 |
| A0 P2 budget | 3.28% | 7.8% | 0.45 | -19.3% | 0.17 | -14.5% | 0.69 (0.98) | 0.74 | 1.10 | -2.55 |
| A0 P2 matched | 4.68% | 11.3% | 0.46 | -35.9% | 0.13 | -24.2% | 1.05 (1.03) | 0.73 | 1.76 | -3.90 |
| A0 P3 redistribute | 4.01% | 10.6% | 0.42 | -30.7% | 0.13 | -22.3% | 1.01 (1.05) | 0.75 | 1.53 | -3.83 |
| A0 P4 cash | 3.82% | 8.5% | 0.48 | -22.3% | 0.17 | -14.6% | 0.80 (1.04) | 0.70 | 1.53 | -2.94 |
| A2 P0 budget | 4.49% | 8.6% | 0.55 | -20.0% | 0.22 | -13.1% | 0.70 (0.90) | 0.65 | 1.66 | -2.37 |
| A2 P1 matched | 5.00% | 10.8% | 0.51 | -24.1% | 0.21 | -17.8% | 0.91 (0.93) | 0.68 | 1.90 | -3.20 |
| A2 P2 budget | 2.18% | 5.6% | 0.41 | -13.4% | 0.16 | -7.6% | 0.46 (0.91) | 0.72 | 0.80 | -1.69 |
| A2 P2 matched | 4.41% | 10.8% | 0.46 | -23.7% | 0.19 | -18.6% | 0.92 (0.95) | 0.70 | 1.75 | -3.36 |
| A2 P3 | 3.13% | 8.0% | 0.43 | -17.3% | 0.18 | -13.2% | 0.68 (0.95) | 0.73 | 1.11 | -2.51 |
| A2 P4 cash | 3.08% | 6.6% | 0.50 | -15.1% | 0.20 | -9.3% | 0.55 (0.93) | 0.69 | 1.11 | -1.96 |
(Episode P&L in units of capital fraction, common reference = top 5% of A0-P0 budget-mode episodes by P&L.) P1 in
budget mode equals P4 by construction. P4 keeps released risk as cash: its realised vol falls from 11.0% to 8.5%.

## Reading
1. H-ASYM-001 (BLEND direction): not supported. No short design beats simply holding the long book with less or more
   gross exposure at the same realised drawdown (A1 relevered: 7.23% vs A0 5.51%, 5.06% vs A2 4.49%, 4.39% vs A3 3.83%).
   80/20 standalone budgets make the short sleeve almost risk-free in portfolio terms (2% of variance) and it earned
   little. Protective equity shorts lost money and gave no protection in the long sleeve's worst months (+0.4%).
   Cutting longs to cash in equity downtrends (A4) also did not beat plain A1.
2. With the slow 12-month direction the answer reverses for the symmetric book: A0 (8.02%, Calmar 0.40) clearly beats
   long-only at the same drawdown (5.61%), its shorts earned +55.8% and paid +23.8% in the long sleeve's worst months,
   and 2023-26 was positive (+34%). 80/20 merely ties long-only; protective shorts again lose. So the value of shorts
   depends on the direction rule, not on giving shorts a special job.
3. Bearish participation (clarification 6) is what the slow symmetric book keeps and the asymmetric designs give away.
4. H-RECYCLE-001: not supported. Every profit policy lowered Sharpe and Calmar versus P0 for A0 (0.54 to 0.42 to 0.48)
   and for A2 (0.55 to 0.41 to 0.51). Policies do raise capture of the best winners' MFE (0.66 to 0.69 to 0.75) and cut
   their giveback, and keep winner P&L per unit of risk (0.98 to 1.05), but the cost appears elsewhere: lower risk-adjusted
   return overall. Leaving released risk unused (P4) gives lower drawdown only through lower risk, not better compounding.
5. Matched-mode results relever preservation features away (A4 M equals A1 M); conclusions above rely on the budget mode
   where that does not happen, with matched mode shown for comparison.
Caveats: inspected period, long-only benefits from structural drift in equity and metals (H-DRIFT-001), full-sample
leverage matching in the key comparison is descriptive, no carry. Stage 2 (native LEAN) is NOT warranted by these
results for any asymmetric arm or profit policy; the slow symmetric result is already covered by H-SLOWFREQ-001.
