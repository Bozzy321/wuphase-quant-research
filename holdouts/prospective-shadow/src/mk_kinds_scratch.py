# Scratch only (order-kind checks, 2026-11-30): builds wplib_kinds.py = shadow wplib v2.1 (ck 188404346) plus a
# discovery log of every mandatory non-roll order (kinds X, F, C, O) with its date, market and quantity, reported as
# "SH kinds" lines. Used ONLY in scratch projects to find dates; the verification runs use the exact v2.1/v3.1 files.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))

def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h

REPS = [
    ("        self.sho.setdefault(tk, []).append((float(q), sym.value, k))\n",
     "        self.sho.setdefault(tk, []).append((float(q), sym.value, k))\n"
     "        if k not in (\"D\", \"R\"):\n"
     "            if not hasattr(self, \"shk_log\"):\n                self.shk_log = []\n"
     "            self.shk_log.append(f\"{self.time:%Y-%m-%d} {tk} {k} {q:+.0f}\")\n"),
    ("    except Exception:\n        st(\"SH error\", traceback.format_exc()[-400:])\n",
     "        KL = getattr(self, \"shk_log\", [])\n"
     "        for kd in \"XFCO\":\n"
     "            L = [x for x in KL if x.split()[2] == kd]\n"
     "            v = f\"n {len(L)}: \" + \", \".join(L[:12])\n"
     "            st(f\"SH kinds {kd}\", v[:190])\n"
     "    except Exception:\n        st(\"SH error\", traceback.format_exc()[-400:])\n"),
]

if __name__ == "__main__":
    s0 = open(os.path.join(D, "wplib_sh21.py"), encoding="utf-8").read()
    s1 = s0
    for o, n in REPS:
        if s1.count(o) != 1:
            sys.exit("target count " + str(s1.count(o)))
        s1 = s1.replace(o, n)
    open("/tmp/wplib_kinds.py", "w").write(s1)
    json.dump(dict(src_ck=ck(s0), out_ck=ck(s1), reps=REPS), open(os.path.join(D, "kinds_spec.json"), "w"), indent=1)
    print(ck(s0), "->", ck(s1), len(s1))
