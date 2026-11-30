# A2D-v1 evaluation, Stage B: 2023-01-01 to 2026-10-31, the 20 discovery markets (PREVIOUSLY INSPECTED PERIOD)

Run 2026-11-30 under evaluation-protocol.md and amendment 1: continuous runs from 2009-06-01 with REPORT_FROM 2023-01-01,
14 pre-specified runs, each once (QC project 40112505). Within each strategy, every output run has the same final equity.

## Classification under the protocol (exact wording)
The protocol judges Stage B by direction only: "A2-D minus base > 0 is consistent; < 0 is inconsistent. No t threshold.
It cannot by itself overturn a Stage A PASS or rescue a FAIL." The test is the mean yearly A2-D minus base difference at
the frozen (1x) settings.
Yearly A2-D / base (%): 2023 -9.5 / -8.0, 2024 -4.6 / -5.7, 2025 -6.3 / -7.5, 2026 (to 30 Oct) +0.2 / -1.0.
A2-D minus base: -1.5, +1.1, +1.2, +1.2; mean +0.50 pp/yr.  **Stage B: CONSISTENT.**
Correction: my 30 Nov interim note described Stage B as "inconsistent across cost settings". That was not the protocol
test and is withdrawn. The cost-stress comparisons are reported below as information only.
Combined outcome (amendment 1 s6): Stage A PASS (fragile, cost-dominated) and Stage B consistent. A2D-v1 continues
unchanged into the prospective record. Per the 30 Nov direction, no capital is deployed to A2-D: it improved on a weak
baseline but has not shown a viable absolute return.

## Performance in the window (excess over cash)
| Run | CAGR | Real. vol | Sharpe | MaxDD | Commissions (window) |
|---|---|---|---|---|---|
| A2-D 1x | -5.34% | 10.17% | -0.47 | -25.1% | 180,556 |
| Base 1x | -5.84% | 10.63% | -0.50 | -24.8% | 167,823 |
| A2-D 2x / 3x / roll 3x | -6.59% / -7.20% / -6.07% | | -0.59 / -0.66 / -0.54 | -27.2 / -29.6 / -26.5% | |
| Base 2x / 3x / roll 3x | -6.48% / -7.97% / -5.79% | | -0.57 / -0.72 / -0.49 | -27.4 / -29.4 / -25.8% | |
Information only (not the protocol test): A2-D minus base CAGR is +0.50 at 1x, -0.11 at 2x, +0.77 at 3x, -0.28 at roll 3x.
Yearly under stress (A2-D / base): 2x 2023 -10.5/-8.4, 2024 -5.4/-7.5, 2025 -8.0/-8.8, 2026 -1.2/+0.2;
3x -10.8/-9.7, -7.5/-8.5, -8.6/-9.9, -0.4/-2.3; roll 3x -10.1/-8.6, -5.4/-6.2, -7.2/-7.5, -0.3/+0.3.

## Equity-curve reconciliation (QC "Strategy Equity" chart, weekdays only, independent of the strategy's own report)
| | CAGR | Vol | Sharpe | MaxDD | Worst day | Worst 5d | Worst 21d | CVaR1 | Yearly |
|---|---|---|---|---|---|---|---|---|---|
| A2-D (chart) | -5.36% | 10.03% | -0.48 | -25.1% | -4.78% | -7.50% | -7.10% | -2.60% | -9.53, -4.98, -5.42, -0.43 |
| Base (chart) | -5.90% | 10.48% | -0.51 | -24.8% | -5.40% | -7.99% | -6.47% | -2.79% | -8.00, -5.71, -7.06, -1.74 |
Headline figures agree within 0.06 pp. Yearly splits differ by up to 0.9 pp because the chart samples at midnight and
the strategy at its 19:00 New York decision; on the chart's yearly figures A2-D minus base is -1.53, +0.73, +1.64,
+1.31 (mean +0.54): same classification. Stage A reconciliation: A2-D 1.01% / Sharpe 0.14 / maxDD -30.0% (chart) vs
1.03% / 0.14 / -30.0% (report); base 0.55% / 0.11 / -31.0% vs 0.57% / 0.11 / -31.0%. Stage A worst day on the chart is
-12.6% (A2-D) against -10.97% at the decision time; both are reported.

