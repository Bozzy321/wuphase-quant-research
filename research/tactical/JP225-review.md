# JP225 discretionary trade reconstruction: review for mandate 2026-12-01b

Status: REVIEW of earlier work. No new computation, no new test, nothing registered. Written 2026-12-01 for item 3 of
`reports/mandates/2026-12-01b-tactical-opportunity.md`. Evidence and conjecture are kept in separate sections.

## Sources and their limits

The only surviving record of the reconstruction found is the Google Colab notebook `Untitled14.ipynb` in Bowen's Drive
(file id `1hJ6EeeckAiTDZXE-5nzhSaRikuJVapcu`, created 26 Nov 2026, last modified 27 Nov 2026). It was downloaded and
its saved cell outputs read as text; none of its code was executed. Cell numbers below ("U14 cell N") count from 0 in
the saved file. The two other candidate notebooks are unrelated: `Untitled11.ipynb` (Jun 2026) is an EODHD global ETF
data builder, and `Untitled8.ipynb` (Jun 2026) regresses daily Nikkei returns on Nasdaq and USD/JPY from yfinance.
Drive full text searches for JP225, Dukascopy, Nikkei, H3c and FROZEN_RULES found no findings note, rules file or trade
list. A broker position history export for Apr to Jun 2026 exists in Drive; nothing links it to the research input and
it was not used. The searchable chat history does not contain the write up either.

Untitled14 is a reproduction log, not the analysis itself. Almost every cell unzips a code package prepared elsewhere
(`round4` to `round16`, `run12` to `run15`), runs it on Colab, and checks the output against a local copy by md5 or
diff (for example U14 cells 15, 29, 36, 50, 53 show identical or float level differences only). The code, the several
versions of `FROZEN_RULES.md` (their md5 changes between rounds), the trade logs, `supplied_exact.npz` and any narrative
conclusions are not in the notebook. So "stated conclusions" below means the verdict lines the scripts printed, quoted
exactly. Where a label is not defined in the output, its meaning is marked as inferred.

## 1. What the original research did

Data. Bowen supplied JP225 minute, 1H, 4H and 1D bars; the minute file had 140,238 rows ending 2026-11-23 01:59
(U14 cell 0). Dukascopy JPNIDXJPY tick history was downloaded, built into minute bars and checked against the supplied
bars ("raw/supplied ratio 998.7964638516372 -> divisor 1000", U14 cell 22). Years present: 2026H1 (162,247 bars),
2025 (335,935), 2024 (333,549), 2023 (315,733), 2022 (326,027) and 2020 (306,930); 2021 never appears. The continuous
2025-01-02 to 2026-11-23 series had 638,420 minutes (U14 cells 9, 25). The Dukascopy feed returned intermittent HTTP 503
errors (U14 cells 16, 20, 26).

Trades. Two logs were loaded, `JP225_trade_log_63.csv` and `JP225_trade_log_all65.csv` (U14 cell 0). The matched
comparison uses 63 entries ("mine 63 pool 16562", U14 cell 2), and 27 of them form a holdout ("your 27", U14 cell 4),
which implies 36 in the research subset (inferred). The period labels place the in sample window in roughly Jun to Aug
2026 ("IN-SAMPLE Jul-Aug", U14 cell 9) and the holdout in Sep to Nov 2026 (monthly counts for 2026-09, 10, 11 in U14
cell 4), so his logged entries appear to span about late June to 23 Nov 2026. That span is inferred; no date range is
printed. His actual win rate, P&L, holding times and exits are not printed anywhere in the notebook.

Method, as far as the outputs show it. (a) A pool of candidate entry points was built from price pivots on minute data
(3,054 pivots and a pool of 16,562 rows in U14 cell 2; later pools of 36,946 rows for 2026 and 82,132 rows for Feb 2025
to Nov 2026), each row carrying features named loc20d, loc5d, ext6h, ext24h, dist_ext, vol_regime, atr_ratio,
mem_density, trend4h, last_body, rej_wick, E_max, E_cur, B_path, B_ticks, G_size, G_speed, G_dur, G_last, V24, V6 and M
(U14 cells 9, 21), with outcomes in ATR units. (b) His entries were compared with pool entries matched on ext24h,
trend4h and vol_regime, drawn from any date ("P9 A any date", U14 cell 2). (c) Classifiers were trained to recognise
his research period entries inside the pool and scored on the holdout (P26: SIG on path signatures, BASE on features,
BOTH; U14 cell 4). (d) A frozen score, H3c (threshold 0.8914), was turned into a systematic one position rule with
costs of 13 points ("net13") or the measured spread (median 6.97 points at entry), with "trail" and "frozen" exit
variants. It was judged against a printed control win rate ("ctrl"), by regime and side, by period (UNSEEN back
history, IN-SAMPLE, HOLDOUT) and in monthly blocks (P46). Related rules: P41 (rolling top 2% of H3c), P45 (trend only
rolling top 2%, a control without the entry features), H4 (H3c bull longs only, with H4T trend only bull longs as its
control) and a later development candidate H6.

