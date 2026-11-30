# Archive note: payoff construction, asymmetric exposure and profit recycling (2026-11-30)

Decision (Bowen, mandate 2026-11-30e section 1): the implementations below are archived as unsupported for improving
risk-adjusted portfolio returns. They are not to be rescued by further parameter optimisation. The verdicts apply only
to the specific architectures tested; they say nothing about other payoff, asymmetry or recycling designs.

## What is archived

| Implementation | Hypothesis | Record | Why archived |
|---|---|---|---|
| Probe and scale (small initial risk, add as the trend proves itself, winners uncapped) | H-PAYOFF-001 | research/node2/results-H-PAYOFF-001.md, research/cta/SB-009-a2d-payoff | At point-in-time matched risk the net Sharpe was unchanged (0.60 vs 0.60, difference t -0.03). FIX13 and FIX23 were identical to FULL once risk was matched. Simplified blend-sign model, not the A2-D lifecycle. |
| Fixed 80/20 long/short budgets | H-ASYM-001 | experiments/AS-001-asymmetric-architecture/stage1/results.md | With the multi-speed direction it lost to the long book relevered to the same drawdown (4.49% vs 5.06%). Standalone 80/20 budgets left the short sleeve with about 2% of portfolio variance. With the 12-month direction it only tied (5.46% vs 5.35%). |
| Conditional protective shorts (equity shorts in defined risk states) | H-ASYM-001 | same | Lost money (-5.8% compounded, multi-speed; -6.4%, 12-month) and gave no protection in the long sleeve's worst 5% of months (+0.4% and -0.2%). |
| Dynamic defensive cash (cut longs to cash in equity downtrends) | H-ASYM-001 | same | Did not beat plain long-only at the same drawdown. |
| Profit recycling P1 to P4 (partial profit-taking with retained core, trailing reduction, redistribution, release to cash) | H-RECYCLE-001 | same | Every policy lowered Sharpe and Calmar for A0 and A2. |

## Findings kept (economically useful, not discarded)

* Turnover. Probe and scale cut turnover by about 35%, the only robust effect in H-PAYOFF-001.
* Failed-attempt cost. Probe and scale cut failed-attempt cost per unit of risk by about 27%, while keeping 0.93 of the
  top 5% winners. The saving was real but was offset elsewhere once risk was matched. This feeds H-PAYOFF-002
  (opportunity expenditure), which continues as an independent investigation.
* Profit capture. Recycling policies raised capture of own maximum favourable excursion on the largest A0 winners (from 0.66 to
  between 0.69 and 0.75) and cut giveback (from 2.30 to between 1.10 and 2.05, depending on policy), with winner P&L per unit of risk kept. Better
  capture on winners did not translate into better compounding because the policies also cut exposure to the next leg
  of the same and other trends.
* Short exposure in the slow symmetric book. With the 12-month monthly direction the symmetric long/short book beat
  long-only at the same drawdown (8.02% vs 5.61%, Calmar 0.40 vs 0.26). Its shorts earned +55.8% compounded (2011-22
  +46.7%, 2023-26 +6.2%) and +23.8% in the long sleeve's worst 5% of months. This is unlike the multi-speed book, where
  shorts lost 18.0% in 2023-26, and unlike the dedicated protective shorts, which lost money and did not protect.

## Standing consequence

Both long and short exposure are preserved in all new development. The new USD 1M structural CTA candidate
(experiments/CE-003-structural-cta) is symmetric long/short on the monthly direction. Records of the archived work stay
in place unchanged; nothing is deleted.
