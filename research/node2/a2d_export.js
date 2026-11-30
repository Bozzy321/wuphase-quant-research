// A2-D ledger completion, browser side (run in a quantconnect.com tab after loading window.__ords with the BD2 order list,
// project 40112505, backtest 76eab85bc8554c0d0298fba1cfc7f102, rows as in SB-009 ledger.js plus window.__sid symbol ids).
// Episode logic is ledger.js unchanged (flat to flat or sign flip; flip fill split pro rata; P&L = fill cash flows minus
// fees). Added only bookkeeping needed by the research node: decision and fill dates of entry and exit, entry quantity,
// the root-level position path (net position after each fill group), and contract-level holdings at the end (for an
// independent mark to market of open episodes). Exported as small text files (no prices except own fill-derived cash).
const M = { ES: 50, NQ: 20, RTY: 50, NKD: 5, ZT: 2000, ZF: 1000, ZN: 1000, ZB: 1000, "6E": 125000, "6J": 12500000, "6B": 62500,
  "6A": 100000, GC: 100, SI: 5000, HG: 25000, CL: 1000, NG: 10000, ZW: 5000, ZC: 5000, ZS: 5000 };
const root = s => { for (const r of ["NKD", "RTY", "6E", "6J", "6B", "6A", "ES", "NQ", "ZT", "ZF", "ZN", "ZB", "GC", "SI", "HG", "CL", "NG", "ZW", "ZC", "ZS"]) if (s.startsWith(r)) return r; return null; };
const dd = t => t.slice(0, 10).replace(/-/g, "");
function buildLedger2(ords) {
  const G = {}, hold = {};
  for (const o of ords) { const [id, sym, t, lf, q, st, tag, fq, fp, fee] = o; if (!fq) continue; const r = root(sym); const k = r + "|" + t;
    G[k] = G[k] || { r, t, f: lf, q: 0, cash: 0, fee: 0 }; G[k].q += fq; G[k].cash += -fq * fp * M[r]; G[k].fee += fee;
    if (lf > G[k].f) G[k].f = lf; hold[sym] = (hold[sym] || 0) + fq; }
  const ev = Object.values(G).sort((a, b) => (a.t < b.t ? -1 : 1)); const pos = {}, cur = {}; const E = [], PATH = [];
  for (const e of ev) { const p0 = pos[e.r] || 0, p1 = p0 + e.q; pos[e.r] = p1;
    if (p1 !== p0) PATH.push([e.r, dd(e.f), p1]);
    if (p0 === 0 && p1 !== 0) { cur[e.r] = { r: e.r, d0: e.t, f0: e.f, s: Math.sign(p1), cash: e.cash, fee: e.fee, n: 1, maxq: Math.abs(p1), q0: Math.abs(p1) }; continue; }
    const c = cur[e.r]; if (!c) continue;
    if (p1 !== 0 && Math.sign(p1) === Math.sign(p0)) { c.cash += e.cash; c.fee += e.fee; c.n++; c.maxq = Math.max(c.maxq, Math.abs(p1)); continue; }
    const f = p1 === 0 ? 1 : Math.abs(p0) / Math.abs(e.q);
    c.cash += e.cash * f; c.fee += e.fee * f; c.d1 = e.t; c.f1 = e.f; E.push(c);
    cur[e.r] = p1 !== 0 ? { r: e.r, d0: e.t, f0: e.f, s: Math.sign(p1), cash: e.cash * (1 - f), fee: e.fee * (1 - f), n: 1, maxq: Math.abs(p1), q0: Math.abs(p1) } : null; }
  for (const e of E) e.pnl = e.cash - e.fee;
  const open = Object.values(cur).filter(Boolean);
  const held = Object.entries(hold).filter(([s, q]) => Math.abs(q) > 1e-9).map(([s, q]) => [s, window.__sid[s], q]);
  return { closed: E, open, pos, PATH, held };
}
// text encodings: episodes "r,d0,f0,d1,f1,s,pnl,fee,n,maxq,q0;" (d1/f1/pnl empty for open; open carries cash);
// path "r,fillDate,posAfter;" ; held "symbol,sid,qty;"
function exportText(L) {
  const ep = L.closed.map(e => [e.r, dd(e.d0), dd(e.f0), dd(e.d1), dd(e.f1), e.s, e.pnl.toFixed(0), e.fee.toFixed(0), e.n, e.maxq, e.q0].join(","));
  const op = L.open.map(e => [e.r, dd(e.d0), dd(e.f0), "", "", e.s, e.cash.toFixed(0), e.fee.toFixed(0), e.n, e.maxq, e.q0].join(","));
  return { EP: ep.join(";"), OP: op.join(";"), PATH: L.PATH.map(x => x.join(",")).join(";"), HELD: L.held.map(x => x.join(",")).join(";") };
}
