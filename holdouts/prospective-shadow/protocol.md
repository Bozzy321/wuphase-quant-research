# Prospective shadow record (registered 2026-11-28)
Frozen candidates: A2D-v1 (primary), A2D-WEEKLY-v1 (challenger). From the freeze date, each candidate's daily target
positions are computed on data available at each decision and appended to a dated record before outcomes are known.
Outcomes are scored only after the frozen evaluation protocol allows it and are never used in discovery research.
Implementation: a scheduled run of the frozen code over the latest data with outputs appended (no orders, no live
trading). A candidate change starts a new version and a new record. Status: OPERATIONAL from the first saved record (see RUNBOOK.md, runner.js, save_record.py; QC project 40209177).
