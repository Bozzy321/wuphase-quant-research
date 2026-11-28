import json
main=open('main_l3.py').read(); lib=open('wplib3.py').read(); cfg=open('wpcfg3.py').read()
mp=[]
def rep(a,b,n=1):
    global main
    assert main.count(a)==n,(a[:70],main.count(a)); mp.append([a,b]); main=main.replace(a,b)
rep('VERSION = "WuPhase CTA-LIFE L3 (entry x management, rebalancing, 28 Nov 2026)"','VERSION = "WuPhase CTA-RESEARCH R1 (measurement copy of frozen L3 + registered settings, 28 Nov 2026)"')
rep('from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL\n','from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL, REBAL_DOW, GUARD, COST_MULT, ROLL_MULT\n')
rep('''        self.rebal_day = wk_ != getattr(self, "lastwk", None)
        self.lastwk = wk_
''','''        if REBAL_DOW is None:
            self.rebal_day = wk_ != getattr(self, "lastwk", None)
        else:
            self.rebal_day = today.weekday() >= REBAL_DOW and getattr(self, "lastreb", None) != wk_
            self.lastreb = wk_ if self.rebal_day else getattr(self, "lastreb", None)
        self.lastwk = wk_
''')
rep('''            C = self._corr(keys, COV_N)
''','''            C = self._corr(keys, COV_N)
            self.rzC = (keys, C)
''')
rep('''                self.capq[k] = cap if pxn > 0 else 1e18
''','''                self.capq[k] = cap if pxn > 0 else 1e18
                _lib.rz_tgt(self, k, F, v, idm, tpv, a[k], self.pfe[k] / (a[k] * kk), n)
''')
rep('''        # 3. orders in the target contract
''','''        _lib.rz_guard(self, tgt)
        # 3. orders in the target contract
''')
rep('''                self.cnt["W_skip_contracts"] += abs(want - cur)
''','''                self.cnt["W_skip_contracts"] += abs(want - cur)
                _lib.rz_gap(self, tk, cur, want)
''')
rep('''                o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")''','''                _lib.rz_order(self, tk, cur, want)
                o = self.market_order(sym, want - cur, tag=f"{VARIANT} {tk}")''')
rep('''4: ("P ", "A years", "A class", "L3")}''','''4: ("P ", "A years", "A class", "L3"), 5: ("RZ", "A years", "P "), 6: ("WR", "A years", "P ")}''')
rep('''            return float(asset.symbol_properties.minimum_price_variation)
        except Exception:
            return 0.0''','''            m_ = ROLL_MULT if "roll" in str(getattr(order, "tag", "") or "") else COST_MULT
            return float(asset.symbol_properties.minimum_price_variation) * m_
        except Exception:
            return 0.0''')
cfg2=cfg+'''REBAL_DOW = None                # None: first decision of each ISO week (frozen); 1..4 = first decision on/after Tue..Fri (robustness only)
GUARD = False                   # True: weekly + ex-ante risk guard (CTA-WEEKLY-RISK-001 W2)
COST_MULT = 1.0                 # slippage ticks multiple on trades (CTA-COST-STRESS-001)
ROLL_MULT = 1.0                 # slippage ticks multiple on roll legs (CTA-COST-STRESS-001)
'''
lib=lib.replace('from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL','from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT, ENTRY, QTH, REBAL, REBAL_DOW, GUARD, COST_MULT, ROLL_MULT')
lib=lib.replace('''def l3_after(self, tk, c):
    try:
        self.l3last[tk] = c
''','''def l3_after(self, tk, c):
    rz_after(self, tk, c)
    try:
        self.l3last[tk] = c
''')
lib=lib.replace('def l3_report(self, st):\n    try:','def l3_report(self, st):\n    rz_report(self, st)\n    try:',1)
assert 'rz_report(self, st)' in lib
lib+=open('rzlib.py').read()
open('main_r1.py','w').write(main); open('wplib_r1.py','w').write(lib); open('wpcfg_r1.py','w').write(cfg2)
json.dump(mp,open('edits_main_r1.json','w'))
def ck(x):
    h=0
    for i,ch in enumerate(x): h=(h+ord(ch)*((i%97)+1))%1000000007
    return h
print('main',len(main),ck(main),'lib',len(lib),ck(lib),'cfg',len(cfg2),ck(cfg2))
