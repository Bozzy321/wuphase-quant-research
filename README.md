# wuphase-quant-research

Permanent record of the WuPhase quantitative research programme. Separate from the WuPhase Capital website and from
any production system.

## Rules
1. A confirmatory experiment's `protocol.md` is committed before the experiment runs. Results are committed afterwards
   in a separate commit. Exploratory work is labelled EXPLORATORY and its findings are never presented as registered.
2. Experiment folders are append-only. A correction is a new version folder plus an entry in `DECISIONS.md`.
3. Every run has a manifest: file sha256 and the programme checksum (`ck`, see `infrastructure/checksum.md`),
   QuantConnect project and backtest ids, settings, and any reproduction check.
4. Nothing reconstructed is presented as an original. Missing material is listed in `REGISTER.md` and per experiment.
5. Never committed: market data or price exports, notebook outputs containing data, credentials, account material,
   third-party transcripts. Reserved evaluation data (holdouts) appears only as protocols and manifests.

## Layout
`strategies/` frozen benchmarks and candidates. `research/` programme documents. `experiments/<ID>/` one folder per
experiment. `validation/` audits and reproduction checks. `infrastructure/` tooling (no tokens). `holdouts/` reserved
evaluation protocols. `reports/` summaries. `archive/` intake copies and legacy code, never edited.

Central records: `REGISTER.md`, `DECISIONS.md`, `DATA_DEFECTS.md`, `CHANGELOG.md`.
