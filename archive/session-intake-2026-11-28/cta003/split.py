import re,sys
s=open('l2.py').read()
MOVE=['_diag_report','_lc_report','_l2_report','_window_pnl']
lib_parts=[]
for name in MOVE:
    a=s.index('    def %s('%name)
    # end: next line starting with '    def ' or '    @staticmethod' or 'class ' after a
    m=re.compile(r'\n(    def |    @staticmethod|    # ---------- |class |    _[a-z0-9_]+ = _lib)').search(s,a+10)
    b=m.start()+1
    block=s[a:b]
    s=s[:a]+'    %s = _lib.%s\n\n'%(name,name.lstrip('_'))+s[b:]
    body='\n'.join(l[4:] if l.startswith('    ') else l for l in block.split('\n'))
    body=body.replace('def %s('%name,'def %s('%name.lstrip('_'),1)
    lib_parts.append(body)
# cfg
cfg_names=['POLICY','LVL','FLOOR','OUT','BASE_COHORT']
cfg_lines=[]
for n in cfg_names:
    m=re.search(r'^%s = .*$'%n,s,re.M)
    cfg_lines.append(m.group(0)); s=s[:m.start()]+'#CFG '+n+s[m.end():]
s=s.replace('#CFG POLICY','from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT\nimport wplib as _lib',1)
for n in cfg_names[1:]:
    s=s.replace('#CFG '+n+'\n','',1)
cfg='# WuPhase CTA-LIFE L2 run knobs (edited per run)\n'+'\n'.join(cfg_lines)+'\n'
hdr='''# WuPhase CTA-LIFE L2 report library (measurement output only, no trading effect)
import math
import traceback
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import numpy as np
from wpcfg import POLICY, LVL, FLOOR, OUT, BASE_COHORT

MARKETS = {"equity": ["ES", "NQ", "RTY", "NKD"], "rates": ["ZT", "ZF", "ZN", "ZB"], "fx": ["6E", "6J", "6B", "6A"],
           "metals": ["GC", "SI", "HG"], "energy": ["CL", "NG"], "ags": ["ZW", "ZC", "ZS"]}
GROUP_OF = {tk: g for g, L in MARKETS.items() for tk in L}
CAPITAL = 10_000_000
HALF1, HALF2 = range(2010, 2016), range(2016, 2023)


def tstat(xs):
    xs = [x for x in xs if x is not None and np.isfinite(x)]
    if len(xs) < 3:
        return float("nan"), float("nan"), len(xs)
    a = np.array(xs)
    sd = a.std(ddof=1)
    return float(a.mean()), float(a.mean() / (sd / math.sqrt(len(a)))) if sd > 0 else float("nan"), len(a)


'''
lib=hdr+'\n\n'.join(lib_parts)
open('main_l2.py','w').write(s); open('wplib.py','w').write(lib); open('wpcfg.py','w').write(cfg)
def ck(x):
    h=0
    for i,ch in enumerate(x): h=(h+ord(ch)*((i%97)+1))%1000000007
    return h
print(len(s),ck(s),len(lib),ck(lib),len(cfg),ck(cfg))
