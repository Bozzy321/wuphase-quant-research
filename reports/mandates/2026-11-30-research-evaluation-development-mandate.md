# WuPhase Capital — Quantitative Research, Evaluation and Development Mandate

## 1. Overall research direction

The latest discovery-phase results are accepted.

We have made meaningful progress in developing our systematic multi-asset CTA, particularly through persistent directional exposure and improved management of established trends.

However, I do not want us to become intellectually attached to the existing strategy or assume that A2-D represents the best possible architecture.

Our objective remains to capture economically meaningful medium-term directional opportunities while allowing successful positions to develop into exceptional long-term trends.

We want medium-term movements to contribute to profitability where possible, without imposing an artificial ceiling on long-term winners.

The strategy should be capable of adapting to market behaviour rather than forcing every opportunity into predetermined holding periods, indicators or management rules.

The existing CTA is one approach towards achieving this objective. It is not the objective itself.

We must remain willing to rethink the entire architecture where the evidence justifies doing so.

---

## 2. Final interpretation of the current research

Confirm A2D-v1 as the primary candidate under the pre-registered selection rule.

The weekly challenger remains frozen and archived. Its higher historical profitability does not justify overriding the registered matched ex-ante risk requirement.

The research register should reflect the following conclusions.

### A2-D and persistent directional exposure

A2-D's improvement primarily comes from generating additional gross profitability through continued directional participation, rather than reducing transaction costs.

The strategy benefits from maintaining exposure through temporary disagreement between the blended forecast and the slower trend components.

Much of its incremental profitability occurs during the later medium-term and extended stages of a trade.

However, A2-D is not a purely directional modification because it also maintains a minimum exposure floor. Its improvement should therefore be attributed to persistent directional management and exposure retention rather than direction alone.

### Weekly rebalancing

Weekly rebalancing improves historical performance across different weekdays, so the result does not appear dependent on one particular scheduling choice.

However, its advantage weakens materially when matched to the daily strategy's ex-ante risk.

Our initial explanation that daily resizing systematically chases short-term movements that subsequently reverse is not supported as the principal mechanism.

The evidence instead suggests that maintaining greater exposure during established favourable trends contributes significantly to the improvement.

Record this as a potential new research direction: asymmetric exposure persistence.

Investigate whether exposure reductions and additions should require different economic evidence, while maintaining appropriate portfolio risk constraints.

Do not interpret this as permission to increase leverage indiscriminately or simply pyramid into winning positions.

This is a new research hypothesis and must remain separate from the frozen A2-D evaluation.

### Entry timing

The alternative entry representations tested did not demonstrate incremental timing value under the registered exploratory benchmark.

Archive the tested breakout, emerging momentum, moving-average cross and recovery representations as negative results for their specific implementations.

Do not proceed to their registered second stage.

However, do not generalise these results into a claim that entry timing is universally worthless.

The benchmark uses retrospectively available calendar-year observations and conditions on direction. It is a research benchmark, not an independently executable alternative.

We should remain open to fundamentally different representations of opportunity formation.

### Maturity and pullbacks

The original maturity-pullback interaction weakens materially under equal-trade weighting.

Record that the relationship is concentrated in long-lived trends rather than established as a general property of trade maturity.

Do not continue presenting the original interpretation as a confirmed universal mechanism.

A2-D's policy performance and our explanation for that performance are separate research questions.

### Execution and costs

A2-D retains its comparative advantage over the corrected baseline under the tested slippage and rollover stresses.

Nevertheless, absolute profitability remains sensitive to execution assumptions.

A strategy outperforming a weak benchmark does not necessarily justify allocating capital to it.

Execution quality, capital efficiency, collateral treatment, risk concentration and realistic implementation must remain important research priorities.

Preserve the contract-rounding findings. They may have particular relevance to smaller portfolios where a single futures contract represents a substantial proportion of the desired risk allocation.

---

## 3. Authorisation to proceed with frozen evaluation

I approve proceeding with the registered evaluation of A2D-v1.

Discovery is closed for this particular frozen candidate. It is not closed for the entire WuPhase research programme.

Before accessing the reserved evaluation datasets, complete the necessary procedural checks.

