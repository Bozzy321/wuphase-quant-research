# %% [13] THE STOCK-LEVEL TABLE: binary, compressed, one ObjectStore string (a new key; nothing existing is touched)
def encode_table(RW, cal):
    dates = [f"{cal[t]:%Y-%m-%d}" for t in RW["dates"]]
    didx = {t: k for k, t in enumerate(RW["dates"])}
    sids = sorted({r[1] for r in RW["E"]} | {r[1] for r in RW["H"]} | {r[1] for r in RW["K"]})
    sidx = {s: k for k, s in enumerate(sids)}
    nE, nH, nK = len(RW["E"]), len(RW["H"]), len(RW["K"])
    arr = dict(
        E_date=np.array([didx[r[0]] for r in RW["E"]], np.int16), E_sid=np.array([sidx[r[1]] for r in RW["E"]], np.int32),
        E_early=np.array([r[2] for r in RW["E"]], np.uint8),
        E_stats=np.array([r[3] for r in RW["E"]], np.float64).reshape(nE, 13).astype(np.float16),
        H_date=np.array([didx[r[0]] for r in RW["H"]], np.int16), H_sid=np.array([sidx[r[1]] for r in RW["H"]], np.int32),
        H_ref=np.array([r[2] for r in RW["H"]], np.float64).reshape(nH, 2).astype(np.float32),
        H_stats=np.array([np.asarray(r[3]).reshape(-1) for r in RW["H"]], np.float64).reshape(nH, 4 * len(HOLD_GRID)).astype(np.float16),
        K_date=np.array([didx[r[0]] for r in RW["K"]], np.int16), K_sid=np.array([sidx[r[1]] for r in RW["K"]], np.int32),
        K_x=np.clip(np.round(np.nan_to_num(np.array([r[2] for r in RW["K"]], np.float64).reshape(nK, K_SHARED)) / K_SCALE),
                    -127, 127).astype(np.int8))
    for k, src in (("E_stats", np.array([r[3] for r in RW["E"]], np.float64).reshape(nE, 13)),
                   ("H_stats", np.array([np.asarray(r[3]).reshape(-1) for r in RW["H"]], np.float64).reshape(nH, 4 * len(HOLD_GRID)))):
        big = np.isfinite(src) & (np.abs(src) > 60000)          # beyond float16: clipped (counted), never silently zero
        miss = ~np.isfinite(src)
        MEAS.setdefault("table_nonfinite", {})[k] = dict(clipped=int(big.sum()), missing_set_0=int(miss.sum()))
        arr[k] = np.where(miss, 0.0, np.clip(src, -60000, 60000)).astype(np.float16)
    order = ["E_date", "E_sid", "E_early", "E_stats", "H_date", "H_sid", "H_ref", "H_stats", "K_date", "K_sid", "K_x"]
    body = b"".join(np.ascontiguousarray(arr[k]).tobytes() for k in order)
    import hashlib
    fp = hashlib.sha256(body + json.dumps([dates, sids]).encode()).hexdigest()[:10]
    hdr = dict(version=VERSION, fingerprint=fp, dates=dates, sids=sids, k_scale=K_SCALE,
               arrays=[[k, arr[k].dtype.str, list(arr[k].shape)] for k in order],
               fields=dict(E=["mu", "m2", "q05", "q50", "q95", "ps21", "ps63", "lw", "lw_se", "lwpay", "lwpay_se", "fpos", "muR"],
                           H=["mu", "m2", "fpos", "q05"], grid=list(HOLD_GRID)))
    hb = json.dumps(hdr).encode("utf-8")
    raw = len(hb).to_bytes(4, "little") + hb + body
    txt = base64.b64encode(zlib.compress(raw, 9)).decode("ascii")
    MEAS["storage"] = dict(entry_rows=nE, holding_rows=nH, scenario_rows=nK, raw_bytes=len(raw),
                           compressed_base64_bytes=len(txt), header_bytes=len(hb), fingerprint=fp)
    print(f"Table {fp}: {nE:,} entry rows, {nH:,} holding rows, {nK:,} scenario rows; raw {len(raw) / 1e6:.3f} MB, stored "
          f"(zlib + base64) {len(txt) / 1e6:.3f} MB ({len(txt):,} bytes)")
    return txt, fp, arr, hdr


