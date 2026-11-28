import json
main=open('main_r1.py').read(); lib=open('wplib_r1.py').read()
a='5: ("RZ", "A years", "P "), 6: ("WR", "A years", "P ")}'
assert main.count(a)==1; main=main.replace(a,'5: ("RZ", "A years", "P "), 6: ("WR", "A years", "P "), 7: ("EF",)}')
main=main.replace('VERSION = "WuPhase CTA-RESEARCH R1 (measurement copy of frozen L3 + registered settings, 28 Nov 2026)"','VERSION = "WuPhase CTA-RESEARCH R2 (R1 + entry-formation measurement, 28 Nov 2026)"')
b='def l3_after(self, tk, c):\n    rz_after(self, tk, c)\n'
assert lib.count(b)==1; lib=lib.replace(b,b+'    if OUT == 7:\n        ef_update(self, tk, c)\n')
b2='def l3_report(self, st):\n    rz_report(self, st)\n'
assert lib.count(b2)==1; lib=lib.replace(b2,b2+'    if OUT == 7:\n        ef_report(self, st)\n')
lib+=open('eflib.py').read()
open('main_r2.py','w').write(main); open('wplib_r2.py','w').write(lib)
def ck(x):
    h=0
    for i,ch in enumerate(x): h=(h+ord(ch)*((i%97)+1))%1000000007
    return h
print(len(main),ck(main),len(lib),ck(lib))
