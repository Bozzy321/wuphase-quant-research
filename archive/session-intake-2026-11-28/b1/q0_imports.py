# =============================================================================================================
# WUPHASE BUILD 1 PILOT, 2003 (end to end: states, joint paths, forecasts, native LEAN).  ONE FILE for QC Research.
#
# Paste the whole file into ONE notebook cell of a research project and run it. It sends no orders itself.
#   PART A  states, every session 1998 to early 2005: U_obs equal-weight market and sector factors; robust Kalman
#           loadings on U_rel; the three relative energy layers (own z^MS, peer layer f_P, idiosyncratic u) at
#           5 to 252 sessions with drift filters; market state (OBS-001 local linear trend, fixed discount, on 8 observables); liquidity
#           and a pressure proxy; lifecycle phases; prequential formation and exhaustion hazards and drift model.
#   PART B  joint path engine for every 2003 decision date: 200 shared scenarios x 252 sessions built from synchronised
#           21-session blocks of matured history (chosen by market state), donors for missing history, the delisting
#           hazard, bars and CYP's indicators and exits; stock-level entry and holding rows; E1 forecast evaluation,
#           approximation statistics and tail-stability replicates. Writes ONE new ObjectStore key (the table).
#   PART C  native LEAN 2003: CYP-CONTROL 2003 (unchanged S0 code, project 38665740) and the variant project
#           'WP-BUILD1 pilot' (S0 files plus seven marked hooks and wuphase_pilot.py): wp_mode cyp (must equal the
#           control), v1 (entries), v3 (entries and exits). One backtest at a time. Report: E3 results, the decisions
#           taken and their outcomes, winners diagnostics, and the measurements (runtime, memory, throughput, coverage,
#           data gaps, tail stability, stale rows, storage).
# Nothing existing is modified or deleted: CYP and the control projects are only read (one new backtest in 38665740),
# OBS-001, TEST-001 and the b0 records and keys are untouched. Re-running reuses the stored table and finished backtests.
# This is an implementation pilot: a favourable 2003 result is not evidence of alpha.
# =============================================================================================================

# %% [1] IMPORTS AND ENVIRONMENT
IN_QC = False
try:
    from AlgorithmImports import *  # noqa: F401,F403
    IN_QC = True
except Exception:
    pass

import base64
import json
import math
import sys as _sys
import time as _time
import traceback
import warnings
import zlib
from collections import Counter, defaultdict
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)
pd.set_option("display.max_rows", 500)

qb = QuantBook() if IN_QC else None
