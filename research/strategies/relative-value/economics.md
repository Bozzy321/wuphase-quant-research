# Relative value between economically connected markets: economics (Track D, 2026-12-01)

What it is. Trade the spread between two markets that share a fundamental anchor, betting that unusual divergence
narrows. The bet is on convergence, so it is economically opposite to trend (which bets on divergence persisting).

Why the return exists. Liquidity provision and limits to arbitrage: temporary demand shocks in one leg (index
rebalancing, hedging flows, a large participant's roll, a supply disruption in one grain) push a spread away from its
anchor, and whoever absorbs the flow is paid when the shock fades. Gatev, Goetzmann and Rouwenhorst (Review of
Financial Studies, 2006) document excess returns to pairs that diverge by two historical standard deviations in US
equities and attribute them to a common latent factor and liquidity provision.

Economic anchors used here (fixed before any run):
* Adjacent Treasury maturities (ZT/ZF, ZF/ZN, ZN/ZB): the expectations hypothesis plus a slowly moving term premium
  tie neighbouring yields; curve dislocations from supply and hedging flows tend to be corrected.
* Corn and wheat (ZC/ZW): substitutes in animal feed.
* Soybeans and corn (ZS/ZC): competition for the same acreage at planting.
* Gold and silver (GC/SI): shared monetary demand.
* Euro and sterling against the dollar (6E/6B): close economic integration; the EUR/GBP cross is the spread.

Who bears the opposing risk. Liquidity demanders who need to trade one leg now, and investors exposed to the
divergence persisting.

Conditions that support it. Stable fundamental relationships, ordinary hedging and rebalancing flows, normal funding.

When it fails. When the anchor itself moves: a regime change in monetary policy (2022 re-shaped the whole curve),
a structural shift in one leg's supply or demand (silver's industrial demand, an ethanol mandate for corn, Brexit for
sterling), or a funding crisis that widens all spreads at once (LTCM in 1998). Losses come when the spread keeps
diverging, the same states where trend gains; that is the source of diversification and of the risk.

Published benchmark rule. Gatev, Goetzmann and Rouwenhorst: normalised price spread, open when it diverges by two
standard deviations of its formation window, close when it crosses back, limit the holding period to the trading
window (six months). Implemented in risk units with fixed parameters (registration.md).

Limits. Seven pairs drawn from our 20 markets; the three curve pairs are strongly related to each other, so effective
breadth is smaller than seven. Duration neutrality is approximated by equal volatility legs, not by DV01.
