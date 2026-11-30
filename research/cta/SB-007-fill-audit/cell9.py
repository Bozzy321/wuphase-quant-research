# SB-007 cell 9: test the hypothesis that each fill is the open of the next daily bar (quote side) plus the model slippage.
# For every sampled fill: fill-date bar (trade and quote fields), compare with open, askopen/bidopen, and the trade range.
res9 = []
for sid, tkr, lf, fp, sl in CHK:
    try:
        sym = Symbol(SecurityIdentifier.parse(sid), tkr)
        t = pd.Timestamp(lf).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
        h = qb.history(sym, t - timedelta(days=8), t + timedelta(days=1), Resolution.DAILY)
        h = h.reset_index()
        h["et"] = pd.to_datetime(h["time"])
        on = h[h["et"].dt.date == t.date()]
        if len(on) == 0:
            continue
        b = on.iloc[-1]
        g = lambda k: float(b[k]) if k in b.index and b[k] == b[k] else float("nan")
        res9.append(dict(tkr=tkr, y=t.year, fp=fp, o=g("open"), lo=g("low"), hi=g("high"), ao=g("askopen"), bo=g("bidopen"),
                         alo=g("asklow"), ahi=g("askhigh"), blo=g("bidlow"), bhi=g("bidhigh")))
    except Exception as ex:
        pass
R9 = pd.DataFrame(res9)
R9["root"] = R9.tkr.str.extract(r"^(\d?[A-Z]+?)\d")[0]
R9["d_open"] = (R9.fp / R9.o - 1).abs()
R9["d_qopen"] = np.minimum((R9.fp / R9.ao - 1).abs(), (R9.fp / R9.bo - 1).abs())
R9["in_trade"] = (R9.fp >= R9.lo - 1e-9) & (R9.fp <= R9.hi + 1e-9)
R9["in_quote"] = (R9.fp >= np.fmin(R9.blo, R9.alo) - 1e-9) & (R9.fp <= np.fmax(R9.ahi, R9.bhi) + 1e-9)
print("n", len(R9), "quote fields present", int(R9.ao.notna().sum()))
print("median |fill/open-1| %.4f%%, |fill/quote open-1| %.4f%%" % (R9.d_open.median() * 100, R9.d_qopen.median() * 100))
print("share within 0.1%% of trade open %.2f, of quote open %.2f" % ((R9.d_open < 0.001).mean(), (R9.d_qopen < 0.001).mean()))
print("inside trade range %.2f, inside quote range %.2f" % (R9.in_trade.mean(), R9.in_quote.mean()))
print("outside quote range by year:", R9[~R9.in_quote].groupby("y").size().to_dict())
print("outside quote range by market:", R9[~R9.in_quote].groupby("root").size().sort_values(ascending=False).head(12).to_dict())
print(R9[~R9.in_quote][["tkr", "y", "fp", "ao", "bo", "alo", "ahi", "lo", "hi"]].head(8).to_string())
