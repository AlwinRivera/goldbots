import numpy as np, pandas as pd
fx=pd.read_pickle('fx_k0.pkl'); jp=fx['USDJPY']; jp=jp[jp.d>='2010-03-01'].copy(); jp['m']='JPY'
g=pd.read_csv('/home/claude/research/k0_gold_trades.csv',parse_dates=['day']); g=g[g.day>='2010-03-01'][['day','R']].rename(columns={'day':'d'}); g['m']='XAU'
allt=pd.concat([g,jp]).sort_values('d').reset_index(drop=True)
print('correlation of same-day R:', round(g.merge(jp,on='d').pipe(lambda x: np.corrcoef(x.R_x,x.R_y)[0,1]),3), '| trades/yr gold',round(len(g)/16.8),'jpy',round(len(jp)/16.8))
daily=allt.groupby('d').R.sum(); print('combined per-day t',round(daily.mean()/daily.std()*np.sqrt(len(daily)),2),' gold-only t',round(g.R.mean()/g.R.std()*np.sqrt(len(g)),2))
days=sorted(allt.d.unique()); byday={d:allt[allt.d==d].R.values for d in days}; dl=np.array(days); yrs=pd.DatetimeIndex(dl).year
def sim(i0,use_jpy,risk,maxD=900):
    bal=1.0; hw=1.0
    for k in range(i0,min(i0+maxD,len(dl))):
        d=dl[k]; rs=allt[(allt.d==d)&((allt.m=='XAU')|use_jpy)].R.values if False else [r for r,mm in zip(byday[d],allt[allt.d==d].m) if use_jpy or mm=='XAU']
        if not len(rs): continue
        pnl=sum(bal*risk/100*r for r in rs)
        if pnl<0 and -pnl/bal>0.03: return 'fail',k-i0
        bal+=pnl; hw=max(hw,bal)
        if bal<=hw-0.10: return 'fail',k-i0
        if bal>=1.10: return 'pass',k-i0
    return 'time',maxD
for lab,lo,hi in [('2010-17',2010,2017),('2018-26',2018,2026)]:
    idx=[i for i in range(0,len(dl)-400,7) if lo<=yrs[i]<=hi]
    for use,risk in [(False,2.0),(True,1.4),(True,1.5)]:
        res=[sim(i,use,risk) for i in idx]; p=np.mean([a=='pass' for a,_ in res]); tm=np.median([b for a,b in res if a=='pass'])
        print(f'{lab} {"gold+USDJPY" if use else "gold only  "} risk {risk}%: pass {p:.0%} median {tm:.0f} trading days (~{tm/21:.1f} mo)')
