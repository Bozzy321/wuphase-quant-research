// Run in a browser tab on www.aqr.com (same origin). Downloads the public xlsx, unzips it with the browser's
// DecompressionStream, parses sheet1 (TSMOM Factors) into window.__TSM = [{m:'YYYY-MM', ALL, CM, EQ, FI, FX}], and
// computes the statistics in results.md. Raw returns are not committed (AQR copyright; reconstructed on each update).
const URL_ = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/Time-Series-Momentum-Factors-Monthly.xlsx";
async function loadTSMOM() {
  const buf = await fetch(URL_).then(r => r.arrayBuffer()); const u = new Uint8Array(buf); const dv = new DataView(buf);
  let eocd = -1; for (let i = u.length - 22; i >= 0; i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  let p = dv.getUint32(eocd + 16, true); const n = dv.getUint16(eocd + 10, true); const files = {};
  for (let k = 0; k < n; k++) { const meth = dv.getUint16(p + 10, true), csz = dv.getUint32(p + 20, true), nl = dv.getUint16(p + 28, true),
    el = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true), lo = dv.getUint32(p + 42, true);
    files[new TextDecoder().decode(u.slice(p + 46, p + 46 + nl))] = { meth, csz, lo }; p += 46 + nl + el + cl; }
  const unz = async name => { const f = files[name]; const nl = dv.getUint16(f.lo + 26, true), el = dv.getUint16(f.lo + 28, true);
    const data = u.slice(f.lo + 30 + nl + el, f.lo + 30 + nl + el + f.csz); if (f.meth === 0) return new TextDecoder().decode(data);
    const out = await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream("deflate-raw"))).arrayBuffer();
    return new TextDecoder().decode(out); };
  const ss = await unz("xl/sharedStrings.xml");
  const S = [...ss.matchAll(/<si>([\s\S]*?)<\/si>/g)].map(m => [...m[1].matchAll(/<t[^>]*>([\s\S]*?)<\/t>/g)].map(x => x[1]).join(""));
  const x = await unz("xl/worksheets/sheet1.xml"); const rows = [];
  for (const rm of x.matchAll(/<row [^>]*r="(\d+)"[^>]*>([\s\S]*?)<\/row>/g)) { const c = {};
    for (const m of rm[2].matchAll(/<c r="([A-Z]+)\d+"([^>]*)>(?:<f>[^<]*<\/f>)?(?:<v>([^<]*)<\/v>)?/g)) { let v = m[3]; if (/t="s"/.test(m[2]) && v != null) v = S[+v]; c[m[1]] = v; }
    rows.push([+rm[1], c]); }
  const d2s = n => new Date(Date.UTC(1899, 11, 30) + n * 86400000).toISOString().slice(0, 7);
  return rows.filter(([r, c]) => r > 18 && c.A && c.B).map(([r, c]) => ({ m: d2s(+c.A), ALL: +c.B, CM: +c.C, EQ: +c.D, FI: +c.E, FX: +c.F }));
}
// Statistics: per-series mean x 12, sd x sqrt(12), Sharpe, CAGR of compounded excess returns, max drawdown, longest
// underwater spell; decades; rolling 3/5/10-year annualised compounded returns; fixed episode list from external
// chronology (written before computing): 1987-10..12, 1990-08..10, 1994-02..06, 1998-08..10, 2000-09..2002-09,
// 2007-11..2009-03, 2009-03..12, 2011-07..10, 2020-02..04, 2022-01..12, 2023-01..2026-05.
