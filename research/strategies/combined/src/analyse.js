// XS-001 analysis (Track D, 2026-12-01). Runs in a quantconnect.com tab after the backtests finish.
// Inputs: window.LOGS[arm] = array of log lines of each XS-001 backtest; window.CED = {YYYY-MM-DD: equity} for the
// trend reference CE-M1-R0 (QC project 40226658, backtest 6acf7bd5c4aeeabc6726b119bfc68349, chart 'Strategy Equity',
// last value per New York date). Output: window.RES[arm] with the statistics written to results.md.
(function () {
  const D0 = Date.UTC(2000, 0, 1);
  const iso = d => new Date(D0 + d * 86400000).toISOString().slice(0, 10);
  const FROM = '2010-07-01', TO = '2026-10-31';
  const PER = [['2010-12', '2010-07-01', '2012-12-31'], ['2013-16', '2013-01-01', '2016-12-31'], ['2017-19', '2017-01-01', '2019-12-31'],
    ['2020-22', '2020-01-01', '2022-12-31'], ['2023-26', '2023-01-01', '2026-10-31']];
  const CRISES = [['Aug2011', '2011-08-01', '2011-08-31'], ['H2-2014', '2014-07-01', '2014-12-31'], ['Aug2015', '2015-08-01', '2015-08-31'],
    ['Q4-2018', '2018-10-01', '2018-12-31'], ['Covid', '2020-02-01', '2020-04-30'], ['2022', '2022-01-01', '2022-12-31'], ['Apr2025', '2025-04-01', '2025-04-30']];
  const parseEq = L => { const m = {}; for (const l of L) { const s = String(l); const i = s.indexOf('EQ|'); if (i < 0 || s.includes('EQ0|')) continue;
    for (const p of s.slice(i + 3).split(',')) { const [d, v] = p.split(':'); m[iso(+d)] = +v; } } return m; };
  const rets = (m, a, b) => { const ks = Object.keys(m).filter(k => k >= a && k <= b).sort(); const r = {}; for (let i = 1; i < ks.length; i++) r[ks[i]] = m[ks[i]] / m[ks[i - 1]] - 1; return r; };
  const mean = x => x.reduce((s, v) => s + v, 0) / Math.max(x.length, 1);
  const sd = x => { const u = mean(x); return Math.sqrt(x.reduce((s, v) => s + (v - u) ** 2, 0) / Math.max(x.length - 1, 1)); };
  const corr = (x, y) => { const ux = mean(x), uy = mean(y); let a = 0, b = 0, c = 0; for (let i = 0; i < x.length; i++) { a += (x[i] - ux) * (y[i] - uy); b += (x[i] - ux) ** 2; c += (y[i] - uy) ** 2; } return a / Math.sqrt(b * c); };
  const stats = (m, a, b) => { const ks = Object.keys(m).filter(k => k >= a && k <= b).sort(); if (ks.length < 3) return null; const r = Object.values(rets(m, a, b));
    const yrs = (Date.parse(ks[ks.length - 1]) - Date.parse(ks[0])) / (365.25 * 86400000); const cagr = (m[ks[ks.length - 1]] / m[ks[0]]) ** (1 / yrs) - 1;
    let pk = -1, dd = 0, uw = 0, uwMax = 0, ddEnd = null; for (const k of ks) { if (m[k] >= pk) { pk = m[k]; uw = 0; } else { uw++; uwMax = Math.max(uwMax, uw); } const d = m[k] / pk - 1; if (d < dd) { dd = d; ddEnd = k; } }
    return {cagr: +(100 * cagr).toFixed(2), vol: +(100 * sd(r) * Math.sqrt(252)).toFixed(2), sharpe: +(mean(r) / sd(r) * Math.sqrt(252)).toFixed(3), maxdd: +(100 * dd).toFixed(1), trough: ddEnd, uw: uwMax}; };
  const monthly = m => { const ks = Object.keys(m).sort(); const last = {}; for (const k of ks) last[k.slice(0, 7)] = m[k]; const ms = Object.keys(last).sort(); const r = {};
    for (let i = 1; i < ms.length; i++) r[ms[i]] = last[ms[i]] / last[ms[i - 1]] - 1; return r; };
  const weekly = m => { const ks = Object.keys(m).sort(); const last = {}; for (const k of ks) { const d = new Date(k); const wk = Math.floor((Date.parse(k) / 86400000 + 3) / 7); last[wk] = m[k]; }
    const ws = Object.keys(last).map(Number).sort((a, b) => a - b); const r = {}; for (let i = 1; i < ws.length; i++) r[ws[i]] = last[ws[i]] / last[ws[i - 1]] - 1; return r; };
  const pair = (rx, ry, f) => { const xs = [], ys = []; for (const k of Object.keys(rx)) if (k in ry && (!f || f(k))) { xs.push(rx[k]); ys.push(ry[k]); } return [xs, ys]; };
  const cum = (m, a, b) => { const ks = Object.keys(m).filter(k => k >= a && k <= b).sort(); const prev = Object.keys(m).filter(k => k < a).sort().pop(); return ks.length && prev ? +(100 * (m[ks[ks.length - 1]] / m[prev] - 1)).toFixed(1) : null; };
  window.analyse = (arm, ref) => {
    const E = parseEq(window.LOGS[arm]); const R = window.CED; const res = {arm, n: Object.keys(E).length};
    res.full = stats(E, FROM, TO); res.per = PER.map(([n, a, b]) => [n, stats(E, a, b)]);
    const rd = rets(E, FROM, TO), cd = rets(R, FROM, TO);
    const [x0, y0] = pair(rd, cd); res.cd0 = +corr(x0, y0).toFixed(3);
    const cdl = {}; const ck = Object.keys(cd).sort(); for (let i = 0; i + 1 < ck.length; i++) cdl[ck[i + 1]] = cd[ck[i]];
    const [x1, y1] = pair(rd, cdl); res.cd_lag = +corr(x1, y1).toFixed(3);
    const em = monthly(E), cm = monthly(R); const [xm, ym] = pair(em, cm, k => k >= '2010-08' && k <= '2026-10'); res.cm = +corr(xm, ym).toFixed(3); res.nm = xm.length;
    const ew = weekly(E), cw = weekly(R); const [xw, yw] = pair(ew, cw); res.cw = +corr(xw, yw).toFixed(3);
    res.cm_per = PER.map(([n, a, b]) => { const [x, y] = pair(em, cm, k => k >= a.slice(0, 7) && k <= b.slice(0, 7)); return [n, +corr(x, y).toFixed(2)]; });
    const [xd, yd] = pair(em, cm, k => k >= '2010-08' && cm[k] < 0); res.down = {n: xd.length, corr: +corr(xd, yd).toFixed(2), arm_mean: +(100 * mean(xd)).toFixed(2), ce_mean: +(100 * mean(yd)).toFixed(2), arm_pos_share: +(xd.filter(v => v > 0).length / xd.length).toFixed(2)};
    const [xu, yu] = pair(em, cm, k => k >= '2010-08' && cm[k] >= 0); res.up = {n: xu.length, arm_mean: +(100 * mean(xu)).toFixed(2)};
    const ks = Object.keys(rd).filter(k => k in cd).sort(); const rc = []; for (let i = 252; i <= ks.length; i += 21) { const w = ks.slice(i - 252, i); rc.push(corr(w.map(k => rd[k]), w.map(k => cd[k]))); }
    rc.sort((a, b) => a - b); res.roll = [rc[0], rc[Math.floor(rc.length / 2)], rc[rc.length - 1]].map(v => +v.toFixed(2));
    res.crisis = CRISES.map(([n, a, b]) => [n, cum(E, a, b), cum(R, a, b)]);
    if (ref && window.LOGS[ref]) { const T = parseEq(window.LOGS[ref]); const td = rets(T, FROM, TO); const [xt, yt] = pair(rd, td); res.c_t12 = +corr(xt, yt).toFixed(3);
      const tm = monthly(T); const [xtm, ytm] = pair(em, tm, k => k >= '2010-08'); res.cm_t12 = +corr(xtm, ytm).toFixed(3); }
    const sl = (window.LOGS[arm] || []).map(String).filter(s => /SUM\||CNT\||CTR\||RV\||ERR\|/.test(s)).map(s => s.slice(s.search(/[A-Z]+\|/)));
    res.lines = sl; window.RES = window.RES || {}; window.RES[arm] = res; return res;
  };
  // CE chart preparation used for every number in results.md: keep weekdays only (the chart also carries weekend
  // points), then shift back one weekday, because the chart dates each value one weekday later than XS-001's decision
  // date (checked on B-TC: daily correlation 0.566 at this alignment, 0.047 unshifted, 0.032 and 0.003 at other lags).
  window.prepCE = raw => { const k = Object.keys(raw).filter(d => ![0, 6].includes(new Date(d).getUTCDay())).sort(); const o = {};
    for (let i = 0; i + 1 < k.length; i++) o[k[i]] = raw[k[i + 1]]; return o; };
  window.ceStats = () => ({full: stats(window.CED, FROM, TO), per: PER.map(([n, a, b]) => [n, stats(window.CED, a, b)])});
})();