def decode_table(txt):
    """the LEAN module's decoder, run here on the stored text as a round-trip check"""
    raw = zlib.decompress(base64.b64decode(txt))
    hl = int.from_bytes(raw[:4], "little")
    hdr = json.loads(raw[4:4 + hl].decode("utf-8"))
    off, out = 4 + hl, {}
    for name, dt, shape in hdr["arrays"]:
        n_ = int(np.prod(shape)) if len(shape) else 1
        a = np.frombuffer(raw, dtype=np.dtype(dt), count=n_, offset=off).reshape(shape)
        off += a.nbytes
        out[name] = a
    return hdr, out


def store_usage():
    """(MB used by the organisation's ObjectStore, list of (key, MB)) or (None, []) if it cannot be listed here"""
    try:
        items = []
        for kv in qb.object_store:
            key = getattr(kv, "key", None) or getattr(kv, "Key", None)
            val = getattr(kv, "value", None)
            if val is None:
                val = getattr(kv, "Value", None)
            items.append((str(key), (len(val) if val is not None else 0) / 1e6))
        return sum(s for _, s in items), sorted(items, key=lambda x: -x[1])
    except Exception as ex:
        print(f"   ObjectStore listing not available here ({type(ex).__name__}: {str(ex)[:100]})")
        return None, []


def store_contains(key):
    for f in (lambda: qb.object_store.contains_key(key), lambda: qb.ObjectStore.ContainsKey(key)):
        try:
            return bool(f())
        except Exception:
            continue
    return False


def store_read(key):
    for f in (lambda: qb.object_store.read(key), lambda: qb.object_store.read_string(key), lambda: qb.ObjectStore.Read(key)):
        try:
            v = f()
            if v is not None:
                return str(v)
        except Exception:
            continue
    return None


def save_table(txt, fp):
    key = TABLE_PREFIX + fp + ".b64"
    globals()["B1_TABLE_TXT"] = txt
    if store_contains(key):
        back = store_read(key)
        if back == txt:
            print(f"Table already in the ObjectStore under {key} (identical content): reused, nothing written.")
            return key
        raise StopRun(f"{key} exists with different content. Nothing was overwritten. Send this output.")
    used, items = store_usage()
    need = len(txt) / 1e6 + 0.75
    if used is not None:
        free = STORE_LIMIT_MB - used
        print(f"ObjectStore: {used:.2f} MB used of {STORE_LIMIT_MB:.0f} MB; this table needs {len(txt) / 1e6:.3f} MB plus up to "
              f"0.75 MB of decision logs; margin kept {STORE_MARGIN_MB} MB")
        if need + STORE_MARGIN_MB > free:
            print("Largest keys: " + "; ".join(f"{k} {s:.2f} MB" for k, s in items[:8]))
            raise StopRun(f"not enough ObjectStore space: {free:.2f} MB free, {need + STORE_MARGIN_MB:.2f} MB needed. Nothing "
                          "was written or deleted. The table is kept in this notebook (B1_TABLE_TXT); free space only with "
                          "Bowen's approval and run the cell again.")
    try:
        ok = qb.object_store.save(key, txt)
    except Exception as ex:
        raise StopRun(f"the ObjectStore refused {key} ({len(txt) / 1e6:.3f} MB): {str(ex).splitlines()[0][:200]}. Nothing "
                      "else was written or deleted.")
    if ok is False or not store_contains(key):
        raise StopRun(f"the ObjectStore did not keep {key}")
    back = store_read(key)
    if back != txt:
        raise StopRun(f"{key} read back differs from what was written")
    print(f"Table written to the ObjectStore: {key} ({len(txt):,} bytes) and read back identical.")
    return key


