# Cross-asset carry: economics (Track D, 2026-12-01)

What it is. Carry is the return an investor earns if prices do not move: for a futures contract, the gap between the
near and the next contract, annualised. Positive carry means the next contract is cheaper than the near one (commodity
backwardation, a high-yield currency's forward discount, a bond whose coupon exceeds its financing cost, an equity
index whose dividend yield exceeds the funding rate). Koijen, Moskowitz, Pedersen and Vrugt (Journal of Financial
Economics, 2018) define it this way for every asset class.

Why the return exists. Three overlapping explanations, all measured in the literature:
* Insurance. Commodity producers hedge by selling forward; speculators who take the other side are paid a premium,
  which shows up as backwardation (Keynes and Hicks, measured as the basis effect in Gorton, Hayashi and Rouwenhorst
  2013 and Bhardwaj, Gorton and Rouwenhorst 2015).
* Failure of uncovered interest parity and the expectations hypothesis. High-yield currencies do not depreciate by
  the full rate differential on average; steep curves do not fully predict rising short rates. Koijen et al. reject
  both in favour of time-varying risk premia.
* Crash and liquidity risk. Carry positions lose together in global recessions and funding squeezes (Brunnermeier,
  Nagel and Pedersen 2008 for currencies; carry downturns in 1972-75, 1980-82 and August 2008 to February 2009 in
  Koijen et al.). The premium is partly payment for holding that risk.

Who bears the opposing risk. Hedgers who need to sell forward (producers, exporters, foreign asset holders hedging
currency), borrowers in low-yield currencies, and investors who pay up for safety (holders of short, low-carry
positions in bad states).

Conditions that support it. Stable or improving risk appetite, abundant funding liquidity, large and persistent rate
or term-structure differences, and inventories that keep curves steep. Carry does not need large price moves, which
is why it is a candidate complement to trend in the 2010s and 2023-26 conditions (research/history/economic-drivers.md).

When it fails. Sudden de-risking: global recessions, funding crises, central bank surprises that close a rate gap,
commodity supply shocks that flip backwardation to contango. Losses are typically fast and skewed negative, the
opposite of trend's profile in 2008. It also fails when a differential is real compensation for expected price change
(a currency with high inflation that keeps falling).

Published benchmark rule. Koijen et al.: within each asset class, rank instruments by carry and hold a demeaned rank
weighted long/short portfolio, rebalanced monthly, classes combined with equal risk; reported global carry factor
Sharpe about 1.2 (1.12 for carry smoothed over 12 months, used for seasonal markets). A time-series version (long when
carry is positive, short when negative) is also reported. Both are implemented here with fixed parameters
(registration.md).

Specific limits for our universe. Only 20 markets: rates are four points on one US curve, so cross-sectional rates
carry is a curve trade, not a cross-country bond trade; equity carry compares three US indices and the dollar Nikkei;
FX has four currencies against the dollar. The cross-sectional sleeve is therefore thinner than the published one and
its results cannot be read as a replication of the paper's breadth.