Stated conclusions (printed verdicts, quoted):

* U14 cell 1 (2026-03-30 to 2026-06-24): frozen H3c, 141 trades "win 0.489 ctrl 0.489", and 128 trades "win 0.477 ctrl
  0.505" under the frozen exit; both runs print "REGIME-INDEPENDENT=False".
* U14 cell 9 (2025-03-28 to 2026-06-24): "ALL n= 722 win 0.521 ctrl 0.500 excess +2.1pp (wk p=0.3979) | net spread
  +0.005 ATR, net13 -0.027"; bull longs "n= 406 win 0.562 ctrl 0.467 excess +9.4pp (wk p=0.0011)"; range longs
  "excess -14.6pp"; "REGIME-INDEPENDENT=False". Walk forward: "no trades (no regime/side cell qualified from earlier
  years)". The rule chosen from all history ("percentile 99 ... cells [('bull', 1)]") produced one losing trade on 25 Jun
  to 23 Nov 2026. The H4 "PASS" in the same cell sits under the heading "H4 plumbing check (2025 to Jun 2026, NOT
  evidence)".
* U14 cells 5 and 9, P40 frozen H3c on Feb 2025 to Nov 2026: UNSEEN "n= 781 win 0.512 ctrl 0.496 ... net -0.014
  ATR/trade"; IN-SAMPLE "n= 62 win 0.452 ctrl 0.597 ... net -0.131"; HOLDOUT "n= 89 win 0.652 ctrl 0.525 excess +12.7pp
  (wk p=0.251) | net +0.266", three of three months positive. The trend only control P45 had HOLDOUT "n= 45 win 0.467
  ctrl 0.545 ... net -0.108".
* U14 cell 17: "H3c >= p96 (0.8419) trades 603 net +0.045R ... Sharpe +0.82 maxDD -11.2%", while every band between p90
  and p97 had mean net at or below zero. The data window for these lines is not shown.
* U14 cell 38: signals cluster in runs; on unseen 2023 to 2024 "first entry of each run -0.131" mean R, and "runs of 20+
  entries hold 815 entries, mean R +0.344".
* U14 cell 42: "H6 DEVELOPMENT BAR NOT CLEARED => P120 SPEC none".
* U14 cell 51 (2020, not used before): "H4 FAIL (excess>0 False, p<0.05 True, net>0 False, beats trend-only False)".

Taken as printed, the systematic surrogates of his entries failed their own regime test, produced no walk forward
trades and failed on 2020; their Sep to Nov 2026 holdout gain is not significant on the scripts' own test. Bowen's
recorded direction for this work (Nov 2026) is that failed mechanical surrogates do not count as tests of his
discretion, so these verdicts say nothing for or against the entries themselves.

## 2. Measured facts about his entries

All from U14 cell 2 (P9, 63 entries against matched pool entries) unless stated. The thresholds read as ATR multiples
and "first" as first passage; both are inferred from the labels.

| Quantity | His entries | Matched | Excess, p, n | Research / holdout excess |
|---|---|---|---|---|
| P(-0.5 first) | 0.651 | 0.470 | +0.181, p=0.0032, n=63 | +0.297 / +0.027 |
| P(+1 given -0.5 first) | 0.488 | 0.277 | +0.215, p=0.0194, n=41 | +0.226 / +0.194 |
| P(+1 given +0.5 first) | not printed | not printed | +0.171, p=0.0834, n=22 | +0.133 / +0.197 |
| P(+1 first) | 0.635 | 0.535 | +0.100, p=0.1425, n=63 | +0.039 / +0.181 |

Covariate balance: his entries ext24h 2.88, trend4h 1.17, vol_regime 1.1 against matched 2.69, 1.21, 1.09 (earlier
controls had been badly balanced: "old controls ext24h 0.16, trend4h 0.10"). An unlabelled line reads "rec vt mine 0.72
matched 1.20"; its meaning cannot be recovered.

