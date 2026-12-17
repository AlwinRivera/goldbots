import pandas as pd,numpy as np
d=pd.read_csv('k0_gold_trades.csv',parse_dates=['day']).sort_values('day')
d['rel']=d.stop/d.stop.rolling(20,min_periods=10).median().shift(1)
d=d.dropna()
rng=np.random.default_rng(2); MED=75.0; COST=0.035
def sim(filt,riskf,dep,weeks=8,start=6.58,N=20000,minlot=0.1):
    sub=d[d.rel<=filt]; R=sub.R.values; rel=sub.rel.values; rate=len(sub)/22/52
    hit=0; busts=0; fin=[]
    for _ in range(N):
        eq=start
        for w in range(weeks):
            eq+=dep
            for _ in range(rng.poisson(rate)):
                i=rng.integers(len(R)); stop=rel[i]*MED*rng.uniform(0.8,1.25)
                oz=max(minlot, round(riskf*eq/stop,2))
                if minlot*stop>0.35*eq: continue
                eq+=oz*stop*(R[i]-COST)
            if eq>=100: hit+=1; break
        fin.append(eq)
    return hit/N, np.median(fin)
print('reach $100 within 8 weeks (start $6.58)')
for filt in [0.8,1.0,9]:
  for rf in [0.1,0.2,0.3]:
    for dep in [5,10]:
      p,m=sim(filt,rf,dep); print(f'filter<={filt:>3} risk {rf:.0%} dep ${dep}/wk: P={p:.0%} median end ${m:.0f}')
