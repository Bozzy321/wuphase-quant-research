# QuantConnect usage rules (adopted 2026-12-01 after an account suspension)

At 19:03 Sydney on 2026-12-01 QuantConnect suspended Bowen's account for about one hour. Its message said a notebook
"execs s1n_stats.py, which is missing from the project" and that the file's code was unreadable. The file was a plain
copy of experiments/SIMPLE-001/src/s1stats.py uploaded through files/create, loaded by a chain of exec(open(...))
calls; the same session had also been retrying backtests/create every 30 to 60 seconds for about 90 minutes, and
kernels wrote chunked output files (s1n_part00..08.py) through api.add_project_file. Earlier, QC rejected compressed
"embedded blob" files under its Terms of Service. Whatever the exact trigger, these patterns are now banned.

1. Code a notebook runs is visible project code: either pasted into the cell itself, or a normal .py file in the
   project imported with a plain `import` (or `from x import *`) after confirming it appears in the project file list.
   No exec(open(...)) chains, no exec of strings, no code generated, encoded, compressed or written to disk at runtime.
2. No encoded, compressed, base64 or chunked data or code in project files. Results are printed in the notebook
   output or written as one small readable text file; no part files.
3. No tight polling or retry loops. Check backtest status or node availability at most every 5 minutes, and stop
   after 6 failed attempts in a row; if "no spare nodes", wait for the running backtest rather than retrying.
4. One browser tab per session on quantconnect.com; no in-page background loops left running.
5. Treat any QC warning or suspension text as a hard stop for every session until the coordinator clears it.
6. Unchanged: QC data only, no Object Store, no optimiser, no purchases, never touch 36133827, L1-1, 40063830, CYP or
   frozen and shadow projects.
