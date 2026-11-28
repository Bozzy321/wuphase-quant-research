import sys, datetime as dt, random
sys.path.insert(0, '.')
import AlgorithmImports as AI
src = open('../v11/main.py').read()
g = {}
exec(compile(src, 'main', 'exec'), g)
A = g['Uni002Pilot'](); A.initialize()
class SR:
    def __init__(s, st="ST00000001", ex="NYS", dd=None, why=None):
        s.security_type, s.is_primary_share, s.is_depositary_receipt, s.is_etf, s.exchange_id = st, True, False, False, ex
        s.delisting_date, s.delisting_reason = dd, why
class F:
    pass
rng = random.Random(1)
names = []
for k in range(400):
    hf = k < 300
    names.append(dict(sid=f"S{k} X", tk=f"T{k}", hf=hf, p=20+k%50, sf=1.0, pf=1.0, sh=1e7, ex="NYS" if k%10 else "OTC"))
names[0]['tk']='NVDA'; names[1]['tk']='FB'; names[2]['tk']='DEAD1'; names[3]['tk']='XLNX'
names.append(dict(sid="SPYETF X", tk="SPY", hf=False, p=400, sf=1.0, pf=1.0, sh=1, ex=""))
d = dt.date(2021,1,4); i = 0
etf_cb = [u[2] for u in A.unis if isinstance(u, tuple) and u[1]=="SPY"][0]
while d <= dt.date(2021,4,30):
    if d.weekday() < 5:
        A.time = dt.datetime(d.year, d.month, d.day)
        fl = []
        for n in names:
            if n['tk']=='DEAD1' and d > dt.date(2021,3,1): continue
            if n['sid']=="S50 X" and dt.date(2021,2,1)<=d<=dt.date(2021,2,3): continue
            if n['tk']=='NVDA' and d == dt.date(2021,2,10): n['sf']*=4; n['p']/=4; n['sh']*=4
            if n['tk']=='FB' and d == dt.date(2021,3,10): n['tk']='META'
            n['p'] *= (1+rng.gauss(0,0.01)) if n['sid']!="S7 X" else 1.0
            f = F(); f.symbol = AI._Sym(n['sid'], n['tk']); f.price = round(n['p'],2); f.volume = 1e5 if n['sid']!="S7 X" else 0
            f.dollar_volume = f.price*f.volume; f.has_fundamental_data = n['hf']; f.price_factor = n['pf']*n['sf']; f.split_factor = n['sf']
            f.market_cap = f.price*n['sh'] if n['hf'] else 0; f.adjusted_price = f.price*f.price_factor
            f.security_reference = SR(ex=n['ex'], dd=dt.datetime(2021,3,2) if n['tk']=='DEAD1' else dt.datetime(1,1,1), why="Acquired" if n['tk']=='DEAD1' else None) if n['hf'] else None
            class AC: morningstar_sector_code=311; morningstar_industry_group_code=31101
            f.asset_classification = AC()
            class CR: pass
            cr = CR(); cr.company_id = n['sid'] if n['hf'] else None; f.company_reference = cr
            fl.append(f)
        if i % 3 == 0:
            class C: pass
            cs = []
            for n in names[300:320]:
                c = C(); c.symbol = AI._Sym(n['sid'], n['tk']); cs.append(c)
            etf_cb(cs)
        A._select(fl); A.on_data(None); i += 1
    d += dt.timedelta(days=1)
A.on_end_of_algorithm()
print("\n".join(A.logs))