# %% [14] NATIVE LEAN: CYP-CONTROL 2003 (unchanged S0 code) and the variant project (cyp, v1, v3)
VARIANT_PROJECT_NAME = "WP-BUILD1 pilot"
VARIANT_SOURCE_ID = 38665740          # 'CYP-CONTROL b0-C': exact copy of CYP's S0 code (base files; CYP-CONTROL 2003 runs there)
CONTROL_FULL_PROJECT = 38647280
FORBIDDEN = (38647280,)
MODES = ("cyp", "v1", "v3")
RUN_START_S, RUN_END_S = f"{PILOT_YEAR}0101", f"{PILOT_YEAR}1231"
CONTROL_NAME = f"CYP-CONTROL {PILOT_YEAR}"
CONTROL_TIMEOUT_MIN = 120
LAUNCH_WAIT_MIN = 90
WP_PILOT_PY = "@@WP_PILOT@@"
MAIN_PATCHES = [
    ("from signal_data import attach_signal_data",
     "from signal_data import attach_signal_data\nfrom wuphase_pilot import attach_wp_pilot"),
    ("attach_signal_data(TrendFollowerAlphaLive)",
     "attach_signal_data(TrendFollowerAlphaLive)\nattach_wp_pilot(TrendFollowerAlphaLive)"),
    ("        self._diag_init()\n", "        self._diag_init()\n        self._wp_init()\n"),
    ("        self._check_fundamental_continuation()\n",
     "        self._check_fundamental_continuation()\n        self._wp_exits()\n"),
    ("        cands.sort(key=lambda x: (x[3], x[0].Value), reverse=True)\n",
     "        cands.sort(key=lambda x: (x[3], x[0].Value), reverse=True)\n        self._wp_entries(cands, breadth, at)\n"),
    ("                self.pending_entries.items(), key=lambda kv: kv[1][2], reverse=True):\n",
     "                self.pending_entries.items(), key=self._wp_exec_key, reverse=True):\n"),
    ("    def OnEndOfAlgorithm(self):\n", "    def OnEndOfAlgorithm(self):\n        self._wp_report()\n"),
]


def patch_main(text):
    t = "\n".join(l.rstrip() for l in text.replace("\r\n", "\n").split("\n")).strip() + "\n"
    for a, b in MAIN_PATCHES:
        if t.count(a) != 1:
            raise StopRun(f"main.py anchor not found exactly once: {a[:60]!r}")
        t = t.replace(a, b)
    back = t
    for a, b in reversed(MAIN_PATCHES):
        back = back.replace(b, a)
    if _norm_hash(back) != S0_NORM["main.py"]:
        raise StopRun("patched main.py minus the hooks is not S0's main.py")
    return t


def existing_runs(pid, prefix):
    found = defaultdict(list)
    try:
        for b in list(_qc_api().list_backtests(pid, False).backtests or []):
            nm = str(b.name)
            if nm.startswith(prefix):
                found[nm[len(prefix):].strip()].append(str(b.backtest_id))
    except Exception as ex:
        print(f"   backtests of {pid} not listed ({type(ex).__name__}: {str(ex)[:100]})")
    return found


def _bt(pid, bid):
    b = _qc_api().read_backtest(pid, bid, False)
    if b is None:
        return False, "not readable", 0.0
    err = str(b.error or "").strip() if getattr(b, "error", None) is not None else ""
    st = str(getattr(b, "status", "") or "")
    if not err and "error" in st.lower():
        err = st
    try:
        prog = float(b.progress)
    except Exception:
        prog = 0.0
    return bool(b.completed), err, prog


