import pandas as pd, numpy as np
D=pd.concat([pd.read_csv(f'/tmp/r37_{p}.txt',sep=' ',names='p d S broken r c'.split()) for p in ('EURJPY','GBPJPY','AUDJPY')]); D['y']=pd.to_datetime(D.d*86400,unit='s').dt.year
def rep(n,x):
    if len(x)<50: return print(n,len(x))
    g=x.groupby('d').r.mean(); t=g.mean()/g.std()*len(g)**.5; print(f'{n:34s} n {len(x):6d} net {x.r.mean():+.3f}R day-t {t:+.1f}')
new=D[D.y>=2012]; old=D[D.y<2012]
for S in sorted(D.S.unique()):
    a=new[new.S==S]; rep(f'{(S+6)%24:02d}:00 PHT 2012-26 all',a); rep('      already broken',a[a.broken==1]); rep('      still inside yesterday',a[a.broken==0])
M=[10,14,18]
for nm,x in (('POOLED broken 2012-26',new),('  2012-18',new[new.y<=2018]),('  2019-26',new[new.y>=2019]),('  2000-11 validation',old)): rep(nm,x[(x.broken==1)&x.S.isin(M)])
for nm,x in (('POOLED all 2012-26',new),('  2000-11 validation',old)): rep(nm,x[x.S.isin(M)])
for p in ('EURJPY','GBPJPY','AUDJPY'): rep('  broken 2012-26 '+p,new[(new.p==p)&(new.broken==1)&new.S.isin(M)])
