"""Decode a shadow record (chunks from runner.js __SH.chunk) and save it append-only.

usage: python3 save_record.py <record_date YYYY-MM-DD> < chunks.txt
The record date is the session's Sydney date. An existing record is never overwritten: the script refuses and exits 2.
"""
import json
import os
import sys

date = sys.argv[1]
raw = sys.stdin.read().replace("\n", "")
txt = raw.replace("~", "=").replace("¦", "&")
rec = json.loads(txt)
rec["record_date_sydney"] = date
sh = rec.get("SH", {})
if rec.get("status") != "Completed." and not str(rec.get("status", "")).startswith("Completed"):
    print("WARNING backtest status", rec.get("status"), rec.get("error"))
if "SH portfolio" not in sh:
    print("WARNING no SH portfolio line; keys", list(sh)[:5])
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "records", date)
os.makedirs(d, exist_ok=True)
p = os.path.join(d, f"{rec['strategy']}.json")
if os.path.exists(p):
    print("REFUSED: record exists", p)
    sys.exit(2)
with open(p, "x") as f:
    json.dump(rec, f, indent=1, sort_keys=True)
print("saved", p, "data:", sh.get("SH portfolio", "")[:120])
