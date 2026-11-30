# SB-007b Cost attribution, Stage B runs, A2-D (BD2) and base (BB2), all orders (2026-11-30)

Every filled order of both runs (A2-D 42,447 orders, base 51,350) split into components, in USD, by fill date
(window = fills from 2023-01-01; pre = 2009-06 to 2022-12). Contract multipliers and ticks: standard exchange specs
(ZT and ZF at today's tick sizes). Execution facts from EX-001: the fill is the next regular-session open quote on the
order's side plus exactly 1 tick model slippage.

| | A2-D window | base window | A2-D pre | base pre |
|---|---|---|---|---|
| Contracts | 73,495 | 68,330 | 217,922 | 224,377 |
| Commissions (exact) | 181k | 168k | 534k | 549k |
| Modelled slippage, 1 tick per contract (exact) | 786k | 734k | 2,341k | 2,414k |
| Fill minus submission mid (all components) | 803k | 790k | 6,128k | 6,131k |
| of which rolls | 335k | 257k | 1,418k | 1,226k |
| Residual after the model tick: execution half-spread plus decision-to-execution movement | 17k | 56k | 3,787k | 3,717k |

## What can and cannot be separated
* Exact: commissions and the modelled slippage (a fixed 1 tick per contract that LEAN adds to the opening quote).
* Not separable from the order records alone: the bid-ask half-spread at the execution open and the price movement
  between the decision and the open. The submission quote recorded by LEAN is the last regular-session quote before
  19:00 and is often wide: using it, "half-spread" comes out at 1,063k (A2-D window) and "movement" at -1,045k, which
  mostly reflects stale, wide closing quotes rather than real costs or real favourable drift. Those two lines are
  therefore not reported as costs.
* EX-001's 64-order sample gives the missing piece: median spread at the regular open 2.0 ticks, so a typical
  execution half-spread of about 1 tick; and the open versus the first post-decision quote showed no systematic drift
  for ordinary orders (median -1 tick). On that basis the window residual of 17k for A2-D means the execution
  half-spread (very roughly one tick per contract, of the order of 0.7M to 0.8M) was offset by favourable movement of
  similar size between decision and open. With this sample size that movement is noise, not an edge.
* Pre-2023 the residual is large (3.8M for both runs, about 17 USD per contract against 0.2 USD in the window): submission quotes in the older data are
  wider still, and DD-007 bad quote opens add to it. Treat pre-2023 residuals as data-quality noise, not cost.

## Reading
* Transaction cost that is certain and recurring: commissions plus 1 tick model slippage plus about 1 tick of
  spread, so roughly 2 ticks plus fees per contract (A2-D window: 0.97M modelled, plus an estimated 0.7M to 0.8M
  spread). This is what better execution could influence, partly.
* Decision-to-execution movement is market risk taken during a 14.5 hour wait. It averaged near zero in the sample
  and is not recoverable by "better execution" except by trading earlier in the overnight session, which would buy
  thinner liquidity (overnight median spread 1 tick, but p90 7.7 ticks at the first quote).
* A2-D versus base in the window: A2-D traded 7.6% more contracts and paid 13k more commission and 52k more modelled
  slippage; roll costs are 78k higher for A2-D (it carries more positions through rolls). The comparative cost
  difference is about 0.1M over four years, small against the 0.5 pp a year A2-D minus base margin (about 0.4M).
* Stage A remains a PASS with its label: the margin (+0.52 pp a year) is of the same order as the execution-price
  uncertainty found in its thin markets (SB-007 s5).
