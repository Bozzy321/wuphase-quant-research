// SB-009: execution-level episode ledger for A2-D (BD2, all 42,447 QC orders already read by SB-007's order_audit.js).
// Fills grouped by market and submission time (roll legs net together). Episode = flat to flat, or to a sign flip (the
// flipping fill is split pro rata). Episode P&L = sum of fill cash flows (-qty x fill price x multiplier) minus fees,
// so rolls, resizes and all costs are included exactly as LEAN filled them. Duration in calendar days (28 days is about
// 20 sessions). Run in the browser tab holding window.__ords; results in window.__EP. Prices are not exported.
