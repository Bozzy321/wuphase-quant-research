// WuPhase prospective shadow runner (paste into a quantconnect.com tab that is signed in; uses the session cookie,
// no credentials stored). Defines window.__SH. One call per step, because each browser call is time limited.
//   await window.__SH.verify()            -> checks the frozen shadow harness files in QC project 40209177
//   await window.__SH.start("A2D")        -> uploads the day's cfg, compiles, starts the backtest (A2D | BASE | WEEKLY)
//   await window.__SH.poll()              -> status; when complete returns the record JSON string
// No orders reach any broker: these are QC backtests (simulation only). No live capital.
window.__SH = (() => {
  const PID = 40209177;
  const EXP = { "main.py": 212992778, "wplib.py": 181956176 };   // shadow harness v2 (2026-11-30)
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
  const STRAT = { A2D: { POLICY: "A2D", REBAL: "DAILY" }, BASE: { POLICY: "BASE", REBAL: "DAILY" }, WEEKLY: { POLICY: "A2D", REBAL: "WEEKLY" } };
  let cur = null;
  const cfg = (s, end) => ["# WuPhase SHADOW cfg (strategy " + s + ", end " + end.join("-") + ")",
    'POLICY = "' + STRAT[s].POLICY + '"', "LVL = 1.0", "FLOOR = 0.5", "OUT = 8", "BASE_COHORT = []", 'ENTRY = "F0"', "QTH = 0.5",
    'REBAL = "' + STRAT[s].REBAL + '"', "REBAL_DOW = None", "GUARD = False", "COST_MULT = 1.0", "ROLL_MULT = 1.0",
    "START, END = (2009, 6, 1), (" + end.join(", ") + ")", "YR0, YR1, HALF_SPLIT = 2010, " + end[0] + ", 2016", "REPORT_FROM = None",
    "MARKETS = " + JSON.stringify(U.MARKETS), "PHYSICAL = set(" + JSON.stringify(U.PHYSICAL) + ")", "CYCLE = " + JSON.stringify(U.CYCLE),
    "NEXT_MONTH_CONTRACT = set(" + JSON.stringify(U.NEXT) + ")", ""].join("\n");
  return {
    async verify() {
      const out = [];
      for (const fn of Object.keys(EXP)) {
        const rd = await B("files/read", { projectId: PID, name: fn });
        const f = (rd.files || []).find(z => z.name === fn) || {};
        out.push(fn + " ck " + ck(f.content || "") + (ck(f.content || "") === EXP[fn] ? " OK" : " MISMATCH"));
      }
      return out.join("; ");
    },
    async start(s) {
      const v = await this.verify();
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
      cur = { s, end, cfg: c, cfg_ck: ck(c), bt: ((b.backtest || {}).backtestId) || null, verify: v, started_utc: new Date().toISOString() };
      return "started " + s + " " + cur.bt;
    },
    async poll() {
      if (!cur || !cur.bt) return "nothing running";
      const r = await B("backtests/read", { projectId: PID, backtestId: cur.bt });
      const b = r.backtest || {};
      if (!b.completed) return "running " + (b.progress || 0);
      const rs = b.runtimeStatistics || {};
      const SH = {}; Object.keys(rs).filter(k => k.startsWith("SH")).sort().forEach(k => { SH[k] = rs[k]; });
      // QC can flag a backtest complete before its runtime statistics are readable: wait for them, never save an empty record
      if (!SH["SH portfolio"] && b.status && /Completed/.test(b.status)) return "completed, statistics not yet readable: poll again";
      const rec = { strategy: cur.s, harness: { "main.py": EXP["main.py"], "wplib.py": EXP["wplib.py"] }, verify: cur.verify,
        cfg_ck: cur.cfg_ck, cfg: cur.cfg, qc_project: PID, backtest_id: cur.bt, status: b.status, error: b.error || null,
        started_utc: cur.started_utc, recorded_utc: new Date().toISOString(), SH };
      window.__SHlast = JSON.stringify(rec);
      return "complete " + cur.s + " chars " + window.__SHlast.length + " chunks " + Math.ceil(window.__SHlast.length / 850);
    },
    // browser output filters block "=" and "&"; chunks are encoded ("=" -> "~", "&" -> "\u00a6") and decoded by the session
    chunk(i) { return (window.__SHlast || "").slice(i * 850, (i + 1) * 850).replace(/=/g, "~").replace(/&/g, "\u00a6"); } };
})();
"shadow runner loaded";
