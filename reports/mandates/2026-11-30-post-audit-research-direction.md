# Mandate 2026-11-30 15:00 Sydney: post-audit research direction (summary of Bowen's instructions)

Accepted: SB-007 audit, Stage B reporting correction R2, shadow records, H-SLOWFREQ-001 registration.

1. A2-D: mature continuation positive in 2023-26 (beyond 60 and 21-60); weakness is many unsuccessful opportunities,
   mostly in the first 20 sessions, 61-130 also negative. Not proof that every short trade is undesirable. A2-D frozen,
   prospective record continues, no capital.
2. H-SLOWFREQ-001: run the registered five models, primary rule preserved. Contrasts: M1-D1 combined (monthly signal and
   sizing), M3-D1 signal decision frequency, M1-M3 resizing frequency, M1-M2 portfolio construction. SB-005 charged
   turnover only on signal changes; LEAN must show actual turnover, rolls, spreads, slippage, risk, margin,
   concentration, whole-contract effects. 2008 to May 2009 is a short crisis-dominated transferability test, not
   validation. Confirm coverage and warm-up per instrument; disclose differing trading dates. Keep looking for longer
   history.
3. Execution chronology: decision 19:00 New York, fill bar may open 18:00. Verify with intraday data (UTC timestamps of
   information, submission, quote availability, execution) on a bounded sample (sessions, holidays, weekend gaps, normal,
   extreme, rolls). If confirmed, build a separate execution harness with valid post-decision prices. Do not modify
   frozen A2-D or rewrite its results. Do not repair fills with the completed day's range (not available at the time).
   Investigate point-in-time quote checks, executable bid-ask, liquidity, delayed fills. No paralysis; new executable
   conclusions must account for it.
4. Cost attribution: separate commissions, bid-ask, modelled slippage, decision-to-execution movement, data
   discrepancies. The 803k is not all transaction cost. Audit candidate and baseline. Stage A pass preserved, magnitude
   within execution uncertainty.
5. Risk: weekly held risk 18.8% vs 10%; A2-D also above target in the snapshot. Study target vs effective limits;
   continue rescaling attribution (covariance, IDM, equity, vol, rounding). Slow models keep daily mandatory risk
   monitoring, margin limits, expiry and rolls.
6. Horizons and direction: all horizons, long and short; no universal long bias; separate drift, carry, direction,
   reversal, nature of repricing; strengthen long/short comparison at matched portfolio risk; gradual accumulation vs
   rapid repricing vs prolonged liquidation.
7. Families (open, not compulsory): slow structural CTA; adaptive medium-term with uncapped long participation;
   selective shorter-term on economically distinct opportunities. No more momentum-blend versions; no broad
   optimisation; archive failures quickly.
8. Capital efficiency with QC micros; smaller portfolios need not copy the 20-market design; granularity, liquidity,
   spreads, margin, diversification, costs; no hindsight market selection.
9. Research node active; metrics must match code (SB-005 asset-class "net" is gross; sleeve comparison uses full-sample
   vol normalisation): clarify or correct in versioned outputs, not blockers. LEAN for executable validation, GitHub for
   preservation.
10. Prospective record: continue A2D, BASE, WEEKLY. Scoring must use genuinely recorded decisions, never silently
   replaced by later reconstructions; visible log of missing observations and revisions; verify schedule and desktop
   requirement.
Constraints unchanged: no production changes, no original CYP modifications, no retrospective candidate selection, no
unauthorised resource usage.
