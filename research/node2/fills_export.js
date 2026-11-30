// Contract-level fill export for the research node (Track A, 2026-11-30). Run in a quantconnect.com tab.
// 1) fetchOrders(pid, backtestId, key, totalOrders): pages backtests/orders/read (100 per call, 4 in parallel, retry while
//    "loading"); rows [id, symbol value, security id, submit time, last fill time, qty, status, tag, filled qty,
//    avg fill px (from fill events), fee, submission bid, ask, last].
// 2) fillText(rows): filled orders grouped by (contract, fill date, decision date, side, roll flag); fill date = UTC date
//    of the last fill time (bar close 17:00 New York or 15:15 Chicago, same calendar date); decision date = New York
//    date of the submission time (19:00). Text "C:" contracts "symbol,sid;..." then "\nF:" rows
//    "ci,fillDate,decisionDate,qty,avgPx,fee,roll;". Only the strategy's own fill records; no market data.
// 3) pushChunks(prefix, text, pid): deflate (zlib) + base64, split into 60,000-character project files
//    <prefix>0.py.. as Z = '...' (QC's file limit is 64,000), read back and compared.
window.wpq = async (ep, body) => (await fetch('/api/v2/' + ep, { method: 'POST', credentials: 'include',
  headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })).json();
const ymd = s => s.slice(0, 10).replace(/-/g, '');
const nyd = s => { const d = new Date(new Date(s).getTime() - 5 * 3600 * 1000); return d.toISOString().slice(0, 10).replace(/-/g, ''); };
window.fillText = function (rows) {
  const ci = {}, C = [], G = {};
  for (const r of rows) { const [id, sym, sid, t, lf, q, st, tag, fq, px, fee] = r; if (!fq) continue;
    if (!(sid in ci)) { ci[sid] = C.length; C.push(sym + ',' + sid); }
    const roll = tag.startsWith('roll') ? 1 : 0; const k = [ci[sid], ymd(lf), nyd(t), Math.sign(fq), roll].join('|');
    const g = G[k] = G[k] || { c: ci[sid], fd: ymd(lf), dd: nyd(t), q: 0, cash: 0, fee: 0, roll };
    g.q += fq; g.cash += fq * px; g.fee += fee; }
  const F = Object.values(G).sort((a, b) => (a.fd < b.fd ? -1 : a.fd > b.fd ? 1 : a.c - b.c))
    .map(g => [g.c, g.fd, g.dd, g.q, (g.cash / g.q).toPrecision(12), g.fee.toFixed(2), g.roll].join(','));
  return 'C:' + C.join(';') + '\nF:' + F.join(';');
};
window.pushChunks = async function (prefix, text, pid) {
  const cs = new Blob([text]).stream().pipeThrough(new CompressionStream('deflate'));
  const buf = new Uint8Array(await new Response(cs).arrayBuffer()); let bin = '';
  for (let i = 0; i < buf.length; i += 32768) bin += String.fromCharCode.apply(null, buf.subarray(i, i + 32768));
  const b64 = btoa(bin); const n = Math.ceil(b64.length / 60000); const res = [];
  for (let k = 0; k < n; k++) { const name = prefix + k + '.py'; const content = "Z = '" + b64.slice(k * 60000, (k + 1) * 60000) + "'\n";
    let r = await wpq('files/create', { projectId: pid, name, content });
    if (!r.success) r = await wpq('files/update', { projectId: pid, name, content });
    const back = await wpq('files/read', { projectId: pid, name }); const ok = back.files && back.files[0] && back.files[0].content === content;
    res.push(name + (ok ? ' ok' : ' MISMATCH')); }
  return { chunks: n, b64: b64.length, raw: text.length, res };
};
