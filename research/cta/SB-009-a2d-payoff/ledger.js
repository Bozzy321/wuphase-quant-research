// SB-009: execution-level episode ledger for A2-D (BD2, all 42,447 QC orders already read by SB-007's order_audit.js).
// Fills grouped by market and submission time (roll legs net together). Episode = flat to flat, or to a sign flip (the
// flipping fill is split pro rata). Episode P&L = sum of fill cash flows (-qty x fill price x multiplier) minus fees,
// so rolls, resizes and all costs are included exactly as LEAN filled them. Duration in calendar days (28 days is about
// 20 sessions). Run in the browser tab holding window.__ords; results in window.__EP. Prices are not exported.

// ---- executable reconstruction (as run on 2026-11-30 against BD2; window.__ords rows are
// [id, ticker, submit time, last fill time, qty, status, tag, filled qty, avg fill px, fee, bid, ask, last]) ----
const M = { ES: 50, NQ: 20, RTY: 50, NKD: 5, ZT: 2000, ZF: 1000, ZN: 1000, ZB: 1000, "6E": 125000, "6J": 12500000, "6B": 62500,
  "6A": 100000, GC: 100, SI: 5000, HG: 25000, CL: 1000, NG: 10000, ZW: 5000, ZC: 5000, ZS: 5000 };
const CL = { ES: "equity", NQ: "equity", RTY: "equity", NKD: "equity", ZT: "rates", ZF: "rates", ZN: "rates", ZB: "rates", "6E": "fx",
  "6J": "fx", "6B": "fx", "6A": "fx", GC: "metals", SI: "metals", HG: "metals", CL: "energy", NG: "energy", ZW: "ags", ZC: "ags", ZS: "ags" };
const root = s => { for (const r of ["NKD", "RTY", "6E", "6J", "6B", "6A", "ES", "NQ", "ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]) if (s.startsWith(r)) return r; return null; };
function buildLedger(ords) {
  const G = {};
  for (const o of ords) { const [id, sym, t, lf, q, st, tag, fq, fp, fee] = o; if (!fq) continue; const r = root(sym); const k = r + "|" + t;
    G[k] = G[k] || { r, t, q: 0, cash: 0, fee: 0 }; G[k].q += fq; G[k].cash += -fq * fp * M[r]; G[k].fee += fee; }
  const ev = Object.values(G).sort((a, b) => (a.t < b.t ? -1 : 1)); const pos = {}, cur = {}; const E = [];
  for (const e of ev) { const p0 = pos[e.r] || 0, p1 = p0 + e.q; pos[e.r] = p1;
    if (p0 === 0 && p1 !== 0) { cur[e.r] = { r: e.r, d0: e.t, s: Math.sign(p1), cash: e.cash, fee: e.fee, n: 1, maxq: Math.abs(p1) }; continue; }
    const c = cur[e.r]; if (!c) continue;
    if (p1 !== 0 && Math.sign(p1) === Math.sign(p0)) { c.cash += e.cash; c.fee += e.fee; c.n++; c.maxq = Math.max(c.maxq, Math.abs(p1)); continue; }
    const f = p1 === 0 ? 1 : Math.abs(p0) / Math.abs(e.q);          // flip: split the fill pro rata
    c.cash += e.cash * f; c.fee += e.fee * f; c.d1 = e.t; E.push(c);
    cur[e.r] = p1 !== 0 ? { r: e.r, d0: e.t, s: Math.sign(p1), cash: e.cash * (1 - f), fee: e.fee * (1 - f), n: 1, maxq: Math.abs(p1) } : null; }
  for (const e of E) { e.pnl = e.cash - e.fee; e.days = Math.round((new Date(e.d1) - new Date(e.d0)) / 86400000); e.cls = CL[e.r]; e.yr = e.d0.slice(0, 4); }
  return { closed: E, open: Object.values(cur).filter(Boolean), pos };
}
// window.__EP = buildLedger(window.__ords).closed;