def variant_project():
    A = _qc_api()
    ok, src = _cyp_code_match(A, VARIANT_SOURCE_ID)
    if not ok:
        raise StopRun(f"project {VARIANT_SOURCE_ID} no longer holds CYP's S0 code; nothing was run")
    want = {k: v for k, v in src.items() if k.endswith(".py")}
    want["main.py"] = patch_main(src["main.py"])
    want["wuphase_pilot.py"] = WP_PILOT_PY
    if len(want["main.py"]) > 64000:
        raise StopRun(f"patched main.py is {len(want['main.py'])} characters, above QC's 64,000 limit")
    pid = None
    for p in A.list_projects().projects:
        if str(p.name).strip() == VARIANT_PROJECT_NAME:
            pid = int(p.project_id)
    if pid is None:
        lang = None
        for nm in ("PYTHON", "Python"):
            try:
                lang = getattr(Language, nm)
                break
            except Exception:
                continue
        pid = int(A.create_project(VARIANT_PROJECT_NAME, lang).projects[0].project_id)
        print(f"Created the variant project {pid} '{VARIANT_PROJECT_NAME}'")
    if pid in FORBIDDEN or pid == VARIANT_SOURCE_ID or _is_original(A, pid) is True:
        raise StopRun(f"project {pid} is the original CYP or a control project; variants never run there")
    have = {str(f.name): str(f.code) for f in A.read_project_files(pid).files}
    resp = {}
    for fname, code in want.items():
        if fname in have and _norm_hash(have[fname]) == _norm_hash(code):
            continue
        if fname in have:
            resp[fname] = A.update_project_file_content(pid, fname, code)
        else:
            resp[fname] = A.add_project_file(pid, fname, code)
        print(f"   {fname} written to the variant project ({_resp_txt(resp[fname])})")
    for attempt in range(1, 5):                        # QC can serve the previous version for a moment after a write
        _time.sleep(5 * attempt)
        have = {str(f.name): str(f.code) for f in A.read_project_files(pid).files}
        bad = [f for f, c in want.items() if f not in have or _norm_hash(have[f]) != _norm_hash(c)]
        if not bad:
            break
        print(f"   read-back attempt {attempt}: {bad} not yet identical to the intended code")
        if attempt == 2:
            for f in bad:                              # one more write of each file that differs
                if f in have:
                    A.update_project_file_content(pid, f, want[f])
                else:
                    A.add_project_file(pid, f, want[f])
    if bad:
        for f in bad:
            got = have.get(f)
            if got is None:
                print(f"   {f}: not in the project")
                continue
            a = "\n".join(l.rstrip() for l in want[f].replace("\r\n", "\n").split("\n")).strip()
            b = "\n".join(l.rstrip() for l in got.replace("\r\n", "\n").split("\n")).strip()
            k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
            print(f"   {f}: intended {len(a):,} characters, project holds {len(b):,}; first difference at character {k}:\n"
                  f"      intended {a[max(0, k - 60):k + 60]!r}\n      in QC    {b[max(0, k - 60):k + 60]!r}")
        probe_file_writes(A, pid, WP_PILOT_PY)
        raise StopRun(f"variant project files {bad} do not hold the intended code (details above); no backtest was run. "
                      "Send this output.")
    extra = sorted(n for n in have if n.endswith(".py") and n not in want)
    if extra:
        raise StopRun(f"variant project has Python files that are not CYP's or the pilot layer's: {extra}")
    code_tag = _norm_hash("".join(_norm_hash(want[k]) for k in sorted(want)))
    print(f"Variant project {pid}: CYP S0 files; main.py = S0 + {len(MAIN_PATCHES)} marked hooks; wuphase_pilot.py "
          f"({len(WP_PILOT_PY):,} chars). Code fingerprint {code_tag[:8]}")
    return pid, code_tag


def _resp_txt(r):
    """success flag and errors of a QC api response (RestResponse), as text"""
    if r is None:
        return "no response object"
    s = _g(r, "success", "Success")
    e = _g(r, "errors", "Errors")
    try:
        e = list(e) if e is not None else []
    except Exception:
        e = [str(e)]
    return f"success {s}, errors {[str(x)[:200] for x in e]}"


