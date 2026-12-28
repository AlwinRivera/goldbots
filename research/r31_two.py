import numpy as np
s=open('/home/claude/goldbots/research/r31_lottery.py').read().split('rows=[]')[0].replace('out.append((r-cost)/risk)','out.append(((r-cost)/risk,risk,e))').replace('return np.array(out),','return np.array(out),'); exec(s)
D=g['gold'](); r=np.random.default_rng(5); N=200000
for k in (3,5):
    X,_=trades(D,.35,k,1); print(f'{k}R median stop ${np.median(X[:,1]):.2f}, stops 2025-26 half ${np.median(X[len(X)//2:,1]):.2f}')
    for nm,adj in (('past repeats',0),('past was luck',X[:,0].mean()+.05)):
        w=np.full(N,5.35)
        for shot in range(2):
            j=r.integers(len(X)//2,len(X),N) if 0 else r.integers(0,len(X),N); x,ri=X[j,0]-adj,X[j,1]
            loss=np.minimum(2.65,w*.95); oz=np.minimum(loss/(ri+.35),.8*w/(3600/1000)); oz=np.floor(oz*100)/100; oz=np.where(oz<.1,0,oz)
            w=np.maximum(w+oz*ri*x,0)
        print(f'  {nm}: median ${np.median(w):.2f} | >$5.35 {np.mean(w>5.35):.0%} | >=$10 {np.mean(w>=10):.0%} | >=$20 {np.mean(w>=20):.1%} | best ${w.max():.0f} | <$1 {np.mean(w<1):.0%}')
