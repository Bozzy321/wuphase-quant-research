// SB-007 order-level audit, run in a quantconnect.com tab (session cookie). Backtest BD2 (Stage B A2-D, project 40112505).
// 1) page backtests/orders/read in blocks of 100 (first call returns status "loading"; retry), keep compact rows:
//    [id, ticker, submit time, last fill time, qty, status, tag, filled qty, avg fill px, fee, sub bid, sub ask, sub last]
// 2) aggregate fees, contracts, signed deviation of fill from the submission mid (USD and ticks), fill delay (hours),
//    full run and window (last fill >= 2023-01-01); 3) pick every fill > 2% from the submission mid plus every 283rd
//    order and re-read their security ids for the research-node check (cells 8 to 11).
// Contract specs used for USD conversion: tick, multiplier per root (CME/CBOT/COMEX/NYMEX standard contracts).
