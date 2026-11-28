# CTA-COST-STRESS-001 results (confirmatory, run 2026-11-28)

Native LEAN, QC project 40112505, discovery period, R1 measurement copy, settings COST_MULT and ROLL_MULT only.
Slippage multiplies the frozen tick slippage per side; "Roll 3x" = roll legs pay 3x while every other trade stays 1x.
The 1x rows are the frozen runs (base C1 15,853,016; A2-D 19,291,357; weekly 23,775,820), reproduced exactly.
"Fees" is QC commission only; slippage is in the fill prices and therefore in CAGR, not in the fees column.

| Strategy | Scenario | CAGR | Sharpe | MaxDD | Fees | Final |
|---|---|---|---|---|---|---|
| Base (C1) | 1x | 3.45% | 0.33 | -25.3% | 549,452 | 15,853,016 |
| Base | 2x | 1.91% | 0.21 | -31.5% | 495,504 | 12,931,214 |
| Base | 3x | 0.36% | 0.09 | -40.6% | 447,718 | 10,500,208 |
| Base | Roll 3x | 2.96% | 0.29 | -27.4% | 532,492 | 14,865,277 |
| A2-D (primary) | 1x | 4.96% | 0.45 | -21.5% | 533,753 | 19,291,357 |
| A2-D | 2x | 3.54% | 0.34 | -27.0% | 485,462 | 16,027,259 |
| A2-D | 3x | 1.95% | 0.22 | -32.3% | 436,188 | 12,999,181 |
| A2-D | Roll 3x | 4.37% | 0.40 | -23.7% | 512,905 | 17,861,682 |
| Weekly (challenger) | 1x | 6.59% | 0.54 | -22.5% | 474,541 | 23,775,820 |
| Weekly | 2x | 5.38% | 0.46 | -26.2% | 437,324 | 20,380,062 |
| Weekly | 3x | 4.25% | 0.38 | -30.8% | 404,573 | 17,605,720 |
| Weekly | Roll 3x | 6.03% | 0.51 | -24.2% | 456,621 | 22,157,369 |

## Cost drag (yearly, 2010-2022, vs the same strategy at 1x)

| Strategy | 2x | 3x | Roll 3x |
|---|---|---|---|
| Base | -1.58 pp/yr | -3.20 | -0.49 |
| A2-D | -1.48 | -3.14 | -0.61 |
| Weekly | -1.22 | -2.41 | -0.54 |

Every year is worse under every stress for every strategy (0/13 positive), as expected.

## Candidate minus base / candidate minus candidate, same scenario (yearly)

| Comparison | Scenario | Mean pp/yr | t | 2010-15 | 2016-22 | Years positive |
|---|---|---|---|---|---|---|
| A2-D - base | 1x | +1.61 | +3.50 | +1.53 | +1.67 | 10/13 |
| A2-D - base | 2x | +1.70 | +3.49 | +1.70 | +1.70 | 11/13 |
| A2-D - base | 3x | +1.67 | +3.74 | +1.53 | +1.79 | 10/13 |
| A2-D - base | Roll 3x | +1.49 | +3.36 | +1.35 | +1.61 | 10/13 |
| Weekly - A2-D | 2x | +2.12 | +2.47 | +1.62 | +2.56 | 10/13 |
| Weekly - A2-D | 3x | +2.59 | +2.95 | +2.20 | +2.93 | 10/13 |
| Weekly - A2-D | Roll 3x | +1.93 | +2.20 | +1.48 | +2.31 | 10/13 |
| Weekly - base | 2x | +3.82 | +3.50 | +3.32 | +4.26 | 11/13 |
| Weekly - base | 3x | +4.26 | +3.78 | +3.73 | +4.71 | 12/13 |

## Interpretation

1. A2-D's advantage over the corrected base is insensitive to costs (+1.5 to +1.7 pp/yr, t 3.4 to 3.7 in every
   scenario, positive in both halves). It is not a cost artefact.
2. Absolute viability is cost-sensitive for all three: at 3x slippage the base is close to zero (0.36%) and A2-D falls
   to 1.95%. Execution quality matters as much as any signal choice examined here.
3. Weekly execution has the smallest cost drag (about 20% less than daily A2-D at 2x and 3x), so its edge over A2-D
   widens as costs rise. These weekly rows are the frozen unguarded challenger; the matched ex-ante risk version (W2)
   was not cost-stressed (not registered), so the selection rule's "matched risk under 2x" cell is not available for
   weekly and the challenger already fails the matched-risk test at 1x (CTA-WEEKLY-RISK-001).
4. Adverse roll costs are a modest drag (-0.5 to -0.6 pp/yr) for all candidates.

## Backtest ids (project 40112505)
CB2 d95d18ffa41a64662f24d92f18820c62, CB3 3ef1dd90adce0bd7d819ac3a43615de2, CBR 3bf80cfa091775776e7479834d36bb33,
CD2 54d83301cb0a7fa1f7eb50f01822f3b9, CD3 29510b57dd0e6b85243e6b9bd7d227a0, CDR 2609bf71e5013954b6041a51a96e4511,
CW2 fbd93d3bbd15f2ca41a951e624b48bf3, CW3 ed2216fef58198329841a5cf953449c1, CWR dc6a229521986f428d8a8dee22042e3b.
1x references: RB (base) e15cf601800d3820a6ca5859d12af6d8, W0 (A2-D) 7a11ca01a3ea0ee2d1b149575e51a9d0,
W1 (weekly) a9634960cf02683492e860d8c5d2e84f.
