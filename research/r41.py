import pandas as pd, numpy as np
C={'NZDJPY':.024,'EURUSD':.00011,'GBPUSD':.00016,'USDCAD':.00018}; Q={'NZDJPY':162.4,'EURUSD':1,'GBPUSD':1,'USDCAD':1.40}
def rep(n,x):
    g=x.groupby('d').r.mean(); print(f'{n:14s} n {len(x):6d} net {x.r.mean():+.3f}R gross {(x.r+x.c).mean():+.3f} at 1.5x cost {(x.r-.5*x.c).mean():+.3f} day-t {g.mean()/g.std()*len(g)**.5:+.1f}')
for p in C:
    D=pd.read_csv(f'/tmp/r37_{p}.txt',sep=' ',names='d S broken r c'.split()); D['y']=pd.to_datetime(D.d*86400,unit='s').dt.year; x=D[D.S.isin([10,14,18])]
    print(p,x.y.min(),x.y.max(),'smallest trade risks $%.2f'%np.median(C[p]/x[x.y>=2024].c*100/Q[p]))
    for n,q in(('  2012-26',x[x.y>=2012]),('    2012-18',x[(x.y>=2012)&(x.y<=2018)]),('    2019-26',x[x.y>=2019]),('    2000-11',x[x.y<2012])): rep(n,q)
