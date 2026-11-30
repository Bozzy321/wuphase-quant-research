# XS-002 / XS-003 status (2026-12-01): INCOMPLETE, browser connection lost

Done:
* Registration committed before any code or probe ran: registration-XS-002-003.md (commit 84b68b6).
* Harness src/main2.py (ck 103104651, 31,018 characters) and cfgs src/xcfgs2.json (commit 09d030b), uploaded and read
  back in QC project 40239144 "WuPhase XS-002-003 broad carry and curve RV (research)" (main.py ck 103104651; xcfg ck
  PROBE 313685, CHK-T12 329711, X2-S-CXS 344037, X2-S-CTS 343553, X2-B-TC 357552, X2-B-TCT 367018, X3-RVD 327847).
* PROBE backtest a7d27f0e8e94d2471e23f8e9c36b636e launched (status "In Queue" when last read). CHK-T12 was compiled
  and was waiting for a free node; it may have launched after the connection was lost (check backtests/list).

Not done: reading the probe (eligible universe and counts by class, yield alignment lag), the universe addendum, the
CHK-T12 reproduction check, the four XS-002 arms and X3-RVD, the returns-blend sensitivity, results.

Resume steps (fresh session, own quantconnect.com tab):
1. backtests/list on project 40239144; read the PROBE log (backtests/read/log, query ' '): PR| lines give per market
   class, eligible months, first and last eligible month; YL| lines give the ZT and ZN correlation with yield changes
   at lags -1, 0, 1. Commit the eligible list, counts by class and the chosen YLAG (the lag with the largest absolute
   correlation; a data alignment choice, not a return choice) as an addendum BEFORE launching any arm.
2. Run CHK-T12; it must end at 1,956,288 (XS-001 S-T12). If not, stop and explain.
3. Set YLAG in the X3-RVD cfg (update xcfgs2.json and commit), then run X2-S-CXS, X2-S-CTS, X2-B-TC, X2-B-TCT, X3-RVD
   once each and analyse with src/analyse.js (prepCE for the CE-M1-R0 chart, as in XS-001).