- Verify the frozen source files, configurations and checksums against their manifests.
- Freeze the exact market specifications for the ten reserved futures markets.
- Confirm contract multipliers, tick values, roll cycles, first-notice requirements, settlement methods and expiration handling.
- Validate data integrity and contract availability without inspecting strategy profitability during preflight.
- Freeze the exact end date of the 2023-onward evaluation.
- Clarify the treatment of a Stage A pass followed by a Stage B inconsistent result.
- Clarify whether the weekly challenger and original B will be evaluated for information only or omitted from primary evaluation runs.
- Preserve the existing performance acceptance criteria and candidate selection rules.

Any procedural amendment must be committed before the reserved data is opened.

Do not introduce new performance thresholds after observing evaluation results.

If a material implementation defect requires modifying the frozen strategy, stop, document the issue and establish an appropriate versioning and evaluation treatment.

Do not allow immaterial uncertainties or administrative details to unnecessarily delay the evaluation.

### Stage A — Reserved markets

Evaluate A2-D against the corrected baseline on the ten reserved markets during the registered historical period.

Report the combined portfolio and separately report:

- Markets with no known previous exposure: 6C, 6S and HE.
- Markets with uncertain previous exposure: ZL, ZM, HO, RB, PL, PA and YM.

Recognise that these markets are not ten independent observations and that several share economic drivers with existing discovery markets.

The absence of government bond futures from this reserved universe also changes its portfolio composition.

Interpret the results as evidence concerning market transferability, not as ten independent replications of the strategy.

### Stage B — Previously inspected time period

Evaluate the frozen candidate and corrected baseline from 2023 onward, using the committed evaluation end date.

This period must remain labelled as previously inspected because earlier CTA implementations accessed it.

The current candidate policies have not been evaluated there, but that does not make the underlying period completely untouched.

### Stage C — Prospective evaluation

Establish the genuinely prospective record under the frozen protocol.

This is our cleanest opportunity to evaluate the strategy against market outcomes that were not available during its development.

Commit the complete results from each historical evaluation stage before moving to the next.

Do not repeatedly consult reserved datasets, retune the candidate or select another strategy based on its evaluation performance.

### Evaluation measurements

Report:

- Absolute and incremental returns.
- CAGR, Sharpe and realised volatility.
- Ex-ante portfolio risk.
- Maximum drawdown and tail losses.
- Worst daily, weekly and monthly periods.
- Turnover, commissions, slippage and rollover costs.
- Margin utilisation and gross notional exposure.
- Concentration across markets and asset classes.
- Lifecycle P&L attribution.
- Medium-term profitability and continuation value.
- Exceptional-winner participation.
- Cash and collateral treatment.
- Excess returns above cash.
- Performance under the registered cost stresses.

A Stage A pass establishes preliminary transferability under the registered criteria.

It does not automatically establish a robust investment edge or authorise production trading.

Preserve all failures and inconclusive results.

---

## 4. Establish the prospective shadow portfolio

Implement the prospective shadow schedule immediately.

Do not wait for every historical evaluation or archival task to finish before establishing the forward record.

Maintain continuous strategy and portfolio state, including:

- Frozen strategy version and source checksums.
- Timestamped data availability.
- Market forecasts.
- Volatility estimates.
- Trade lifecycle classifications.
- Target contract quantities.
- Simulated or shadow holdings.
- Execution assumptions and fills.
- Contract rolls.
- Costs.
- Portfolio risk and margin.
- Daily marked-to-market performance.

Preserve records in an append-only or otherwise auditable manner.

The prospective record begins on the first genuinely operational recording date.

Do not retrospectively reconstruct missing historical predictions and describe them as prospective.

Maintain the evaluation period specified in the frozen protocol, including the minimum 12-month scoring requirement.

Do not use prospective performance to modify the frozen candidate during its evaluation period.

Any future strategy modification must receive its own version, research record and prospective evaluation treatment.

If operationally possible, maintain comparable shadow records for the frozen corrected baseline and the archived weekly challenger for diagnostic purposes only. They must not become retrospective selection alternatives.

No live capital deployment is authorised.

---

## 5. Do not freeze the entire research programme

While A2-D undergoes evaluation, independent research must continue.

We must avoid becoming stuck in a single strategy architecture, endlessly investigating increasingly marginal improvements or waiting for perfect statistical certainty before making progress.

I want three parallel research streams.

### Stream A — Frozen strategy evaluation

Evaluate A2D-v1 under the committed protocol.

Maintain strict separation from exploratory research and future strategy development.