Further results on his entries (U14 cell 4). Recovery depended on a quantity B (probably B_ticks; not defined in the
output): "ALL logB interaction coef -1.560 cluster-robust p=0.0022", research p=0.0050, holdout p=0.1611. A classifier
could pick his 27 holdout entries out of the holdout pool ("HOLDOUT AUC your 27 vs holdout pool 0.700 (perm
p=0.0000)" for SIG, 0.696 for BASE), and 14 of the 27 sat in the top decile of a "looks like your setups" score that
covers 14.6% of the pool. But that score barely predicted recovery among pool rows (AUC 0.534), and the SIG replay lost
money (132 trades, "win 0.492 net -0.053 ATR/trade"). The BASE replay was positive (90 trades, win 0.667, "trend-matched
non-selected baseline 0.487", perm p 0.0009), 66 of its 90 trades short.

Against the mandate's checklist:

* Initial favourable excursion: measured only as P(+1 first) and P(+1 given +0.5 first); neither is significant
  (p 0.14 and 0.08).
* Adverse excursion: his entries reached -0.5 first more often than matched entries (65% against 47%). That excess
  came almost entirely from the research subset and nearly disappeared in the holdout (+0.297 against +0.027).
* Recovery after the adverse move: more frequent than matched (49% against 28% reaching +1), and similar in both
  halves (+0.226 and +0.194). This is the most consistent measured fact about his entries.
* Time profile: not measured for his entries in the surviving output (the duration AUCs in U14 cells 5 and 9 are for
  H3c signals, not for his trades).
* Giveback: not measured anywhere in the notebook.
* Win rate and P&L of his actual trades: not printed.
* Sample size: 63 entries (65 in the full log), 41 with an adverse first passage, 22 with a favourable +0.5 first
  passage, 27 in the holdout.
* Control: a matched control exists, matched on three state features (ext24h, trend4h, vol_regime) and drawn from any
  date. It is not a randomly timed entry in the same directional environment at the same time, which is what the
  mandate asks for, and whether it matched on trade direction is not shown.

The mandate summarises the earlier work as "initial favourable move, adverse excursions, giveback". The surviving
outputs do not show a significant initial favourable move or any giveback measurement; they show adverse first passage
followed by more frequent recovery. If the favourable move and giveback description came from analysis outside this
notebook, that material was not found and cannot be checked here.

## 3. Assessment for the tactical mandate (conjecture unless marked as evidence)

Is it a different opportunity from structural trend following? On horizon, yes, and this part is evidence: the features
look back 6 hours to 20 days, the outcome thresholds are 0.5 and 1 ATR on intraday bars, and per trade results are
fractions of an ATR. The structural CTA in this repository holds positions for weeks to months. On mechanism, the
evidence points to something narrower than the mandate's description. What was measured is "goes against him first,
then recovers more often than comparable entries", which reads more like buying into a pullback or liquidation and
being paid on the rebound than like an early impulse that is later given back. Both readings are conjecture. Two
practical implications follow from the measured pattern, if it is real: a stop near -0.5 ATR would have cut the trades
that later recovered, and profit taking at a fixed +1 ATR is the quantity the recovery rate was measured against.
U14 cell 38 also warns that the surrogate's positive average came from long clustered runs of signals during persistent
moves, while the first entry of each run lost on unseen data, so part of the surrogate's result was being on the right
side of a move rather than entry timing.

What a test on QuantConnect data would need. QC has CME NKD (USD Nikkei futures, daily history from 2007-01-03 per
SB-004; minute coverage should be confirmed), NIY (yen, from 2012) and the OANDA JP225USD CFD (quote bars; start date not
documented, per `research/history/sources.md`). DD-007 records NKD quote opens far outside the traded range, so fills
must be capped to the bar's range. The steps, none of them registered: (1) rebuild the same pool features on QC minute
or hour bars and compare them with the supplied bars over the overlap, as was done for Dukascopy; (2) market level
discovery independent of his trades: for every candidate entry in a stated state, first passage to plus and minus 0.5
and 1 ATR (the original thresholds, not searched) and excursion paths at 1 h, 4 h, 1 d, 5 d and 20 d, compared with
randomly timed entries in the same direction and trend state at the same time; (3) his 63 entries measured on the same
definitions as a labelled set, winners, losers and misses alike, plus prospective shadow logging; (4) exits fixed in
advance (fixed +1 ATR, trailing, time stop) rather than fitted; (5) USD 1M sizing per the mandate. Granularity matters
there: at the last supplied close (56,261.9) one NKD contract at USD 5 per point is about USD 281k of notional, while the
CFD trades fractionally but carries financing that QC's quote data does not include.

Why the earlier advantage is not validated and not automatically transferable. The sample is 63 entries (41 in the key
conditional), from about five months of a single 2026 market, with 27 holdout entries. The adverse first excess almost
vanished in the holdout. Many probabilities, variants and rounds were examined with no multiple testing adjustment
visible. The log is what he chose to record (63 of 65 entries used), and his discretion uses information the features
do not contain. The control matches only three features and draws from any date. Every systematic surrogate failed its
own robustness tests. The data differ by source: IC Markets and TradingView bars for his trades, Dukascopy for the back
history, and on QC either a CME future with different session hours, contract roll and spreads, or an OANDA CFD with
different quotes. Per trade margins were small (for example net13 -0.027 ATR overall in U14 cell 9), so cost and fill
assumptions decide the sign. The recovery pattern is a lead worth a pre-specified test, not an established edge.

## Missing material

Not in Drive or the notebook: the code packages (`round4` to `round16`, `run12` to `run15`, `p143_145.py` and others),
all versions of `FROZEN_RULES.md`, the two trade logs, `supplied_exact.npz`, `deck_private.csv`, and any written
findings. This review should be revised if those are recovered.
