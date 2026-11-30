# Builds shadow harness v2.1 / v3.1 (reporting-only order record, SCORING-amendment-2) from the frozen v2 / v3 files
# by exact string replacements. Each old string must occur exactly once. Writes the replacement spec as JSON so the
# same replacements can be applied in the browser to the QC copies, then checksummed against the files written here.
import json, os, sys
D = os.path.dirname(os.path.abspath(__file__))

def ck(s):
    h = 0
    for i, c in enumerate(s):
        h = (h + ord(c) * ((i % 97) + 1)) % 1000000007
    return h

HOOK_RESET = ("        tnp = np.datetime64(today)\n",
              "        tnp = np.datetime64(today)\n        self.sho = {}   # SHADOW v2.1 order record (reporting only)\n")
HOOK_ROLL = ('                    self._tagk(o2, tgt_sym[tk], "roll")\n',
             '                    self._tagk(o2, tgt_sym[tk], "roll")\n'
             '                    _lib.sho(self, tk, -q, hs, "R")\n                    _lib.sho(self, tk, q, tgt_sym[tk], "R")\n')
HOOK_FLAT = ('self._tagk(self.market_order(hs, -q, tag=f"forced flat {tk}"), hs, "forced")\n',
             'self._tagk(self.market_order(hs, -q, tag=f"forced flat {tk}"), hs, "forced")\n'
             '                            _lib.sho(self, tk, -q, hs, "X")\n')
ORD = '                o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")\n'
HOOK_ORD_V2 = (ORD, ORD + '                _lib.sho(self, tk, want - cur, sym, _lib.sho_k(self, tk, cur, want, 0))\n')
HOOK_ORD_V3 = (ORD, ORD + '                _lib.sho(self, tk, want - cur, sym, _lib.sho_k(self, tk, cur, want, SF_RISKX if (SF_HOLD == "MONTHLY" and not self.mday) else 0))\n')
HDR_V2 = ("# =============================================================================================================\n# WUPHASE CTA-BASE-002 V1",
          "# WuPhase shadow harness v2.1 (2026-11-30): v2 (main ck 212992778) plus a reporting-only order record (SH o lines).\n"
          "# =============================================================================================================\n# WUPHASE CTA-BASE-002 V1")
HDR_V3 = ("# WuPhase shadow harness v3 (2026-11-30):",
          "# WuPhase shadow harness v3.1 (2026-11-30): v3 (main ck 176875752) plus a reporting-only order record (SH o lines).\n"
          "# WuPhase shadow harness v3 (2026-11-30):")
LIB_OLD = '    except Exception:\n        st("SH error", traceback.format_exc()[-400:])\n'
LIB_NEW = '''        O = getattr(self, "sho", {})
        nm = 0
        for tk in self.F:
            L = O.get(tk, [])
            hs = self.held.get(tk)
            v = "; ".join(f"ord {q:+.0f} {s} {'D' if k == 'D' else 'M'} {k}" for q, s, k in L) if L else f"ord 0 {hs.value if hs is not None else '-'} - -"
            nm += sum(1 for x in L if x[2] != "D")
            for i in range(0, len(v), 190):
                st(f"SH o {tk}" + ("" if i == 0 else f" .{i // 190}"), v[i:i + 190])
        st("SH orders", f"decision {t:%Y-%m-%d %H:%M}; orders {sum(len(x) for x in O.values())}; mandatory {nm}; M mandatory, D discretionary; "
           f"kind R roll, X forced flat unpriced, F policy exit, C notional cap, O overshoot, D discretionary")
    except Exception:
        st("SH error", traceback.format_exc()[-400:])


def sho(self, tk, q, sym, k):   # SHADOW v2.1 order record: quantity submitted, contract, kind (reporting only)
    try:
        self.sho.setdefault(tk, []).append((float(q), sym.value, k))
    except Exception:
        pass


def sho_k(self, tk, cur, want, hold):   # kind of a target order (reporting only): F, C, O mandatory; D discretionary
    try:
        if tk in self.force:
            return "F"
        if abs(cur) > self.capq.get(tk, 1e18) and abs(want) < abs(cur):
            return "C"
        if hold and cur != 0 and want != 0 and np.sign(want) == np.sign(cur) and abs(cur) > hold * abs(want):
            return "O"
        return "D"
    except Exception:
        return "?"
'''
LIB_HDR = ("import math\n", "# shadow wplib v2.1 (2026-11-30): wplib ck 181956176 plus the reporting-only order record (sh_report SH o lines, sho, sho_k).\nimport math\n")

SPEC = {
    "main_v21": [HDR_V2, HOOK_RESET, HOOK_ROLL, HOOK_FLAT, HOOK_ORD_V2],
    "main_v31": [HDR_V3, HOOK_RESET, HOOK_ROLL, HOOK_FLAT, HOOK_ORD_V3],
    "wplib_v21": [LIB_HDR, LIB_OLD and (LIB_OLD, LIB_NEW)],
}

def apply(src, reps):
    for old, new in reps:
        n = src.count(old)
        if n != 1:
            sys.exit(f"replacement target occurs {n} times: {old[:60]!r}")
        src = src.replace(old, new)
    return src

if __name__ == "__main__":
    srcs = {"main_v21": "main_sh.py", "main_v31": "main_sh3.py", "wplib_v21": "wplib_sh.py"}
    outs = {"main_v21": "main_sh21.py", "main_v31": "main_sh31.py", "wplib_v21": "wplib_sh21.py"}
    res = {}
    for k in SPEC:
        s0 = open(os.path.join(D, srcs[k]), encoding="utf-8").read()
        s1 = apply(s0, SPEC[k])
        open(os.path.join(D, outs[k]), "w", encoding="utf-8").write(s1)
        res[k] = dict(src=srcs[k], src_ck=ck(s0), out=outs[k], out_ck=ck(s1), out_len=len(s1), reps=SPEC[k])
        print(k, srcs[k], ck(s0), "->", outs[k], ck(s1), len(s1))
    json.dump(res, open(os.path.join(D, "v21_spec.json"), "w"), indent=1)
