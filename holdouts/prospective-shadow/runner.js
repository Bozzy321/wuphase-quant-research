// WuPhase prospective shadow runner (paste into a quantconnect.com tab that is signed in; uses the session cookie,
// no credentials stored). Defines window.__SH. One call per step, because each browser call is time limited.
//   await window.__SH.verify()            -> checks the frozen shadow harness files (project 40220392: A2D BASE WEEKLY,
//                                            harness v2.1; project 40220395: M1 D1 of H-SLOWFREQ-001 W2, harness v3.1)
//   await window.__SH.start("A2D")        -> uploads the day's cfg, compiles, starts the backtest (A2D | BASE | WEEKLY | M1 | D1
//                                            | CE-M1-R0 | CE-M1-R1 | CE-M3-R1; the CE arms use project 40226788, harness v3.1-CE)
//   window.__SH.order                     -> the daily order of strategies
//   await window.__SH.poll()              -> status; when complete returns the record JSON string
// No orders reach any broker: these are QC backtests (simulation only). No live capital.
window.__SH = (() => {
  const PROJ = { V2: { pid: 40220392, exp: { "main.py": 214378201, "wplib.py": 188404346 } },     // shadow harness v2.1 (order record; v2 was 40209177)
                  V3: { pid: 40220395, exp: { "main.py": 179019055, "wplib.py": 188404346 } },     // v3.1 (order record; v3 was 40216607)
                  V3CE: { pid: 40226788, exp: { "main.py": 180663161, "wplib.py": 190549196, "wpra.py": 46671746, "wpce.py": 34987195 } } };   // v3.1-CE (CE-003 arms, from 2026-11-30)
  const B = (u, b) => fetch("/api/v2/" + u, { method: "POST", credentials: "include",
    headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) }).then(r => r.json());
  const ck = s => { let h = 0; for (let i = 0; i < s.length; i++) h = (h + s.charCodeAt(i) * ((i % 97) + 1)) % 1000000007; return h; };
  const U = {
    MARKETS: { equity: ["ES", "NQ", "RTY", "NKD"], rates: ["ZT", "ZF", "ZN", "ZB"], fx: ["6E", "6J", "6B", "6A"],
      metals: ["GC", "SI", "HG"], energy: ["CL", "NG"], ags: ["ZW", "ZC", "ZS"] },
    PHYSICAL: ["ags", "metals", "rates"],
    CYCLE: { ES: [3, 6, 9, 12], NQ: [3, 6, 9, 12], RTY: [3, 6, 9, 12], NKD: [3, 6, 9, 12], ZT: [3, 6, 9, 12], ZF: [3, 6, 9, 12],
      ZN: [3, 6, 9, 12], ZB: [3, 6, 9, 12], "6E": [3, 6, 9, 12], "6J": [3, 6, 9, 12], "6B": [3, 6, 9, 12], "6A": [3, 6, 9, 12],
      GC: [2, 4, 6, 8, 10, 12], SI: [3, 5, 7, 9, 12], HG: [3, 5, 7, 9, 12], CL: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
      NG: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], ZW: [3, 5, 7, 9, 12], ZC: [3, 5, 7, 9, 12], ZS: [1, 3, 5, 7, 11] },
    NEXT: ["CL", "NG"] };
  const STRAT = { A2D: { POLICY: "A2D", REBAL: "DAILY", P: "V2" }, BASE: { POLICY: "BASE", REBAL: "DAILY", P: "V2" },
    WEEKLY: { POLICY: "A2D", REBAL: "WEEKLY", P: "V2" },
    M1: { POLICY: "BASE", REBAL: "DAILY", P: "V3", SF: ["TS12M", "MONTHLY", "MONTHLY", "CLASS", "1.0", "1.5"] },
    D1: { POLICY: "BASE", REBAL: "DAILY", P: "V3", SF: ["TS12M", "DAILY", "DAILY", "CLASS", "1.0", "1.5"] },
    "CE-M1-R0": { P: "V3CE", CE: ["R0", "MONTHLY"] }, "CE-M1-R1": { P: "V3CE", CE: ["R1", "MONTHLY"] },
    "CE-M3-R1": { P: "V3CE", CE: ["R1", "DAILY"] } };
  // CE-003 arms (registration-CE-2026-11-30.md): the research cfg of experiments/CE-003-structural-cta with OUT = 8 and the day's end
  const CET = "POLICY = \"BASE\"\nLVL = 1.0\nFLOOR = 0.5\nOUT = 8\nBASE_COHORT = []\nENTRY = \"F0\"\nQTH = 0.5\nREBAL = \"DAILY\"\nREBAL_DOW = None\nGUARD = False\nCOST_MULT = 1.0\nROLL_MULT = 1.0\nSTART, END = (2009, 6, 1), (@END@)\nYR0, YR1, HALF_SPLIT = 2010, @YR1@, 2016\nREPORT_FROM = None\nMARKETS = {\"equity\": [\"ES\", \"NQ\", \"RTY\", \"NKD\", \"MES\", \"MNQ\", \"M2K\"], \"rates\": [\"ZT\", \"ZF\", \"ZN\", \"ZB\"], \"fx\": [\"6E\", \"6J\", \"6B\", \"6A\", \"M6E\", \"MJY\", \"M6B\", \"M6A\"], \"metals\": [\"GC\", \"SI\", \"HG\", \"MGC\", \"SIL\"], \"energy\": [\"CL\", \"NG\", \"MCL\"], \"ags\": [\"ZW\", \"ZC\", \"ZS\"]}\nPHYSICAL = set([\"ags\", \"metals\", \"rates\"])\nCYCLE = {\"ES\": [3, 6, 9, 12], \"NQ\": [3, 6, 9, 12], \"RTY\": [3, 6, 9, 12], \"NKD\": [3, 6, 9, 12], \"ZT\": [3, 6, 9, 12], \"ZF\": [3, 6, 9, 12], \"ZN\": [3, 6, 9, 12], \"ZB\": [3, 6, 9, 12], \"6E\": [3, 6, 9, 12], \"6J\": [3, 6, 9, 12], \"6B\": [3, 6, 9, 12], \"6A\": [3, 6, 9, 12], \"GC\": [2, 4, 6, 8, 10, 12], \"SI\": [3, 5, 7, 9, 12], \"HG\": [3, 5, 7, 9, 12], \"CL\": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], \"NG\": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], \"ZW\": [3, 5, 7, 9, 12], \"ZC\": [3, 5, 7, 9, 12], \"ZS\": [1, 3, 5, 7, 11], \"MES\": [3, 6, 9, 12], \"MNQ\": [3, 6, 9, 12], \"M2K\": [3, 6, 9, 12], \"M6E\": [3, 6, 9, 12], \"MJY\": [3, 6, 9, 12], \"M6B\": [3, 6, 9, 12], \"M6A\": [3, 6, 9, 12], \"MGC\": [2, 4, 6, 8, 10, 12], \"SIL\": [3, 5, 7, 9, 12], \"MCL\": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]}\nNEXT_MONTH_CONTRACT = set([\"CL\", \"NG\", \"MCL\"])\nSF_SIGNAL = \"TS12M\"\nSF_FREQ = \"MONTHLY\"\nSF_HOLD = \"MONTHLY\"\nSF_CONSTRUCT = \"CLASS\"\nSF_SCALAR = 1.0\nSF_RISKX = 1.5\nRA_ARM = \"R0\"\nRA_CAPITAL = 1000000\nCE_MODE = \"CAP\"\n";
  const cecfg = (s, end) => "# WuPhase SHADOW cfg (strategy " + s + ", end " + end.join("-") + ")\n" + CET.replace("@END@", end.join(", "))
    .replace("@YR1@", String(end[0])).replace('RA_ARM = "R0"', 'RA_ARM = "' + STRAT[s].CE[0] + '"').replace('SF_HOLD = "MONTHLY"', 'SF_HOLD = "' + STRAT[s].CE[1] + '"');
  const sfl = s => STRAT[s].SF ? ['SF_SIGNAL = "' + STRAT[s].SF[0] + '"', 'SF_FREQ = "' + STRAT[s].SF[1] + '"', 'SF_HOLD = "' + STRAT[s].SF[2] + '"',
    'SF_CONSTRUCT = "' + STRAT[s].SF[3] + '"', "SF_SCALAR = " + STRAT[s].SF[4], "SF_RISKX = " + STRAT[s].SF[5]] : [];
  let cur = null;
  const cfg = (s, end) => STRAT[s].CE ? cecfg(s, end) : cfg0(s, end);
  const cfg0 = (s, end) => ["# WuPhase SHADOW cfg (strategy " + s + ", end " + end.join("-") + ")",
    'POLICY = "' + STRAT[s].POLICY + '"', "LVL = 1.0", "FLOOR = 0.5", "OUT = 8", "BASE_COHORT = []", 'ENTRY = "F0"', "QTH = 0.5",
    'REBAL = "' + STRAT[s].REBAL + '"', "REBAL_DOW = None", "GUARD = False", "COST_MULT = 1.0", "ROLL_MULT = 1.0",
    "START, END = (2009, 6, 1), (" + end.join(", ") + ")", "YR0, YR1, HALF_SPLIT = 2010, " + end[0] + ", 2016", "REPORT_FROM = None",
    "MARKETS = " + JSON.stringify(U.MARKETS), "PHYSICAL = set(" + JSON.stringify(U.PHYSICAL) + ")", "CYCLE = " + JSON.stringify(U.CYCLE),
    "NEXT_MONTH_CONTRACT = set(" + JSON.stringify(U.NEXT) + ")"].concat(sfl(s), [""]).join("\n");
  return {
    order: ["A2D", "BASE", "WEEKLY", "M1", "D1", "CE-M1-R0", "CE-M1-R1", "CE-M3-R1"],
    async verify(s) {
      const out = [];
      for (const pk of (s ? [STRAT[s].P] : Object.keys(PROJ))) {
        const { pid, exp } = PROJ[pk];
        for (const fn of Object.keys(exp)) {
          const rd = await B("files/read", { projectId: pid, name: fn });
          const f = (rd.files || []).find(z => z.name === fn) || {};
          out.push(pk + " " + fn + " ck " + ck(f.content || "") + (ck(f.content || "") === exp[fn] ? " OK" : " MISMATCH"));
        }
      }
      return out.join("; ");
    },
    async start(s) {
      if (!STRAT[s]) return "STOP unknown strategy " + s;
      const PID = PROJ[STRAT[s].P].pid;
      const v = await this.verify(s);
      if (/MISMATCH/.test(v)) return "STOP frozen harness mismatch: " + v;
      const d = new Date(); const end = [d.getUTCFullYear(), d.getUTCMonth() + 1, d.getUTCDate()];
      const c = cfg(s, end);
      let u = await B("files/update", { projectId: PID, name: "wpcfg.py", content: c });
      if (!u.success) u = await B("files/create", { projectId: PID, name: "wpcfg.py", content: c });
      const rd = await B("files/read", { projectId: PID, name: "wpcfg.py" });
      const f = (rd.files || []).find(z => z.name === "wpcfg.py") || {};
      if (f.content !== c) return "STOP cfg readback mismatch";
      const cc = await B("compile/create", { projectId: PID });
      let st = cc, k = 0;
      while (k < 15 && st.state !== "BuildSuccess" && st.state !== "BuildError") {
        await new Promise(r => setTimeout(r, 2000)); st = await B("compile/read", { projectId: PID, compileId: cc.compileId }); k++; }
      if (st.state !== "BuildSuccess") return "STOP compile " + st.state;
      const b = await B("backtests/create", { projectId: PID, compileId: cc.compileId, backtestName: "SHADOW " + s + " " + end.join("-") });
      cur = { s, pid: PID, exp: PROJ[STRAT[s].P].exp, end, cfg: c, cfg_ck: ck(c), bt: ((b.backtest || {}).backtestId) || null, verify: v, started_utc: new Date().toISOString() };
      return "started " + s + " " + cur.bt;
    },
    async poll() {
      if (!cur || !cur.bt) return "nothing running";
      const r = await B("backtests/read", { projectId: cur.pid, backtestId: cur.bt });
      const b = r.backtest || {};
      if (!b.completed) return "running " + (b.progress || 0);
      const rs = b.runtimeStatistics || {};
      const SH = {}; Object.keys(rs).filter(k => k.startsWith("SH")).sort().forEach(k => { SH[k] = rs[k]; });
      // QC can flag a backtest complete before its runtime statistics are readable: wait for them, never save an empty record
      if (!SH["SH portfolio"] && b.status && /Completed/.test(b.status)) return "completed, statistics not yet readable: poll again";
      const rec = { strategy: cur.s, harness: { "main.py": cur.exp["main.py"], "wplib.py": cur.exp["wplib.py"] }, verify: cur.verify,
        cfg_ck: cur.cfg_ck, cfg: cur.cfg, qc_project: cur.pid, backtest_id: cur.bt, status: b.status, error: b.error || null,
        started_utc: cur.started_utc, recorded_utc: new Date().toISOString(), SH };
      // completeness warning (reporting only, never a failure): every market line needs its SH o line, and the order
      // entries in the SH o lines must add up to the "orders N" of SH orders (QC keeps at most 50 custom statistics)
      const mkt = Object.keys(SH).filter(k => /^SH [A-Z0-9]+$/.test(k) && !["SH eq6", "SH idle", "SH portfolio", "SH orders", "SH error", "SH none"].includes(k));
      const nO = Object.keys(SH).filter(k => /^SH o [A-Z0-9]+$/.test(k)).length;
      const nE = Object.keys(SH).filter(k => k.startsWith("SH o ")).reduce((a, k) => a + (SH[k].match(/ord [+-]\d+/g) || []).length, 0);
      const nS = +(((SH["SH orders"] || "").match(/orders (\d+)/) || [0, -1])[1]);
      const warn = [];
      if (SH["SH error"]) warn.push("SH error present");
      if (nO < mkt.length) warn.push("market lines " + mkt.length + " but SH o lines " + nO);
      if (nE !== nS) warn.push("order entries " + nE + " but SH orders says " + nS);
      if (warn.length) rec.warn = warn;
      window.__SHlast = JSON.stringify(rec);
      return "complete " + cur.s + " chars " + window.__SHlast.length + " chunks " + Math.ceil(window.__SHlast.length / 850) + (warn.length ? " WARNING " + warn.join("; ") : "");
    },
    // browser output filters block "=" and "&"; chunks are encoded ("=" -> "~", "&" -> "\u00a6") and decoded by the session
    chunk(i) { return (window.__SHlast || "").slice(i * 850, (i + 1) * 850).replace(/=/g, "~").replace(/&/g, "\u00a6"); } };
})();
"shadow runner loaded";
