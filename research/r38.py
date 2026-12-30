import pandas as pd, numpy as np
C={'EURJPY':.018,'GBPJPY':.026,'AUDJPY':.016,'CADJPY':.028,'CHFJPY':.030,'AUDUSD':.00012}
D=pd.concat([pd.read_csv(f'/tmp/r37_{p}.txt',sep=' ',names='d S broken r c'.split()).assign(p=p) if len(open(f'/tmp/r37_{p}.txt').readline().split())==5 else pd.read_csv(f'/tmp/r37_{p}.txt',sep=' ',names='p d S broken r c'.split()) for p in C])
D['y']=pd.to_datetime(D.d*86400,unit='s').dt.year; D['R']=D.p.map(C)/D.c
def rep(n,x):
    if len(x)<50: return print(n,len(x))
    g=x.groupby('d').r.mean(); print(f'{n:28s} n {len(x):6d} net {x.r.mean():+.3f}R gross {(x.r+x.c).mean():+.3f} day-t {g.mean()/g.std()*len(g)**.5:+.1f}')
M=D[D.S.isin([10,14,18])]
for p in C:
    x=M[M.p==p]; print(p,x.y.min(),x.y.max())
    for n,q in (('  2012-26',x[x.y>=2012]),('    2012-18',x[(x.y>=2012)&(x.y<=2018)]),('    2019-26',x[x.y>=2019]),('    2000-11',x[x.y<2012])): rep(n,q)
# odds: S=14 trades, 20-weekday blocks, max 3 pairs a day (random pick), real lots, 2024-26 $ risk per 0.10 lot
rng=np.random.default_rng(38)
def odds(ps,N=20000,days=126,edge=True):
    T=D[(D.S==14)&(D.y>=2012)&D.p.isin(ps)]; adj=0 if edge else T.r.mean()+.015
    q={}
    for d,g in T.groupby('d'): q[d]=[(p,h.r.values-adj) for p,h in g.groupby('p')]
    ds=sorted(q); usd={p:(T[(T.p==p)&(T.y>=2024)].R.values*100/(1 if p=='AUDUSD' else 162.4)) for p in ps}
    m=[];e=[];hit20=0;hit95=0
    for _ in range(N):
        w=5.35;top=w;k=rng.integers(0,len(ds)-20)
        for t in range(days):
            if t%20==0:k=rng.integers(0,len(ds)-20)
            L=q[ds[k+t%20]]
            if len(L)>3: L=[L[i] for i in rng.permutation(len(L))[:3]]
            w0=w
            for p,rs in L:
                u=usd[p][rng.integers(len(usd[p]))]; un=np.floor(max(w0*.15/u,1)*10)/10
                if un*u<=.25*w0:
                    for r in rs: w+=un*u*r
            w=max(w,0);top=max(top,w)
            if t==20:m.append(w)
            if w>=95 or w<1.2:break
        if t<20:m.append(w)
        e.append(w)
        hit20+=top>=20;hit95+=w>=95
    print(f'{"+".join(ps)} {"history" if edge else "no edge"}: month median ${np.median(m):.2f} | 6 mo median ${np.median(e):.2f}, reach $20 {hit20/N:.1%}, reach $95 {hit95/N:.1%}',flush=True)
B=['EURJPY','GBPJPY','AUDJPY']
for ps in (B,B+['CADJPY'],B+['CHFJPY'],B+['AUDUSD'],list(C)):
    for e in(True,False): odds(ps,6000,edge=e)
for p in C: x=D[(D.p==p)&(D.y>=2024)]; print(p,'0.10 lot risk $',np.round(np.quantile(x.R*100/(1 if p=='AUDUSD' else 162.4),[.1,.5,.9]),2))