def probe_file_writes(A, pid, text):
    """Diagnosis when QC does not keep a file: writes each top-level block of the module, and a few single lines, as
    small probe files in the variant project, reads each back, reports which QC keeps, then deletes the probes."""
    banner("FILE WRITE PROBE  which parts of wuphase_pilot.py QuantConnect keeps (probe files are deleted afterwards)")
    parts, cur = [], []
    for line in text.split("\n"):
        if (line.startswith("def ") or line.startswith("WP_STALE_SESSIONS")) and cur:
            parts.append("\n".join(cur))
            cur = []
        cur.append(line)
    parts.append("\n".join(cur))
    extra = ["import base64\n", "import zlib\n", "import json\n", "x = chr(10)\n", "from collections import defaultdict\n",
             "import numpy as np\n", "# just a comment\nx = 1\n"]
    probes = [(f"wp_probe_{k:02d}.py", p if p.strip() else "#") for k, p in enumerate(parts)] + \
             [(f"wp_probe_x{k}.py", p) for k, p in enumerate(extra)]
    rows = []
    for name, body in probes:
        try:
            r = A.add_project_file(pid, name, body)
            rt = _resp_txt(r)
        except Exception as ex:
            rt = f"{type(ex).__name__}: {str(ex)[:150]}"
        _time.sleep(3)
        got = None
        try:
            got = {str(f.name): str(f.code) for f in A.read_project_files(pid).files}.get(name)
        except Exception:
            pass
        kept = got is not None and _norm_hash(got) == _norm_hash(body)
        first = body.strip().split("\n")[0][:70]
        rows.append(dict(probe=name, chars=len(body), kept=kept, held_chars=None if got is None else len(got), first_line=first,
                         response=rt[:120]))
        try:
            A.delete_project_file(pid, name)
        except Exception as ex:
            rows[-1]["response"] += f" (probe not deleted: {type(ex).__name__})"
    print(pd.DataFrame(rows).to_string(index=False))


def launch_backtest(pid, cid, name, params):
    A = _qc_api()
    prm = _params(params)
    t0, n = _time.time(), 0
    while True:
        n += 1
        why = ""
        try:
            bt = A.create_backtest(pid, cid, name, prm)
            bid = str(bt.backtest_id or "") if bt is not None else ""
            if bid:
                print(f"   {name}: backtest {bid} started with parameters {params}")
                return bid, cid
            why = f"errors {list(bt.errors or []) if bt is not None else 'none returned'}"
        except Exception as ex:
            why = f"{type(ex).__name__}: {str(ex).splitlines()[0][:160]}"
        if _time.time() - t0 > LAUNCH_WAIT_MIN * 60:
            raise StopRun(f"QC did not start {name} in {LAUNCH_WAIT_MIN} minutes ({why}). Run the cell again later; "
                          "finished runs are reused.")
        print(f"   {name}: QC refused to start it (attempt {n}: {why}); usually another backtest is running. Retrying in 60s.")
        if n == 3:
            cid = compile_clone(pid)
        _time.sleep(60)


def wait_one(pid, bid, name):
    t0, last = _time.time(), 0.0
    while True:
        done, err, prog = _bt(pid, bid)
        if done or err:
            print(f"   {name}: {'finished' if done and not err else 'ERROR ' + err[:300]} ({(_time.time() - t0) / 60:.1f} min)")
            return
        if _time.time() - last > 120:
            last = _time.time()
            print(f"   {name}: {prog:.0%} ({(_time.time() - t0) / 60:.1f} min)")
        if _time.time() - t0 > CONTROL_TIMEOUT_MIN * 60:
            raise StopRun(f"{name} still running after {CONTROL_TIMEOUT_MIN} minutes; run the cell again later (it is reused)")
        _time.sleep(CONTROL_POLL_SECONDS)


def run_one(pid, name, params, cid_box):
    prev = existing_runs(pid, name)
    for cand in prev.get("", []):
        done, err, _ = _bt(pid, cand)
        if err:
            print(f"   {name}: earlier backtest {cand} ended with an error, not used: {err[:200]}")
            continue
        print(f"   {name}: {'reusing completed' if done else 'waiting for running'} backtest {cand}")
        wait_one(pid, cand, name)
        return cand
    if cid_box.get(pid) is None:
        cid_box[pid] = compile_clone(pid)
    bid, cid_box[pid] = launch_backtest(pid, cid_box[pid], name, params)
    wait_one(pid, bid, name)
    return bid