### Stream B — Exploratory market research

Investigate market behaviour independently of the existing strategy.

This stream should be intellectually open, creative and capable of challenging our assumptions.

It does not require every individual exploratory observation to be pre-registered.

However, discoveries made during exploration must be explicitly distinguished from independently tested hypotheses.

### Stream C — New strategy development

Translate promising research discoveries into executable strategies.

These strategies do not need to be incremental modifications of A2-D.

They may involve different signal architectures, exposure policies, portfolio construction, market representations or ways of identifying and managing directional opportunities.

Register formal strategy comparisons before execution and maintain separate validation records.

Do not contaminate the existing reserved evaluation programme with new research.

These streams are conceptual research divisions and should not interfere with or replace the existing Track B session currently occupying the research node.

---

## 6. Utilise the QuantConnect research node properly

We should make significantly greater use of the research node.

We have historically relied too heavily on full native LEAN backtests to answer questions that could be investigated more efficiently through direct market observation, statistical analysis and lightweight simulations.

The research node should become our mechanism-discovery environment.

The backtesting node should remain our executable portfolio-validation environment.

Use the research node for:

- Broad market observations.
- Futures price and volatility histories.
- Trend formation and directional persistence.
- Path dependence and recovery behaviour.
- Cross-market and cross-asset relationships.
- Conditional forward distributions.
- Matched control populations.
- Counterfactual position and exposure analysis.
- Lightweight simulations.
- Alternative trend representations.
- Data integrity and contract-mapping investigations.
- Dependence-aware statistical analysis.
- Investigation of economic and behavioural mechanisms.
- Rapid elimination of weak hypotheses.

Use native LEAN for:

- Executable strategy validation.
- Actual contract selection and sizing.
- Portfolio construction and interaction.
- Margin and leverage constraints.
- Execution modelling.
- Transaction costs.
- Contract rolls.
- Risk controls.
- Full portfolio performance comparisons.

Do not treat a research-node simulation as equivalent to a native portfolio backtest.

Where possible, run independent tasks in parallel.

Do not terminate, interrupt or interfere with the existing Track B session.

Once the research node becomes available, actively utilise it rather than allowing it to remain idle while every investigation occupies the backtesting node.

If one node is unavailable, continue appropriate work through the other node or authorised local research infrastructure.

Respect computational limits, data licensing and reserved evaluation boundaries.

Avoid oversized history requests, unnecessary repeated data processing and unbounded memory usage.

---

## 7. Think beyond the existing CTA architecture

I want independent and unconventional thinking.

Do not assume the next improvement must come from adjusting momentum horizons, graduation thresholds, stop-loss distances, forecast weights or volatility estimators.

We have already tested many conventional approaches.

The fact that a particular representation failed does not necessarily mean that the underlying economic mechanism has no value.

Equally, the fact that A2-D improved historical profitability does not mean the entire existing architecture is optimal.

Consider whether we are even asking the right questions.

For example:

### Directional persistence versus entry timing

If the dominant source of economic value is directional persistence rather than precise entry timing, should we continue treating entry signals as the central component of a trend-following strategy?

Could the architecture instead focus on establishing credible directional exposure and determining when that exposure remains economically justified?

### Exposure persistence versus target chasing

A strategy that continuously calculates its theoretically optimal exposure may behave very differently from a strategy that maintains exposure until meaningful evidence justifies changing it.

Investigate whether the process of repeatedly targeting exposure is itself responsible for economic inefficiency.

Consider alternative allocation mechanisms that do not mechanically reset positions in response to minor information changes.

### Medium-term development into long-term trends

Do not assume a medium-term opportunity must eventually be classified as a different strategy.

Investigate whether the market's evolving behaviour can determine the appropriate investment horizon.

The objective is to establish credible medium-term opportunities while allowing exceptional developments to remain uncapped.

### Economic versus calendar time

A market can experience more meaningful repricing in five sessions than another market experiences in three months.

Investigate whether displacement, directional efficiency, volatility-adjusted movement, information arrival or other observable behaviour provides a better representation of trend development than elapsed calendar time.

### Trend formation and remaining opportunity

Conventional trend strength primarily describes how far a market has already moved.

That is not necessarily the same as the remaining opportunity.

Investigate whether the distribution of subsequent directional movement can be understood through alternative representations of trend formation, persistence and deterioration.

