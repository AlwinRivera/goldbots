import subprocess,io,pandas as pd,numpy as np,glob
C={'GBPJPY':.026,'EURJPY':.018,'AUDJPY':.016}; B='/mnt/user-data/uploads/XMGlobal-Real 29/'
import os
D=[]
for p,c in C.items():
    f=B+p+'5.hst'
    if not os.path.exists(f): f=glob.glob(f'/var/lib/claude-uploads/*/XMGlobal-Real 29/{p}5.hst')[0]
    D.append(pd.read_csv(io.StringIO(subprocess.run(['/tmp/r56',f,str(c)],capture_output=True,text=True).stdout),sep=' ',names=['q','d','x','r','c']).assign(p=p))
D=pd.concat(D); D['y']=pd.to_datetime(D.d*86400,unit='s').dt.year
def rep(x):
    g=x.groupby('d').r.sum(); return f'{x.r.mean():+.3f}R (n {len(x)}, t {g.mean()/g.std()*len(g)**.5:+.1f}, win {(x.r>0).mean():.0%})'
for q in 'ABCD':
    x=D[D.q==q]; print(q,'2012-26',rep(x),'| 2012-18',rep(x[x.y<2019]),'| 2019-26',rep(x[x.y>=2019]))
    print('   ',{p:(round(h.r.mean(),3),round(h[h.y>=2019].r.mean(),3)) for p,h in x.groupby('p')},'positive years',(x.groupby('y').r.sum()>0).sum(),'/',x.y.nunique())
rng=np.random.default_rng(56)
def sim(q,risk,edge,y0,N=4000,tg=(.10,.05),ml=.10,dl=.05):
    T=D[(D.q==q)&(D.y>=y0)]; adj=0 if edge else T.r.mean()+T.c.mean()
    ds=np.sort(D[D.y>=y0].d.unique()); ix={d:i for i,d in enumerate(ds)}
    day=[[] for _ in ds]
    for d,x,r in zip(T.d,T.x,T.r): day[ix[d]].append((max(0,np.searchsorted(ds,x)-ix[d]),r-adj))
    ok=0;dur=[];lost=0
    for _ in range(N):
        t=0;good=True
        for g in tg:
            w=0.;pend={};
            while True:
                if t%20==0 or 'k' not in locals(): k=rng.integers(0,len(ds)-20)
                for lag,r in day[k+t%20]: pend[t+lag]=pend.get(t+lag,0)+r*risk
                pl=pend.pop(t,0); w+=pl; t+=1
                if w<=-ml or pl<=-dl: good=False;break
                if w>=g: break
                if t>1500: good=False;break
            if not good: break
        ok+=good
        if good: dur.append(t/21)
    return ok/N,np.median(dur) if dur else 0
for q in 'AC':
  for risk in(.005,.0075,.01):
    a=sim(q,risk,True,2012);b=sim(q,risk,True,2019);c=sim(q,risk,False,2012)
    print(f'{q} risk {risk:.2%}: pass both steps 2012-26 {a[0]:.0%} ({a[1]:.0f} mo) | 2019-26 {b[0]:.0%} ({b[1]:.0f} mo) | no edge {c[0]:.0%}',flush=True)