def run_lean(table_key, tfp):
    banner(f"NATIVE LEAN BACKTESTS {PILOT_YEAR}: CYP-CONTROL (unchanged S0 code) and the variant project (cyp, v1, v3), one at a time")
    pid, code_tag = variant_project()
    tag = f"{tfp[:8]}-{code_tag[:4]}"
    runs, cid_box = {}, {}
    ok, _ = _cyp_code_match(_qc_api(), VARIANT_SOURCE_ID)
    if not ok:
        raise StopRun(f"project {VARIANT_SOURCE_ID} is not S0 code; CYP-CONTROL {PILOT_YEAR} not run")
    runs["CYP-CONTROL"] = (VARIANT_SOURCE_ID, run_one(VARIANT_SOURCE_ID, CONTROL_NAME,
                                                      {"startDate": RUN_START_S, "endDate": RUN_END_S}, cid_box), CONTROL_NAME)
    for mode in MODES:
        name = f"WP B1 {mode} {tag}"
        prm = {"startDate": RUN_START_S, "endDate": RUN_END_S, "wp_mode": mode}
        if mode != "cyp":
            prm.update(wp_key=table_key, wp_log_key=f"{LOG_PREFIX}{mode}_{tag}")
        runs[mode] = (pid, run_one(pid, name, prm, cid_box), name)
    return runs, tag


# %% [15] E3 REPORT: native LEAN results against CYP-CONTROL; the decisions actually taken and their outcomes
_api = _qc_api
RUN_START = pd.Timestamp(f"{PILOT_YEAR}-01-01")
CASH = 1_000_000.0
ORDER_RETRIES = 3
LABEL = {"CYP-CONTROL": f"CYP-CONTROL {PILOT_YEAR}", "cyp": "variant code, wp_mode=cyp", "v1": "V1 entries",
         "v3": "V3 entries + exits"}


def read_log(key):
    k, n = key, 1                                      # the module never overwrites: the last of key, key_2, ... is newest
    while store_contains(key + "_" + str(n + 1)):
        n += 1
        k = key + "_" + str(n)
    txt = store_read(k) if store_contains(k) else None
    if txt is None:
        return {}, []
    lines = txt.split("\n")
    counts = json.loads(lines[0].split("|", 1)[1]) if lines and lines[0].startswith("counts|") else {}
    return counts, [l.split("|") for l in lines[1:] if l]


EARLY_ROWS = set()


def report_lean(runs, tag, cal, A, U, RW=None):
    if RW is not None:
        EARLY_ROWS.clear()
        EARLY_ROWS.update((f"{cal[r[0]]:%Y-%m-%d}", r[1]) for r in RW["E"] if r[2] == 1)
    R = {}
    for k, (pid, bid, name) in runs.items():
        done, err, _ = _bt(pid, bid)
        if not done or err:
            print(f"{name}: {'ERROR ' + err[:300] if err else 'not finished'}; left out")
            continue
        R[k] = read_run(pid, bid, name)
        R[k]["bid"] = bid
    banner(f"E3 RESULTS {PILOT_YEAR} (implementation pilot: one year, not evidence of alpha)")
    order = [k for k in ("CYP-CONTROL", "cyp", "v1", "v3") if k in R]
    keys = ["Compounding Annual Return", "Sharpe Ratio", "Drawdown", "Total Fees", "Total Orders",
            "Closed Trades (trade statistics)", "Win Rate", "End Equity"]
    print(pd.DataFrame({LABEL[k]: {s: R[k]["stats"].get(s, "") for s in keys} for k in order}).to_string())
    for k in order:
        rt = {a: b for a, b in R[k]["rt"].items() if a.startswith("WP")}
        if rt:
            print(f"{LABEL[k]} runtime statistics: {rt}")
    verdict = "NOT DECIDABLE"
    if "cyp" in R and "CYP-CONTROL" in R:
        a, b = R["cyp"]["P"], R["CYP-CONTROL"]["P"]
        ea, eb = _num(R["cyp"]["stats"].get("End Equity")), _num(R["CYP-CONTROL"]["stats"].get("End Equity"))
        if a is not None and b is not None and len(a) and len(b):
            ka = set(zip(a["sid"], a["ed"], a["xd"], a["q"].round(6)))
            kb = set(zip(b["sid"], b["ed"], b["xd"], b["q"].round(6)))
            oa = set(zip(R["cyp"]["open"]["sid"], R["cyp"]["open"]["ed"])) if len(R["cyp"]["open"]) else set()
            ob = set(zip(R["CYP-CONTROL"]["open"]["sid"], R["CYP-CONTROL"]["open"]["ed"])) if len(R["CYP-CONTROL"]["open"]) else set()
            verdict = "PASS" if (ka == kb and oa == ob and abs(ea - eb) < 0.01) else "FAIL"
            print(f"\nCHECK variant code with wp_mode=cyp against CYP-CONTROL {PILOT_YEAR}: {verdict}: {len(a)} against {len(b)} "
                  f"closed positions, {len(ka & kb)} identical; open at the end {len(oa)} against {len(ob)}; end equity "
                  f"{ea:,.2f} against {eb:,.2f}")
        else:
            print(f"\nCHECK wp_mode=cyp against CYP-CONTROL: NOT DECIDABLE (positions unavailable); end equity {ea:,.2f} against {eb:,.2f}")
    MEAS["equivalence"] = verdict
    base = "CYP-CONTROL" if "CYP-CONTROL" in R else "cyp"
    rows = {}
    for k in order:
        st = period_stats(R[k]["eq"], R[k]["P"], PILOT_YEAR, PILOT_YEAR, None if k == base else R[base]["eq"])
        if st:
            rows[LABEL[k]] = st
    if rows:
        T_ = pd.DataFrame(rows)
        for m in ("CAGR", "Sharpe_rf0", "MaxDD"):
            if m in T_.index and LABEL[base] in T_.columns:
                T_.loc["d_" + m] = T_.loc[m] - T_.loc[m, LABEL[base]]
        print(f"\n{PILOT_YEAR} from the equity curves and positions (CAGR here = the year's return):")
        print(fmt(T_).to_string())
    for mode in ("v1", "v3"):
        if mode in R:
            decisions_report(mode, R, base, tag, cal, A, U)
    return R