### Portfolio construction

Investigate whether we are diversifying between genuinely independent opportunities or simply allocating risk across different instruments exposed to similar economic forces.

Consider economic-driver diversification, cross-market dependence, concentration and the opportunity cost of allocating capital to weaker trends.

### Simpler architectures

Do not assume that sophistication produces better strategies.

A simpler directional policy with persistent exposure and effective risk constraints may outperform a more complex forecast-driven system.

Consider whether any current components are redundant or economically counterproductive.

These are research questions, not compulsory strategies or instructions to run every possible variant.

Develop additional ideas independently.

Challenge the assumptions behind these questions as well as the assumptions behind our existing strategy.

---

## 8. Priority research areas for the new exploratory stream

### Asymmetric exposure persistence

The weekly-rebalancing investigation suggests that reducing exposure to established favourable trends may sacrifice valuable continuation.

Investigate whether the evidence required to reduce an established position should differ from the evidence required to increase it.

Study:

- Exposure drift during favourable trends.
- The economic consequences of discretionary reductions.
- The relationship between additional exposure and subsequent returns.
- Whether continuation can be preserved under comparable ex-ante risk.
- Portfolio interactions and opportunity costs.
- Behaviour during genuine reversals and adverse volatility events.

Do not simply recreate the unguarded weekly policy under a different name.

Establish whether there is a distinct mechanism that can be implemented without relying on higher uncontrolled risk.

### Contract rounding and capital efficiency

Investigate the conversion of continuous theoretical exposure into whole futures contracts.

Examine whether contract granularity creates excessive turnover or prevents effective diversification.

Consider fractional-contract diagnostic benchmarks, standard futures and available micro futures.

Investigate practical implementation at different capital levels, including smaller portfolios.

Do not assume a strategy developed using $10 million of starting capital is directly executable at $100,000, $500,000 or $1 million.

### Trend opportunity independent of existing trades

Study the broader market population rather than restricting every observation to positions selected by our current CTA.

This is essential because the current entry and exit rules may distort the population of trends we observe.

Investigate how movements begin, develop, accelerate, recover, stagnate and reverse.

Use appropriate control populations.

Distinguish directional information from entry-timing information and remaining economic opportunity.

### Risk architecture

Investigate whether portfolio risk management unintentionally disrupts economically valuable exposure.

Consider the roles of volatility scaling, diversification multipliers, portfolio concentration, contract granularity, margin constraints and changes in risk allocation.

Our purpose is not to weaken necessary risk controls.

It is to understand whether the existing architecture represents risk and opportunity efficiently.

### Execution efficiency

Investigate why execution costs consume such a significant portion of gross profitability.

Consider decision frequency, order urgency, contract liquidity, rollover execution and unnecessary adjustments.

Evaluate improvements net of realistic execution friction.

Do not assume lower turnover is always superior, but require frequent trading to justify its economic cost.

### New strategy architectures

Where exploratory findings suggest fundamentally different approaches, develop a small number of economically justified strategy concepts.

Do not constrain every new idea to the A2-D lifecycle or existing four-horizon blend.

Maintain the existing CTA as a benchmark, not an intellectual limitation.

---

## 9. Avoid overfitting, data mining and false discoveries

Creative exploration must not become an unrestricted search for attractive historical performance.

Our research standards are designed to distinguish genuine economic mechanisms from historical coincidence.

Do not:

- Run hundreds of parameter combinations and select the best historical Sharpe.
- Repeatedly change hypotheses until statistical significance appears.
- Remove markets, years or observations simply because they reduce performance.
- Optimise thresholds to exploit a particular historical episode.
- Reuse previously inspected datasets while describing them as untouched.
- Confuse retrospective explanations with independently demonstrated mechanisms.
- Treat overlapping trade observations as independent evidence.
- Infer executable profitability from hypothetical market movements without accounting for exposure, costs and portfolio constraints.
- Abandon simplicity merely to make a strategy appear more sophisticated.

Instead, prefer research supported by:

- A reasonable economic, behavioural or mathematical explanation.
- Observable point-in-time inputs.
- Relatively few parameters.
- Appropriate controls.
- Robustness across reasonable specifications.
- Multiple market environments.
- Realistic trading costs.
- Economically meaningful effect sizes.
- Independent or prospective validation.

Maintain a record of the breadth of hypotheses investigated, including unsuccessful ones, so that research-selection and multiple-testing risks remain visible.

