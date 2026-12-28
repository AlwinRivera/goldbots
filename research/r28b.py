import numpy as np, pandas as pd, re
src=open('/home/claude/goldbots/research/r27.py').read().split('def prep')[0]; exec(src)
MK={'AUDUSD':1.2e-4,'EURJPY':.018,'GBPJPY':.026,'AUDJPY':.016}
sel=[]
for ln in open('/home/claude/goldbots/research/r28_results.txt'):
    p=ln.split()
    if len(p)==13 and p[1] in MK: sel.append((p[1],int(p[2]),int(p[3]),int(p[4]),int(p[5]),int(p[6])))
print('states',len(sel)); C={}
def get(m):
    if m in C: return C[m]
    D=fx(m); T=((D.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values; C[m]=(T,D.o.values,D.c.values); return C[m]
cut=(pd.Timestamp('2019-01-01')-pd.Timestamp('1970-01-01')).days; out=[]
for sid,(m,hr0,lb,bk,H,side) in enumerate(sel):
    T,o,c=get(m); n=len(c); mv=np.full(n,np.nan); mv[lb:]=(c[lb:]-c[:-lb])/c[:-lb]; bad=np.ones(n,bool); bad[lb:]=(T[lb:]-T[:-lb])!=5*lb; mv[bad]=np.nan
    z=mv/pd.Series(mv).rolling(288,min_periods=100).std().shift(1).values; b=np.digitize(z,[-3,-2,-1,1,2,3])
    i=np.arange(n-H-2); good=((T[i+H+1]-T[i])==5*(H+1))&np.isfinite(z[i])&(T[i]//1440>=cut)&(((T[i]+5)%1440)//60==hr0); i=i[good]
    f0=(c[i+H]-o[i+1])/o[i+1]; f1=(c[i+H+1]-o[i+2])/o[i+2]; day=T[i]//1440
    em=(T[i]+5)%1440; xm=em+5*H+5; clean=(em>=60)&(xm<=1380)
    hit=b[i]==bk; w=pd.Series(f1).groupby(day).mean()
    base=pd.Series(f1).groupby(pd.to_datetime(day*86400,unit='s').year).transform('mean').values   # same hour+hold, same-year average move
    out.append(pd.DataFrame({'s':sid,'m':m,'d':day,'side':side,'f0':side*f0,'f1':side*f1,'base':side*base,'cost':MK[m]/o[i+1],'clean':clean})[hit])
X=pd.concat(out)
def rep(name,v,Y):
    q=pd.Series(v.values).groupby([Y.s.values,Y.d.values]).mean(); P=q.groupby(level=1).mean()
    print(f'{name:44s} {P.mean()*1e4:+.2f} bp  t {P.mean()/P.std()*len(P)**.5:+.2f}  days {len(P)} states {Y.s.nunique()}')
rep('as reported',X.f0-X.cost,X); K=X[X.clean]
rep('K1 no rollover',K.f0-K.cost,K); rep('K1+K2 5-min later entry',K.f1-K.cost,K)
rep('K1+K2+K3 minus drift',K.f1-K.cost-K.base,K); rep('K1+K2+K4 2x spread',K.f1-2*K.cost,K)
rep('rollover trades alone',X[~X.clean].f0-X[~X.clean].cost,X[~X.clean])
rep('gross of K1+K2 (no cost)',K.f1,K)
yr=pd.to_datetime(K.d*86400,unit='s').dt.year
print('K1+K2 by year (bp):',((K.f1-K.cost)*1e4).groupby(yr).mean().round(2).to_dict())
for m in MK:
    k=K[K.m==m]
    if len(k): rep('  K1+K2 '+m,k.f1-k.cost,k)
    if len(k): rep('  K1+K2+K3 '+m,k.f1-k.cost-k.base,k)
