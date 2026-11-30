# Shadow harness v2.1 / v3.1 trade-identity verification (2026-11-30, SCORING-amendment-2 item 2)

Harness build: holdouts/prospective-shadow/src/mk_v21.py applies exact string replacements (v21_spec.json) to the frozen
v2 and v3 files. In the browser the same replacements were applied to the QC copies read from projects 40209177 and
40216607 (read only; not modified), giving checksums equal to the local build:
* QC project 40220392 "WuPhase Shadow v2.1 (order record)": main.py ck 214378201 (src/main_sh21.py), wplib.py ck 188404346 (src/wplib_sh21.py)
* QC project 40220395 "WuPhase Shadow v3.1 (order record)": main.py ck 179019055 (src/main_sh31.py), wplib.py ck 188404346
* Frozen sources read back before derivation: v2 main 212992778, v3 main 176875752, wplib 181956176 (unchanged).
Change: reporting only. Each decision resets an order list; every market_order call appends (quantity submitted,
contract, kind). Kinds: R roll leg, X forced flat (unpriced roll at roll date), F policy mandatory exit (self.force),
C notional cap reduction (held above cap and order reduces it), O overshoot rule (v3 monthly hold with held above
SF_RISKX x target), D discretionary. M/D flag: D only for kind D. New SH keys: "SH o <market>" (one per market, orders
joined by "; ", "ord 0 <held contract> - -" when nothing was submitted, split at 190 characters into " .1" keys if ever
longer) and "SH orders" (decision time, count, mandatory count, legend). LEAN's own delisting liquidations are not
policy orders and are not listed (the harness counts held-past-expiry cases separately).
Note on timing: the SH "q" field is the position held at the decision BEFORE that decision's orders fill (for example
A2D ES q -2, tgt -1.307, ord +1). The next record's q includes the fill.

Runs (cfg identical to the 2026-11-30 records, cfg checksums equal; end date 2026-11-30; runner.js with project ids and
checksums replaced in the browser only):

| strategy | harness | QC project | new backtest | compared with record backtest | cfg ck | eq6 | portfolio line | market lines |
|---|---|---|---|---|---|---|---|---|
| A2D | v2.1 | 40220392 | 2b9944389473f567b913cad0652f8bf5 | 2331c3318eb9cc4b42fa27ff6a45ead5 (v1) | 2747038 both | identical | identical | identical except v1's empty lifecycle fields (life, age, prog, side, stage), which v1 could not fill; forecast, target, held contracts, contract, price, bar, P&L identical in all 20 |
| BASE | v2.1 | 40220392 | bdeb4c242ee2127db3b5f88349626b35 | bbd78288737935dc481b6ce158ed8713 (v2) | 2767564 both | identical | identical | all 20 identical |
| WEEKLY | v2.1 | 40220392 | f39f968fef720e6d6bf9d1f978505b3f | 7b3e2db5ca9571dd399c409b75f0a527 (v2) | 2796082 both | identical | identical | all 20 identical |
| M1 | v3.1 | 40220395 | f9e32431c0cade05e845a54a977a8dd9 | 43a28e1329abac0711be436b8b4d15d0 (v3) | 3144238 both | identical | identical | all 20 identical |
| D1 | v3.1 | 40220395 | 8661544bc9b22f7df5d83c373da2d008 | 88e40e6cf48f159f89d907036571791e (v3) | 3117200 both | identical | identical | all 20 identical |

Verdict: v2.1 and v3.1 reproduce v2 and v3 trade-identically on 2026-11-30 (A2D against v1, which was itself verified
identical to v2). The switch is made in runner.js and RUNBOOK.md. These verification runs are not records: nothing was
written to records/, and no existing record was edited.

Recorded orders at the 2026-11-27 19:00 New York decision (all discretionary; no roll, expiry, cap or overshoot order
occurred at this decision):
* A2D (11 orders): 6A -3 6A14Z26; 6B -4 6B14Z26; ES +1 ES18Z26; HG +2 HG29H27; NG -5 NG29F27; RTY +1 RTY18Z26;
  ZB -2 ZB19H27; ZF -10 ZF31H27; ZN -9 ZN19H27; ZS +2 ZS14F27; ZT -10 ZT31H27. Others 0.
* BASE (12): 6B -4; CL -1 CL21F27; ES +1; GC +1 GC24G27; HG +2; NG -4; RTY +1; ZB -4; ZF -9; ZN -6; ZS +3; ZT -10.
* WEEKLY (7): 6A -4; 6B -6; HG +2; NG -6; RTY +1; ZS +2; ZW +3 ZW12H27.
* M1 (0): monthly hold, no order. D1 (1): NQ +2 NQ18Z26.
Example of the timing convention: A2D ES record q -2, tgt -1.307, order +1, so the position after the fill is -1.

Roll-leg reporting check (not a record, not an identity test): A2D on v2.1 with END 2026-09-12 (last decision 2026-09-11
19:00, an equity index roll day), backtest 36b5a12d41641c1caac9a901fdc4c054 in project 40220392. 14 orders, 6 mandatory:
ES -2 ES18U26 M R; +2 ES18Z26 M R; +3 ES18Z26 D D (roll legs and the resize recorded separately), NQ -1/+1 roll and +1
resize, RTY -4/+4 roll and +3 resize, plus discretionary CL -2, GC +1, ZB +3, ZS -7, ZW -7. Kinds X, F, C and O did not
occur at the decisions checked; their code paths are exercised only when those events happen.
