# Cross-asset value: economics and why it is not tested here (Track D, 2026-12-01)

What it is. Buy assets that are cheap relative to a fundamental anchor and sell expensive ones. For futures, Asness,
Moskowitz and Pedersen (Journal of Finance, 2013) use: commodities, the log of the average spot price 4.5 to 5.5 years
ago over today's price (a five-year reversal); currencies, the five-year change in purchasing power parity (real
exchange rate); bonds, the five-year change in yields; equity indices, aggregate book to market.

Why the return exists. Overreaction and slow mean reversion of fundamentals, and risk: cheap assets are cheap because
they are distressed. Value and momentum are negatively correlated within and across asset classes, so the combination
diversifies (AMP 2013; Ilmanen et al. 2021 over a century).

Who bears the opposing risk. Holders of expensive, popular assets; value is paid for buying what others are selling
after long declines.

Conditions that support it. Mean-reverting fundamentals (inventories, real exchange rates, real yields).

When it fails. Persistent regime changes (a commodity in structural surplus, a currency with sustained inflation), and
periods when momentum is strong, because value is short the winners trend is long.

Why it is not tested natively now. QC futures data used here start in 2009 (2007 for some markets). A five-year
look-back means the first signal is in 2014, leaving about 12 years, or roughly two to three non-overlapping five-year
periods per market. With 20 markets and a signal that changes slowly, the test would have very few independent bets
and could not discriminate a premium from noise. The better instruments (PPP, book to market, real yields) need
external macro data that would break the QC-only rule. Recommendation: keep value as offline context from AQR's Value
and Momentum Everywhere factor file (1972 onward, sources.md row 13) and revisit only if longer licensed futures history
is approved (sources.md section 4). No registration is made, so no test was run and nothing was searched.
