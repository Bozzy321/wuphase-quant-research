# SB-007 fill audit (cell 8): are BD2 fills inside the traded contract's own daily bar on the fill date?
# CHK rows: [security id, ticker, last fill time UTC, fill price, submission last price]
# Sample: all 232 fills deviating > 2% from the submission mid, plus a fixed-stride sample of ordinary fills.
import json, collections
from datetime import timedelta
res = []
for sid, tkr, lf, fp, sl in CHK:
    try:
        sym = Symbol(SecurityIdentifier.parse(sid), tkr)
        t = pd.Timestamp(lf).tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
        h = qb.history(sym, t - timedelta(days=8), t + timedelta(days=1), Resolution.DAILY)
        if h is None or len(h) == 0:
            res.append((tkr, lf, "nohist", None)); continue
        h = h.reset_index()
        tcol = "time" if "time" in h.columns else h.columns[-1]
        h["et"] = pd.to_datetime(h[tcol])
        on = h[h["et"].dt.date == t.date()]
        pr = h[h["et"].dt.date < t.date()]
        if len(on) == 0:
            res.append((tkr, lf, "nobar", None)); continue
        b = on.iloc[-1]
        lo, hi, cl = float(b["low"]), float(b["high"]), float(b["close"])
        pc = float(pr.iloc[-1]["close"]) if len(pr) else float("nan")
        inside = lo - 1e-9 <= fp <= hi + 1e-9
        res.append((tkr, lf, "in" if inside else "OUT", dict(fp=fp, lo=lo, hi=hi, cl=cl, pc=pc, sl=sl,
                    d_cl=(fp - cl) / cl, d_pc=(fp - pc) / pc if pc == pc else None)))
    except Exception as ex:
        res.append((tkr, lf, "err " + str(ex)[:60], None))
c = collections.Counter(r[2] if not r[2].startswith("err") else "err" for r in res)
print("status", dict(c))
ok = [r for r in res if r[3]]
dcl = np.array([abs(r[3]["d_cl"]) for r in ok]); dpc = np.array([abs(r[3]["d_pc"]) for r in ok if r[3]["d_pc"] is not None])
print("median |fill-close(fill day)| %.4f%%  |fill-prev close| %.4f%%" % (np.median(dcl) * 100, np.median(dpc) * 100))
print("share fill within 0.1%% of fill-day close %.2f, of prev close %.2f" % ((dcl < 0.001).mean(), (dpc < 0.001).mean()))
for r in [r for r in res if r[2] == "OUT"][:12]:
    print("OUT", r[0], r[1][:10], {k: round(v, 5) if isinstance(v, float) else v for k, v in r[3].items()})
for r in [r for r in res if r[2].startswith("err") or r[2] in ("nohist", "nobar")][:5]:
    print(r[:3])
