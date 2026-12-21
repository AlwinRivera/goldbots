exec(open('r13.py').read().split('# sanity')[0])
import numpy as np, pandas as pd
fx=pd.read_pickle('fx_k0.pkl'); parts=[fx['USDJPY'].assign(m='USDJPY')]
for s in ['EURJPY','GBPJPY']:
    df=hst(f'/mnt/user-data/uploads/XMGlobal-Real 29/{s}240.hst'); df=df[df.t>='2009-01-01']; parts.append(k0(df,0.01).assign(m=s))
allt=pd.concat(parts); allt=allt[allt.d>='2010-01-01'].sort_values('d')
# one trade at a time per day: keep first market per day (approximation of the guard)
day=allt.groupby('d').head(1).reset_index(drop=True)
R=day.R.values; per_wk=len(R)/((day.d.max()-day.d.min()).days/7)
print(f'trades/week (one at a time): {per_wk:.1f}, avgR {R.mean():+.3f}')
rng=np.random.default_rng(7); PIP_RISK_MIN=0.62  # min lot risk for ~100 pip stop, dollars
def sim(riskpct, weeks, N=20000, start=5.21):
    hits=0; busts=0; ends=[]
    for _ in range(N):
        i=rng.integers(0,len(R)-400); eq=start
        for w in range(weeks):
            eq+=5
            for _ in range(rng.poisson(per_wk)):
                risk=max(eq*riskpct, PIP_RISK_MIN*rng.uniform(0.6,1.6))  # min-lot floor
                risk=min(risk,eq)
                eq=max(0,eq+risk*R[i]); i+=1
            if eq>=100: hits+=1; break
        ends.append(eq)
    return hits/N, np.median(ends)
print('risk/trade | reach $100 by wk 8 | wk 12 | wk 17 | wk 20 | median balance wk17')
for rp in [0.02,0.05,0.10,0.20]:
    r8,_=sim(rp,8); r12,_=sim(rp,12); r17,m17=sim(rp,17); r20,_=sim(rp,20)
    print(f'   {rp:4.0%}    |      {r8:4.0%}          | {r12:4.0%} | {r17:4.0%} | {r20:4.0%} | ${m17:.0f}')
print('deposits only: $', 5.21+5*17, 'at wk17;  $', 5.21+5*19, 'at wk19')