Use null models, block resampling, matched controls, perturbation tests and alternative explanations where they materially improve the reliability of a conclusion.

Apply statistical methods proportionately.

Do not use increasingly elaborate statistical machinery merely to create the appearance of rigour.

Pre-registration is especially important when evaluating a formal trading rule. It is not necessary to pre-register every exploratory question before looking at market behaviour.

The essential distinction is between discovering a hypothesis and independently testing it.

---

## 10. Avoid analysis paralysis

I do not want the research programme to become trapped in endless documentation, validation of immaterial details or repeated testing of minor variations.

Rigour should accelerate our understanding, not prevent us from making decisions.

Not every uncertainty needs to be resolved before continuing.

Not every research question requires a full portfolio backtest.

Not every promising observation requires an immediate trading implementation.

Not every inconclusive result deserves another round of investigation.

Distinguish between:

- Material defects that invalidate a finding.
- Important uncertainties that justify further investigation.
- Limitations that should be documented.
- Immaterial details that should not obstruct progress.

Use the simplest appropriate research method.

When sufficient evidence exists to make a reasonable decision, make it and move forward.

For each major investigation, decide whether to:

**Continue:** further investigation could materially improve our understanding.

**Implement:** sufficient evidence exists to justify an executable strategy test.

**Archive:** no convincing incremental economic value has been demonstrated.

**Rethink:** the underlying question, representation or architecture may be incorrectly formulated.

Do not continue a research direction solely because considerable time has already been invested in it.

Do not abandon an economically important idea solely because its initial implementation failed.

Distinguish failure of a mechanism from failure of its representation.

I would rather investigate several genuinely different economic mechanisms than spend months adjusting marginal features of a single strategy.

---

## 11. Research autonomy and operating workflow

I want proactive research judgement rather than mechanical execution of a checklist.

You have permission to continue through reasonable research steps without requesting approval for every individual experiment.

If evidence suggests a new direction, investigate it at an exploratory level and explain its potential relevance.

Where independent investigations can run in parallel, do so.

Where results invalidate an assumption, update our understanding and proceed accordingly.

Do not wait for individual approval merely because the next research question was not explicitly listed in this document.

A preferred operating workflow is:

1. Observe relevant market behaviour.
2. Identify a potentially meaningful mechanism.
3. Challenge it through appropriate controls and alternative explanations.
4. Determine whether it is economically significant.
5. Construct a simple executable policy where justified.
6. Register the formal comparison.
7. Validate through native LEAN.
8. Assess costs, risk and implementation.
9. Preserve the result and decide what to do next.

This workflow should guide research without becoming an inflexible bureaucratic process.

Escalate decisions involving:

- Production trading or live capital.
- Access to reserved evaluation datasets outside the approved protocol.
- Material modifications to frozen candidates.
- Serious data or implementation defects.
- Significant resource conflicts.
- Data-access or licensing restrictions.
- Major changes to the investment mandate.

Otherwise, exercise independent research judgement and maintain momentum.

---

## 12. GitHub and permanent research infrastructure

The dedicated private GitHub repository remains the permanent source of truth for the quantitative research programme.

Repository:

`Bozzy321/wuphase-quant-research`

Keep it separate from the existing WuPhase Capital website and production infrastructure.

Preserve the existing local Git history and both repository bundles until the remote migration has been verified.

Once the empty private remote repository is available, push the existing history unchanged.

Do not rewrite previous research commits or retrospectively alter original protocols.

Maintain the approved repository structure, including:

- Strategies.
- Research.
- Experiments.
- Validation.
- Infrastructure.
- Holdout protocols.
- Reports.
- Archived implementations.
- Central research register.
- Decision log.
- Data-defect register.
- Changelog.

Each formal experiment should retain its protocol, exact source code, settings, checksums, backtest identifiers, results, interpretation and limitations.

Protocols should be committed before formal execution and results committed separately afterwards.

Exploratory research should also be preserved, with its status clearly labelled.

Prioritise the preservation of current CTA sources, configurations, run records and working files.

Continue migrating accessible WuPhase, CYP, REC15 and CTA research history.

Inventory the legacy QuantConnect projects separately. Preserve relevant proprietary research without allowing unrelated historical reconstruction to obstruct current work.

Identify missing records and invalid backtests explicitly.