def _match(P_, sid, ed, days=7):
    if P_ is None or not len(P_):
        return None
    m = P_[(P_["sid"] == sid) & ((P_["ed"] - ed).abs() <= pd.Timedelta(days=days))]
    return m.iloc[0] if len(m) else None


def _mark(cal, A, U, sid, d):
    """close of sid on the last session on or before d (research bars), for positions still open at the end"""
    j = U["col"].get(sid)
    if j is None:
        return np.nan
    i = int(np.searchsorted(cal.values, np.datetime64(d), side="right")) - 1
    c = A["C"][:i + 1, j]
    f = np.nonzero(np.isfinite(c))[0]
    return float(c[f[-1]]) if len(f) else np.nan


def decisions_report(mode, R, base, tag, cal, A, U):
    banner(f"{LABEL[mode]}: THE DECISIONS TAKEN AND THEIR NATIVE LEAN OUTCOMES (against {LABEL[base]})")
    counts, lines = read_log(f"{LOG_PREFIX}{mode}_{tag}")
    if counts:
        print("Decision layer counts: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    else:
        print("Decision log not found in the ObjectStore; counts come from the runtime statistics above.")
    V, B = R[mode]["P"], R[base]["P"]
    Vo, Bo = R[mode]["open"], R[base]["open"]
    if V is None or B is None:
        print("Positions not available for both runs: decision outcomes withheld.")
        return
    end = pd.Timestamp(f"{PILOT_YEAR}-12-31")

    def allpos(P_, O_):
        X = P_[["sid", "tk", "ed", "ep", "q", "xd", "xp"]].copy()
        X["open"] = False
        if O_ is not None and len(O_):
            Y = O_[["sid", "tk", "ed", "ep", "q"]].copy()
            Y["xd"], Y["open"] = end, True
            Y["xp"] = [_mark(cal, A, U, s, end) for s in Y["sid"]]
            X = pd.concat([X, Y], ignore_index=True)
        X["pnl"] = (X["xp"] - X["ep"]) * X["q"]
        X["ret"] = X["xp"] / X["ep"] - 1
        return X
    V_, B_ = allpos(V, Vo), allpos(B, Bo)
    early = set(EARLY_ROWS)                            # early-candidate rows of the table (date of the signal bar, sid)
    exits = []
    for p in lines:
        if len(p) > 2 and p[1] == "RANK" and "early=1" in p:
            early.add((p[0], p[2]))
        if len(p) > 2 and p[1] == "EXIT_SIGNAL":
            exits.append(p)
    nxt = {f"{cal[i]:%Y-%m-%d}": cal[i + 1] for i in range(len(cal) - 1)}
    ent = V_.copy()
    prev_s = {cal[i + 1]: f"{cal[i]:%Y-%m-%d}" for i in range(len(cal) - 1)}     # fill session -> signal bar session
    ent["early"] = [(prev_s.get(ed), s) in early for s, ed in zip(ent["sid"], ent["ed"])]
    E_ = ent[ent["early"]]
    print(f"\nEarly-candidate positions opened: {len(E_)} (P&L ${E_['pnl'].sum():,.0f}, open at the end {int(E_['open'].sum())}; "
          "open positions marked at the research close of the last session):")
    if len(E_):
        print(E_[["tk", "ed", "ep", "xd", "xp", "q", "pnl", "ret", "open"]].to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
    if mode == "v3":
        rows = []
        for p in exits:
            d, sid = p[0], p[2]
            xd_exp = nxt.get(d)
            m = V_[(V_["sid"] == sid) & (V_["xd"] == xd_exp) & ~V_["open"]]
            if not len(m):
                continue
            v = m.iloc[0]
            b = _match(B_, sid, v["ed"])
            rows.append(dict(tk=v["tk"], entry=v["ed"].date(), wp_exit=v["xd"].date(), wp_exit_px=v["xp"], q=v["q"],
                             cyp_exit=b["xd"].date() if b is not None else None, cyp_exit_px=b["xp"] if b is not None else np.nan,
                             cyp_open_at_end=bool(b["open"]) if b is not None else None,
                             surrendered_usd=(b["xp"] - v["xp"]) * v["q"] if b is not None else np.nan, signal=p[3:]))
        X_ = pd.DataFrame(rows)
        print(f"\nWuPhase exits executed: {len(X_)}")
        if len(X_):
            print(X_.drop(columns=["signal"]).to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
            s = X_["surrendered_usd"]
            print(f"Upside surrendered against CYP's own continuation of the same position: total ${s.sum():,.0f}; premature "
                  f"exits (CYP's later exit price higher) {int((s > 0).sum())} of {int(s.notna().sum())}; losses avoided "
                  f"{int((s < 0).sum())}")
    closed_b = B_[~B_["open"]]
    top30 = closed_b.sort_values("pnl", ascending=False).head(30)
    q95 = B_["ret"].quantile(0.95)
    top5 = B_[B_["ret"] >= q95]

    def kept(S_):
        n_, pn = 0, 0.0
        for r in S_.itertuples():
            m = _match(V_, r.sid, r.ed)
            if m is not None:
                n_ += 1
                pn += float(m["pnl"])
        return n_, pn
    n30, p30 = kept(top30)
    n5, p5 = kept(top5)
    print(f"\nRetention of CYP's winners: top {len(top30)} dollar winners kept {n30}, their P&L in the variant "
          f"{p30 / max(top30['pnl'].sum(), 1e-9):.1%} of CYP's; top 5% by return ({len(top5)}) kept {n5}, P&L "
          f"{p5 / max(top5['pnl'].sum(), 1e-9):.1%}. Missed large winners (top 5% not taken): {len(top5) - n5}")
    vk = [(_match(B_, r.sid, r.ed) is None) for r in V_.itertuples()]
    bk = [(_match(V_, r.sid, r.ed) is None) for r in B_.itertuples()]
    Vonly, Bonly = V_[np.array(vk, bool)], B_[np.array(bk, bool)]
    print(f"Capital consumed by variant-only positions: {len(Vonly)}, P&L ${Vonly['pnl'].sum():,.0f}; capital freed from "
          f"CYP-only positions: {len(Bonly)}, P&L ${Bonly['pnl'].sum():,.0f} (the opportunity cost of the different choices)")
    MEAS.setdefault("decisions", {})[mode] = dict(early_positions=len(E_), early_pnl=float(E_["pnl"].sum()),
                                                  variant_only=len(Vonly), variant_only_pnl=float(Vonly["pnl"].sum()),
                                                  cyp_only=len(Bonly), cyp_only_pnl=float(Bonly["pnl"].sum()),
                                                  top30_kept=n30, top5_kept=n5, top5=len(top5))
