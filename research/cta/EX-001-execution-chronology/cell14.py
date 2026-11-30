# EX-001 cell 14: execution chronology on a bounded sample of BD2 (Stage B A2-D run) orders.
# EX rows: [category, security id, ticker, submitted UTC, last fill UTC, filled qty, fill price, sub bid, sub ask, sub last, tag]
# For each order: (1) the daily quote bar whose close stamp equals the fill stamp: its START and END in UTC and its
# side-relevant open; (2) minute quote bars around the order: the first executable quote at or after submission;
# (3) where the fill price sits against both. All times converted to UTC from the exchange time zone given by QC.
import collections
from datetime import timedelta
import pytz
UTC = pytz.utc
def to_utc(dt, tz):
    d = pd.Timestamp(dt)
    if d.tzinfo is None:
        d = d.tz_localize(tz)
    return d.tz_convert("UTC")
rows = []
mhdb = MarketHoursDatabase.from_data_folder()
for cat, sid, tkr, ts, lf, fq, fp, sb, sa, sl, tag in EX:
    r = dict(cat=cat, tkr=tkr, subm=pd.Timestamp(ts).tz_convert("UTC") if pd.Timestamp(ts).tzinfo else pd.Timestamp(ts).tz_localize("UTC"),
             fill=pd.Timestamp(lf).tz_localize("UTC") if pd.Timestamp(lf).tzinfo is None else pd.Timestamp(lf).tz_convert("UTC"),
             q=fq, fp=fp, side=1 if fq > 0 else -1)
    try:
        sym = Symbol(SecurityIdentifier.parse(sid), tkr)
        eh = mhdb.get_entry(sym.id.market, sym, SecurityType.FUTURE)
        tz = str(eh.exchange_hours.time_zone)
        r["tz"] = tz
        sec = qb.add_future_contract(sym, Resolution.MINUTE)
        tick = float(sec.symbol_properties.minimum_price_variation); r["tick"] = tick
        fill_local = r["fill"].tz_convert(tz).tz_localize(None)
        sub_local = r["subm"].tz_convert(tz).tz_localize(None)
        dq = list(qb.history[QuoteBar](sym, sub_local - timedelta(days=6), fill_local + timedelta(days=1), Resolution.DAILY))
        bar = None
        for b in dq:
            if abs((pd.Timestamp(b.end_time) - fill_local).total_seconds()) < 60:
                bar = b
        if bar is None:
            r["err"] = "no daily bar ending at fill"; rows.append(r); continue
        r["dstart"] = to_utc(bar.time, tz); r["dend"] = to_utc(bar.end_time, tz)
        bo = bar.ask.open if r["side"] > 0 else bar.bid.open
        r["dopen"] = float(bo)
        prev = [b for b in dq if pd.Timestamp(b.end_time) <= sub_local]
        r["info_end"] = to_utc(prev[-1].end_time, tz) if prev else None
        mq = list(qb.history[QuoteBar](sym, min(sub_local, pd.Timestamp(bar.time)) - timedelta(hours=2), fill_local, Resolution.MINUTE))
        first_after = next((m for m in mq if pd.Timestamp(m.time) >= sub_local and (m.ask if r["side"] > 0 else m.bid) is not None
                            and float((m.ask if r["side"] > 0 else m.bid).open) > 0), None)
        at_open = next((m for m in mq if pd.Timestamp(m.time) >= pd.Timestamp(bar.time)), None)
        if first_after is not None:
            q_ = first_after.ask if r["side"] > 0 else first_after.bid
            r["first_after_t"] = to_utc(first_after.time, tz); r["first_after_px"] = float(q_.open)
        if at_open is not None:
            q_ = at_open.ask if r["side"] > 0 else at_open.bid
            r["min_at_dstart_t"] = to_utc(at_open.time, tz); r["min_at_dstart_px"] = float(q_.open) if q_ is not None else float("nan")
        r["n_min"] = len(mq)
    except Exception as ex:
        r["err"] = str(ex)[:80]
    rows.append(r)
EXR = pd.DataFrame(rows)
ok = EXR[EXR.get("dstart").notna()] if "dstart" in EXR else EXR.iloc[0:0]
ok = ok.copy()
ok["start_before_sub"] = ok.dstart < ok.subm
ok["lead_min"] = (ok.subm - ok.dstart).dt.total_seconds() / 60
ok["fill_vs_dopen_t"] = (ok.fp - ok.dopen) * ok.side / ok.tick
ok["fill_vs_first_after_t"] = (ok.fp - ok.first_after_px) * ok.side / ok.tick
ok["dopen_vs_first_after_t"] = (ok.dopen - ok.first_after_px) * ok.side / ok.tick
ok["first_after_delay_min"] = (ok.first_after_t - ok.subm).dt.total_seconds() / 60
print("orders", len(EXR), "with daily bar", len(ok), "errors", int(EXR.get("err").notna().sum()) if "err" in EXR else 0)
print("exchange tz:", ok.tz.value_counts().to_dict())
print("daily bar starts BEFORE submission: %d of %d; median lead %.0f min" % (ok.start_before_sub.sum(), len(ok), ok.lead_min.median()))
print("info: last daily bar ended before submission in all rows:", bool((ok.info_end < ok.subm).all()))
print("fill minus daily open (ticks, adverse +): median %.2f" % ok.fill_vs_dopen_t.median())
print("fill minus first post-submission quote (ticks, adverse +): median %.2f mean %.1f" % (ok.fill_vs_first_after_t.median(), ok.fill_vs_first_after_t.mean()))
print("first post-submission quote delay (min): median %.0f, max %.0f" % (ok.first_after_delay_min.median(), ok.first_after_delay_min.max()))
g = ok.groupby("cat")
print(pd.DataFrame(dict(n=g.size(), before=g.start_before_sub.sum(), lead_med=g.lead_min.median(),
                        f_vs_open=g.fill_vs_dopen_t.median(), f_vs_after=g.fill_vs_first_after_t.median(),
                        open_vs_after_abs=g.dopen_vs_first_after_t.apply(lambda x: x.abs().median()),
                        delay_med=g.first_after_delay_min.median())).round(2).to_string())
print(ok[["cat", "tkr", "subm", "dstart", "dend", "fill", "fill_vs_dopen_t", "fill_vs_first_after_t", "first_after_delay_min"]].head(12).to_string())
if "err" in EXR:
    print(EXR[EXR.err.notna()][["cat", "tkr", "err"]].head(6).to_string())
