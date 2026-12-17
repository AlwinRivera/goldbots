import numpy as np, itertools
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
COST=0.35
# M5 bars (consecutive 5-min groups)
g=(day.astype(np.int64)*10000+hm//5*5); idx=np.r_[0,np.flatnonzero(np.diff(g))+1]
O=o[idx]; C=c[np.r_[idx[1:]-1,len(c)-1]]; H=np.maximum.reduceat(h,idx); L=np.minimum.reduceat(l,idx); Dy=day[idx]; M=hm[idx]
def ema(x,n):
    a=2/(n+1); y=np.empty_like(x); y[0]=x[0]
    for i in range(1,len(x)): y[i]=a*x[i]+(1-a)*y[i-1]
    return y
E20,E50=ema(C,20),ema(C,50)
def run(k,maxbars,s0,s1,swing):
    out=[];i=60;n=len(C)
    while i<n-1:
        if not (s0<=M[i]<s1): i+=1;continue
        side=0
        if E20[i]>E50[i] and L[i]<=E20[i] and C[i]>E20[i] and C[i]>O[i]: side=1
        if E20[i]<E50[i] and H[i]>=E20[i] and C[i]<E20[i] and C[i]<O[i]: side=-1
        if not side: i+=1;continue
        e=O[i+1]; sl=(L[i-swing+1:i+1].min()-0.1) if side>0 else (H[i-swing+1:i+1].max()+0.1)
        risk=abs(e-sl)
        if risk<0.8 or (sl-e)*side>0: i+=1;continue
        tp=e+side*k*risk; r=None; j=i+1
        for j in range(i+1,min(i+1+maxbars,n)):
            if Dy[j]!=Dy[i]: break
            if side>0:
                if L[j]<=sl: r=-1;break
                if H[j]>=tp: r=k;break
            else:
                if H[j]>=sl: r=-1;break
                if L[j]<=tp: r=k;break
        if r is None: r=(C[j]-e)*side/risk
        out.append((Dy[i],r-COST/risk)); i=j+1
    return np.array(out)
best=[]
for k,mb,(s0,s1),sw in itertools.product([1,1.5,2],[12,36],[(600,1080),(900,1200),(60,1380)],[3,6]):
    x=run(k,mb,s0,s1,sw); r=x[:,1]; t=r.mean()/r.std()*np.sqrt(len(r)); e=x[:,0]<20250101
    best.append((t,f"M5 EMA pullback tp{k}R hold{mb*5}m hrs{s0//60}-{s1//60} swing{sw}: n={len(r)} avg={r.mean():+.3f} t={t:.2f} 23-24 {r[e].mean():+.3f} 25-26 {r[~e].mean():+.3f}"))
best.sort(reverse=True)
for t,s in best[:5]: print(s)
print('variants',len(best),'positive',sum(t>0 for t,_ in best))
