# EX-001 cell 15: what the extended-hours (overnight electronic) market offered right after the 19:00 decision,
# against the regular-session open actually used for the fill. Same 64 orders (ok from cell 14c).
# Uses extended market hours minute quote bars. For each order: first minute quote at or after submission (side price,
# spread in ticks, minutes of delay), quote 30 and 60 min later, and the regular-session open used by the fill.
ext = []
for i, r in ok.iterrows():
    e = dict(i=i)
    try:
        sym = Symbol(SecurityIdentifier.parse(EX[i][1]), r.tkr)
        tz = r.tz
        sub_local = r.subm.tz_convert(tz).tz_localize(None)
        dst_local = r.dstart.tz_convert(tz).tz_localize(None)
        mq = list(qb.history[QuoteBar](sym, sub_local - timedelta(minutes=5), dst_local + timedelta(minutes=5), Resolution.MINUTE,
                                       fill_forward=False, extended_market_hours=True))
        good = [m for m in mq if pd.Timestamp(m.time) >= sub_local and m.ask is not None and m.bid is not None
                and float(m.ask.open) > 0 and float(m.bid.open) > 0]
        e["n_ext"] = len(good)
        if good:
            f = good[0]
            sidepx = lambda m: float(m.ask.close if r.side > 0 else m.bid.close)
            e["d_first_min"] = (pd.Timestamp(f.time) - sub_local).total_seconds() / 60
            e["sp_first_t"] = (float(f.ask.close) - float(f.bid.close)) / r.tick
            e["px_first"] = sidepx(f)
            later = [m for m in good if (pd.Timestamp(m.time) - pd.Timestamp(f.time)).total_seconds() >= 3600]
            e["px_60"] = sidepx(later[0]) if later else float("nan")
            pre = [m for m in good if pd.Timestamp(m.time) < dst_local]
            e["sp_med_overnight_t"] = float(np.median([(float(m.ask.close) - float(m.bid.close)) / r.tick for m in pre])) if pre else float("nan")
            at = [m for m in good if pd.Timestamp(m.time) >= dst_local]
            e["sp_rth_open_t"] = (float(at[0].ask.open) - float(at[0].bid.open)) / r.tick if at else float("nan")
    except Exception as ex:
        e["err"] = str(ex)[:80]
    ext.append(e)
E = pd.DataFrame(ext).set_index("i")
X = ok.join(E)
X["drift_first_t"] = (X.dopen - X.px_first) * X.side / X.tick      # + = delay to the regular open cost money vs the first overnight quote
X["drift_60_t"] = (X.dopen - X.px_60) * X.side / X.tick
X["drift_first_bp"] = (X.dopen / X.px_first - 1) * X.side * 1e4
print("orders", len(X), "with overnight quotes", int((X.n_ext > 0).sum()), "errors", int(X.get("err").notna().sum()) if "err" in X else 0)
print("first overnight quote after decision: median delay %.0f min (max %.0f); spread median %.1f ticks (p90 %.1f)" %
      (X.d_first_min.median(), X.d_first_min.max(), X.sp_first_t.median(), X.sp_first_t.quantile(0.9)))
print("overnight median spread %.1f ticks; spread at regular open %.1f ticks" % (X.sp_med_overnight_t.median(), X.sp_rth_open_t.median()))
print("regular open minus first overnight quote, side-adjusted: median %.1f ticks, mean %.1f ticks, mean %.1f bp, sd %.1f bp, share adverse %.2f" %
      (X.drift_first_t.median(), X.drift_first_t.mean(), X.drift_first_bp.mean(), X.drift_first_bp.std(), (X.drift_first_t > 0).mean()))
g = X.groupby("cat")
print(pd.DataFrame(dict(n=g.size(), delay=g.d_first_min.median(), sp_first=g.sp_first_t.median(), drift_med_t=g.drift_first_t.median(),
                        drift_mean_bp=g.drift_first_bp.mean(), adverse=g.drift_first_t.apply(lambda x: (x > 0).mean()))).round(2).to_string())
print(X.groupby("tz").apply(lambda d: pd.Series(dict(n=len(d), sp=d.sp_first_t.median(), delay=d.d_first_min.median()))).round(1).to_string())
if "err" in X:
    print(X[X.err.notna()][["cat", "tkr", "err"]].head(5).to_string())
