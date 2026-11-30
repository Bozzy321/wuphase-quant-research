# Research Node 2: how these studies were run (2026-11-30, Track A)

* A new project "WuPhase Research Node 2" (40220287) was created, but the organisation's only research node
  (R2-8) was still attached to project 40208954 and stopping it was not permitted in this session. All studies therefore
  ran in project 40208954 in a NEW small notebook node2.ipynb; the oversized research.ipynb was not run or edited
  (opening it in the IDE re-saved it once with a small formatting change, 113,562 to 113,351 characters).
* Code is pushed to GitHub, copied into the QC project through files/create from raw.githubusercontent.com at a fixed
  commit (content compared after upload), and executed with one short notebook line per study:
  exec(open('wp_load.py').read()) once, then exec(open('wp_io.py').read()); run('<study>.py', '<OUTVAR>', '<outfile>').
* Output channel: QC strips notebook outputs and kernel-written files do not sync back, so wp_io.save pushes each
  study's printed text (result tables only) into a project file with the research environment's api object, read back
  through the files API. No Object Store, no optimiser, no price data leaves QC; the A2-D trade records travel as
  a2d_x0..a2d_x11.py (fill-derived episodes, position path and end holdings from BD2's order list).