## Where the loss came from (diagnosis, not tuning)
* The loss is gross, not cost-driven: gross trading P&L A2-D -2,511k, base -2,503k; costs added A2-D 1,121k (slippage
  987k, commissions 134k), base 701k (553k, 148k). A2-D pays more slippage here.
* Equity values: A2-D 19.29M to 15.63M (-3.63M), base 15.85M to 12.59M (-3.20M). A2-D loses slightly more dollars from a
  larger starting equity, and less in percentage terms.
* By asset class ($k, A2-D / base): rates -1,581 / -1,397; fx -1,488 / -921; energy -1,231 / -1,057; ags -837 / -740;
  metals +896 / +517; equity +609 / +394. Losses are broad (four of six classes), largest in rates and FX.
* Lifecycle (net $k, trades alive at the band; trades entered from 2023): A2-D 0-5 -803 (662), 6-20 -3,423 (310), 21-60
  -862 (143), 61-130 -1,850 (51), 131+ +1,624 (25). Base 0-5 -333 (1,138), 6-20 -2,555 (487), 21-60 -334 (231), 61-130
  -773 (74), 131+ +458 (22). Long trends still paid (A2-D +65k per trade in 131+), but there were few of them and the 6-130
  session bands lost heavily. Continuation value beyond session 60 is about zero (A2-D -196k vs a session-60 cap).
* Risk: ex-ante held 8.68% (target 8.56%) for A2-D, 8.87% for the base, below the 10% target on average (covariance and
  IDM). Worst day -4.78%, worst 21 days -7.22%, CVaR1 -2.66%; margin 6.4% of equity (max 11.0%); gross notional 2.05x
  equity (max 6.35); largest market risk share 0.22; contracts traded 73,516 (base 68,336).
* Mature winners (A2-D, session 60 to exit): 21 trades with < 1 U0 progress lost 629k; 24 with 1-3 U0 progress were
  positive gross (+174k) but negative after 340k costs.
Diagnosis carried into Stream B (research/cta/SB-004): too few long trends and many failed medium-term ones across
rates, FX and energy. The next step is to separate opportunity availability from capture, using simple benchmarks
and external CTA indices on the same dates.

## Both historical evaluation datasets are now INSPECTED
holdouts/CLASSIFICATION.md is updated: the reserved markets (2009-2022) and 2023-01-01 to 2026-10-31 on the 20
markets are inspected data for all later research. The only untouched validation left is the prospective record, plus
any genuinely untouched historical source found later.

## Backtest ids (project 40112505)
BD4 99862f88f047b87d5b8a2f60469895e3, BD6 e0e60019fe48643157196921fef99f7f, BD2 76eab85bc8554c0d0298fba1cfc7f102,
BD3 32dae112a34b0a8b8728b5cd2564c332, BB4 a2aeb8ab92a84e7b3bddbdfc7239888b, BB6 7f76da6c72dbb5ff013d59552988f1ba,
BB2 118b92fd4a0c98dd3800fc84d57d9b85, BB3 dfd2256eea18a361b209d1fb575b697b, BDC2 5f94765ca53aa6478aad6d2b232ca7be,
BDC3 f54118bb288b079f3aa771315649d000, BDCR 581491949da4db198bcd6c98349bb87b, BBC2 366ad45b399a05175953ec1d6bed259f,
BBC3 907eb3f42e0caa8732c4f4a8d9d899bf, BBCR 59be0462e932c89bf0855abe4f9161aa.

## Correction 2026-11-30 (RD-001)
The lifecycle, continuation and per-trade cost figures in "Where the loss came from" excluded the 20 trades still open
on 30 Oct 2026 (harness reporting defect, "errors 20"). Corrected figures from trade-identical reruns are in
stage-B-results-R2-reporting-fix.md: continuation value beyond session 60 is +328k for A2-D (not -196k), the 21-60
band is +183k (not -862k), and the episode cost split is withdrawn. Classification, returns and asset-class figures
are unchanged.
