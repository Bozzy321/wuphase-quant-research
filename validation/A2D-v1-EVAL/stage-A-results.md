# A2D-v1 evaluation, Stage A: reserved markets (run 2026-11-30 under evaluation-protocol.md and amendment 1)

Universe 6C 6S PL PA HO RB ZL ZM HE YM, 2009-06-01 to 2022-12-31 (yearly statistics 2010-2022), frozen A2-D through the
verified harness against the corrected base, identical code, risk, costs and execution. 14 pre-specified runs, each run
once (QC project 40112505). Within each strategy every output run has the same final equity (trades identical): valid.
These are the first and only strategy runs on these markets in this programme.

## Outcome under the registered criteria: PASS, labelled FRAGILE and COST-DOMINATED
| Criterion (fixed before the run) | Value | Met |
|---|---|---|
| (a) A2-D minus base, mean yearly difference > 0 | +0.52 pp/yr (t +0.56; 2010-15 +1.40, 2016-22 -0.24; 8 of 13 years positive) | yes |
| (b) A2-D CAGR > 0 at 1x | +1.03% | yes |
| (c) continuation value beyond session 60 > 0 | +4,752k vs a session-60 cap (yearly mean +0.037, t +1.57) | yes |
| (d) A2-D minus base > 0 under 2x slippage | +0.71 pp/yr (t +0.69) | yes |
| FAIL test: (a) < 0 with t <= -1, or (b) <= 0 | not triggered | |
| Stress label "fragile": A2-D CAGR <= 0 at 2x | -0.00% | FRAGILE |
| Stress label "cost-dominated": A2-D CAGR <= 0 at 3x | -0.93% | COST-DOMINATED |

Reading, as the mandate requires: this is preliminary evidence that A2-D's relative behaviour transfers to markets it
was not developed on. It is weak evidence (the difference is not statistically distinguishable from zero and is
negative in the second half) and it is not evidence of an investable edge: on these markets the strategy is close to
zero after realistic costs and below zero at 2x slippage. No parameter is changed; A2D-v1 proceeds to Stage B and the
prospective record unchanged.

## Performance (returns are excess over cash: QC credits no interest and futures are unfunded)
| Run | CAGR | Real. vol | Sharpe | MaxDD | Commissions | Final | CAGR at 12.21% vol |
|---|---|---|---|---|---|---|---|
| A2-D 1x | +1.03% | 12.61% | 0.14 | -30.0% | 410,073 | 11,500,182 | +1.03% |
| Base 1x | +0.57% | 12.64% | 0.11 | -31.0% | 448,711 | 10,798,672 | +0.58% |
| A2-D 2x | -0.00% | 12.62% | 0.06 | -31.7% | 383,453 | 9,999,482 | |
| A2-D 3x | -0.93% | 12.59% | -0.01 | -33.1% | 358,369 | 8,808,394 | |
| A2-D roll 3x | +0.67% | 12.60% | 0.11 | -30.6% | 400,875 | 10,942,993 | |
| Base 2x | -0.69% | 12.66% | 0.01 | -32.7% | 407,683 | 9,107,301 | |
| Base 3x | -1.75% | 12.66% | -0.07 | -37.2% | 376,689 | 7,864,735 | |
| Base roll 3x | +0.16% | 12.64% | 0.08 | -31.5% | 433,187 | 10,218,868 | |

Yearly (A2-D / base, %): 2010 +2.5/+3.5, 2011 -15.3/-15.8, 2012 -6.1/-3.3, 2013 +8.9/+5.2, 2014 +19.6/+15.5,
2015 +1.4/-2.5, 2016 -9.3/-4.9, 2017 +18.7/+17.3, 2018 -6.6/-6.5, 2019 -9.7/-11.7, 2020 +11.6/+17.9, 2021 +7.3/+4.5,
2022 -1.8/-4.7. Cost stress differences (A2-D minus base): 3x +0.88 (t +0.98), roll 3x +0.58 (t +0.63).

## Costs, turnover, risk, concentration
* Gross trading P&L A2-D +7,733k; slippage 5,821k; commissions 403k; net +1,509k. Slippage consumes 75% of gross
  (base: gross +7,405k, slippage 6,155k, commissions 443k, net +807k). The large tick values of several reserved
  markets (PA $50, HE $10, ZM $10) against their risk per contract make the one-tick model expensive. This is the main
  reason for the fragile label and is consistent with the discovery finding that absolute returns are execution bound.