Do not present reconstructed historical source files as verified originals unless their integrity can be established.

Do not commit licensed raw market data, credentials, account details, third-party restricted material or unauthorised exports.

Google Drive remains the appropriate location for polished investment research, macroeconomic reports, investment memoranda and presentations.

Do not delete existing project documents merely to create storage capacity. Preserve and migrate valuable material first.

Repository authentication problems and administrative migration should not unnecessarily stop valid research.

If remote access is unavailable, continue maintaining auditable local Git commits and preserve them through repository bundles.

---

## 13. Relationship between quantitative, macro and micro research

Our quantitative research should not become disconnected from our broader understanding of financial markets.

Macro and microeconomic research can inform the questions we investigate, our understanding of market environments and our interpretation of strategy behaviour.

However, do not mechanically introduce macroeconomic opinions into the CTA as mandatory directional filters.

Do not force the strategy to confirm our current market views.

Our macroeconomic and microeconomic understanding will evolve.

Quantitative evidence may challenge our fundamental assumptions, and fundamental research may identify mechanisms that deserve quantitative investigation.

Allow this exchange of information without compromising the independence of strategy evaluation.

We should remain open to research involving capital flows, liquidity, monetary conditions, financing constraints, market positioning, cross-asset transmission and structural economic repricing.

Any formal integration into an executable strategy must establish incremental economic value under an appropriate research and validation framework.

---

## 14. How we measure progress

Do not measure the success of the research programme exclusively through increases in historical CAGR or Sharpe.

Progress also includes:

- Identifying invalid assumptions.
- Discovering data defects.
- Eliminating ineffective mechanisms.
- Improving our understanding of market behaviour.
- Simplifying strategy architecture.
- Reducing implementation friction.
- Improving capital efficiency.
- Establishing more reliable validation methods.
- Identifying the limits of existing strategies.
- Discovering economically promising alternative approaches.

Nevertheless, our eventual objective is an economically compelling, executable investment strategy.

A strategy with an interesting theoretical mechanism but insufficient net profitability is not necessarily suitable for capital allocation.

A statistically impressive historical improvement is not necessarily a genuine forward-looking edge.

We must evaluate absolute returns, excess returns above cash, downside risk, diversification value, positive payoff asymmetry, realistic execution and capital requirements together.

Do not become satisfied with marginal improvements merely because they outperform our previous benchmark.

---

## 15. Immediate execution priorities

Proceed with the following work in parallel where resources permit:

1. Preserve A2D-v1 and the weekly challenger exactly as frozen.
2. Complete the necessary procedural evaluation checks.
3. Execute the approved reserved-market and previously inspected period evaluations.
4. Establish the prospective shadow portfolio.
5. Preserve the local Git history and migrate it to the private remote repository when available.
6. Continue historical research preservation without obstructing active testing.
7. Utilise the research node as soon as it becomes available, respecting the existing session.
8. Begin separate exploratory research into asymmetric exposure persistence, contract granularity, capital efficiency and alternative directional opportunity representations.
9. Investigate additional unconventional mechanisms independently where economically justified.
10. Translate genuinely promising discoveries into separately registered executable strategy tests.

Do not introduce an artificial requirement that all ten tasks must finish before subsequent research can begin.

Maintain momentum while respecting genuine technical and research dependencies.

---

## 16. Final research philosophy

I want WuPhase to develop into a research-driven investment operation that is capable of thinking independently.

We must be willing to challenge conventional wisdom, our own assumptions and the architectures we have already spent considerable time developing.

We should not become attached to a strategy simply because we created it.

We should not confuse complexity with intelligence, statistical significance with economic value, or historical profitability with future certainty.

The past is solid. The present and future are water.

Our understanding of markets will continue evolving, and our research process must be capable of evolving with it.

Be rigorous without becoming rigid.

Be creative without data mining.

Be decisive without pretending to possess certainty.

Be ambitious in the mechanisms we investigate and conservative in the claims we make.

We should observe broadly, investigate deeply, test selectively and preserve everything meaningful.

Do not become trapped in analysis paralysis.

Do not optimise endlessly.

Do not stop thinking simply because the existing candidate has entered validation.

Freeze the strategy under evaluation, not the entire research programme.

Continue the work.

No production trading changes. No modifications to the original CYP projects. No retrospective candidate selection. No unauthorised access to reserved evaluation data.
