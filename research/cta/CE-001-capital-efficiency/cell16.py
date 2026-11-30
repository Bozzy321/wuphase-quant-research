# CE-001 cell 16: contract granularity and capital, standard contracts vs the micros QC actually has.
# Point-in-time facts only (prices, volatility, margin); no returns, no performance, no market selection.
# Dollar volatility per contract = EWMA (alpha 1/61) of daily price changes x multiplier; reported as the median over
# 2024-11 to 2026-11 and the latest value. Margin: QC's futures margin model for one contract at the latest price.
from datetime import datetime
PAIRS = {"ES": "MES", "NQ": "MNQ", "RTY": "M2K", "NKD": None, "ZT": None, "ZF": None, "ZN": None, "ZB": None,
         "6E": "M6E", "6J": "MJY", "6B": "M6B", "6A": "M6A", "GC": "MGC", "SI": "SIL", "HG": None, "CL": "MCL",
         "NG": None, "ZW": None, "ZC": None, "ZS": None}
CLASS = {"ES": "equity", "NQ": "equity", "RTY": "equity", "NKD": "equity", "ZT": "rates", "ZF": "rates", "ZN": "rates",
         "ZB": "rates", "6E": "fx", "6J": "fx", "6B": "fx", "6A": "fx", "GC": "metals", "SI": "metals", "HG": "metals",
         "CL": "energy", "NG": "energy", "ZW": "ags", "ZC": "ags", "ZS": "ags"}
def spec(tk):
    f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                      data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
    h = qb.history(f.symbol, datetime(2024, 8, 1), datetime(2026, 11, 28), Resolution.DAILY)
    if h is None or len(h) == 0:
        return None
    s = h.reset_index().groupby("time")["close"].last().astype(float)
    m = float(qb.securities[f.symbol].symbol_properties.contract_multiplier)
    sd = np.sqrt((s.diff() ** 2).ewm(alpha=1 / 61, adjust=False).mean()) * m
    sd = sd.loc["2024-11-01":]
    mg = float("nan")
    try:
        sec = qb.securities[f.symbol]
        mg = float(sec.buying_power_model.get_initial_margin_requirement(InitialMarginParameters(sec, 1)).value)
    except Exception:
        pass
    return dict(tk=tk, mult=m, px=float(s.iloc[-1]), notional=float(s.iloc[-1]) * m, sd_med=float(sd.median()),
                sd_last=float(sd.iloc[-1]), margin=mg, n=len(s))
rows = []
for tk, mi in PAIRS.items():
    for t_ in [tk] + ([mi] if mi else []):
        try:
            r_ = spec(t_)
            if r_:
                r_["base"] = tk; r_["micro"] = t_ != tk; rows.append(r_)
        except Exception as ex:
            print("fail", t_, str(ex)[:80])
S = pd.DataFrame(rows)
print(S[["base", "tk", "micro", "mult", "notional", "sd_med", "sd_last", "margin", "n"]].round(0).to_string())
# Contracts needed at |F| = 1 under the harness sizing: daily $ risk per market = C x 0.10 / sqrt(252) x a_k x IDM,
# a_k = equal per class then per market (20 markets, 6 classes), IDM taken as 2.0 (typical value, cap 2.5).
ncls = pd.Series(CLASS).value_counts()
a = {k: 1.0 / (len(ncls) * ncls[CLASS[k]]) for k in CLASS}
out = []
for C in (50_000, 100_000, 250_000, 500_000, 1_000_000, 2_500_000, 10_000_000):
    for use_micro in (False, True):
        held, err = 0, []
        for b in PAIRS:
            cand = S[(S.base == b) & ((~S.micro) | use_micro)]
            if len(cand) == 0:
                continue
            target_risk = C * 0.10 / math.sqrt(252) * a[b] * 2.0
            best = None
            for _, r_ in cand.iterrows():
                n = target_risk / r_.sd_med; q = round(n)
                e = abs(q - n) / n if n > 0 else 1.0
                if best is None or e < best[0]:
                    best = (e, q, r_.tk)
            err.append(best[0]); held += best[1] >= 1
        out.append(dict(capital=C, micros=use_micro, markets_held=held, of=len(err),
                        median_rounding_err=float(np.median(err)), mean_rounding_err=float(np.mean(err))))
print(pd.DataFrame(out).round(2).to_string())