* Contracts traded: A2-D 168,462, base 184,419 (A2-D trades 9% less).
* Ex-ante held risk mean 10.62% (p95 16.49%) vs daily-target 10.48%; worst day -10.97%, worst 5 days -11.96%, worst 21
  days -12.48%; CVaR1 -3.39%, CVaR5 -1.87% (base: worst day -10.41%, 21 days -13.29%, CVaR1 -3.44%).
* Margin / equity mean 5.8%, max 14.6%; gross notional / equity mean 1.49, max 3.90.
* Concentration: the largest single market carries 41% of ex-ante risk on average (discovery: about 20%). Six risk groups
  with YM and HE alone in theirs, no bond futures and positive commodity correlations concentrate risk. This universe
  is a far less diversified portfolio than discovery.

## By exposure group (P&L $k, from asset-class P&L of the combined portfolio; fx = 6C 6S, livestock = HE)
| Group | A2-D | Base | A2-D minus base |
|---|---|---|---|
| No known prior exposure (6C 6S HE) | -1,503 | -1,416 | -87 |
| Uncertain prior exposure (ZL ZM HO RB PL PA YM) | +3,012 | +2,224 | +788 |
| Combined | +1,509 | +807 | +702 |
Class detail A2-D / base: ags +649/+468, energy +2,162/+1,915, equity +2,026/+1,428, fx -2,882/-3,222,
livestock +1,379/+1,806, metals -1,825/-1,587.
Caveat required by the protocol: the no-known-exposure group's sign disagrees with the combined result (A2-D slightly
behind the base there). The improvement comes from the markets whose prior exposure is uncertain.

## Lifecycle (net P&L by holding band, $k; A2-D vs base)
| Band | A2-D net (gross) | trades alive | Base net (gross) | trades alive |
|---|---|---|---|---|
| 0-5 | -367 (+286) | 886 | -727 (+244) | 1631 |
| 6-20 | -1,095 (+11) | 487 | +736 (+2,306) | 772 |
| 21-60 | -1,659 (-366) | 265 | -287 (+1,738) | 393 |
| 61-130 | +199 (+1,424) | 108 | -513 (+761) | 145 |
| 131+ | +4,492 (+6,439) | 63 | +1,667 (+2,425) | 43 |
Continuation value over a session-60 exit: A2-D +4,752k, base +1,254k. Over an f60-flip exit: A2-D +2,115k, base
+2,408k. Exceptional-winner participation: A2-D's 131+ band earns +71.3k per trade vs the base's +38.8k. Medium-term
(6-60 sessions) is loss-making for A2-D here; the pattern seen in discovery (value in extended trends, not medium-term
trades) is reproduced and is stronger, which means the strategy depends on a few long trends in these markets.
Mature winners (M4, A2-D, from session 60 to exit): 55 trades with 1-3 U0 progress net +2,594k; 18 with 3+ U0 net +216k.

## Limitations
* Ten markets with shared drivers (energy pair, soy pair, precious pair, two currencies) are not ten replications.
* The per-market P&L table was not part of the pre-specified outputs (OUT 4 prints asset classes, not markets); the
  exposure split uses asset classes, which coincide exactly with the exposure groups here.
* The one-tick slippage model is a single assumption; the 2x and 3x stresses are the registered sensitivity.

## Backtest ids (project 40112505)
AD4 4d901ac90f8b0c14a199f47d7e37417d, AD6 cf6307fc6d6ba7e40302ce14018886d9, AD2 97fda2726b03daed9bd4a695f3cc22cd,
AD3 8caba2dcd2a22a65eae7a0776c800598, AB4 abed640b9de132f68b9b04e7e4cd3def, AB6 02ba90577c9454b8db3ff46af3e2ba46,
AB2 e69685bdc5db8b446a9dd5050508487e, AB3 cd42ac618c6ecf2c6946f7c284c2abb3, ADC2 ede33f9a85f404883dffd382fe14ec82,
ADC3 d14fde5a057825f0e60851ed4a1f2288, ADCR 616c9aa128e73ba0f31be458959e3e6c, ABC2 355bc6e508648891c8336850222e13f2,
ABC3 9d1a1b29b1b71777eee3b3500abd15f7, ABCR dfb5d44a7dece654e414401585eb20ab.
