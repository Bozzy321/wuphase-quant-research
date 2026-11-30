# SB-004 data availability on QuantConnect (research node): micro / small contracts and earliest futures history.
# Data check only: first and last daily bar, bar count, multiplier, tick. No returns are computed.
buf6 = io.StringIO()
CAND = ["MES", "MNQ", "M2K", "MYM", "MGC", "SIL", "MHG", "MCL", "QG", "QM", "M6E", "M6A", "M6B", "MJY", "MSF", "MCD", "MIR",
        "10Y", "2YY", "5YY", "30Y", "MTN", "MWN", "XC", "XW", "XK", "YC", "YW", "YK", "MNK", "NIY", "NKD", "MBT", "MET",
        "ES", "CL", "GC", "ZN", "6E", "ZC"]
with contextlib.redirect_stdout(buf6):
    for tk in CAND:
        try:
            f = qb.add_future(tk, Resolution.DAILY, data_normalization_mode=DataNormalizationMode.BACKWARDS_PANAMA_CANAL,
                              data_mapping_mode=DataMappingMode.LAST_TRADING_DAY, contract_depth_offset=0)
            sp = qb.securities[f.symbol].symbol_properties
            h = qb.history(f.symbol, datetime(1995, 1, 1), datetime(2026, 11, 28), Resolution.DAILY)
            if h is None or len(h) == 0:
                print(f"{tk:4s} added; NO DATA; mult {sp.contract_multiplier:g} tick {sp.minimum_price_variation:g} {sp.description[:40]}")
                continue
            t = pd.to_datetime(h.reset_index()["time"])
            print(f"{tk:4s} {t.min():%Y-%m-%d}..{t.max():%Y-%m-%d} bars {t.dt.normalize().nunique():5d} mult {sp.contract_multiplier:g} "
                  f"tick {sp.minimum_price_variation:g} {sp.description[:40]}")
        except Exception as ex:
            print(f"{tk:4s} ERROR {str(ex)[:90]}")
print(buf6.getvalue())
