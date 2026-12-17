import numpy as np, itertools
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
COST=0.35; starts=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]
def run(sess,rmin,k,hold,stopmult):
    out=[]
    for a,b in zip(starts[:-1],starts[1:]):
        m=hm[a:b]; i0=np.searchsorted(m,sess); i1=np.searchsorted(m,sess+rmin)
        if i1>=len(m) or m[i0]!=sess: continue
        H=h[a+i0:a+i1].max(); L=l[a+i0:a+i1].min(); R=H-L
        if R<1.0: continue
        end=min(np.searchsorted(m,sess+rmin+hold),len(m)); side=0
        for j in range(i1,end):
            if h[a+j]>=H: side=-1;e=H;break      # fade: sell the break up
            if l[a+j]<=L: side=1;e=L;break
        if not side: continue
        risk=stopmult*R; sl=e-side*risk; tp=e+side*k*risk; r=None
        for jj in range(j+1,end):
            if side>0:
                if l[a+jj]<=sl: r=-1;break
                if h[a+jj]>=tp: r=k;break
            else:
                if h[a+jj]>=sl: r=-1;break
                if l[a+jj]<=tp: r=k;break
        if r is None: r=(c[a+end-1]-e)*side/risk
        out.append((day[a],r-COST/risk))
    return np.array(out)
print('FADE');best=[]
for sess,rmin,k,hold,sm in itertools.product([600,930,990],[5,15,30],[0.5,1,2],[60,180],[0.5,1.0]):
    x=run(sess,rmin,k,hold,sm); r=x[:,1]; t=r.mean()/r.std()*np.sqrt(len(r)); e=x[:,0]<20250101
    best.append((t,f"fade {sess//60:02d}:{sess%60:02d} rng{rmin}m tp{k}R stop{sm}xrng hold{hold}: n={len(r)} avg={r.mean():+.3f} t={t:.2f} 23-24 {r[e].mean():+.3f} 25-26 {r[~e].mean():+.3f}"))
best.sort(reverse=True)
for t,s in best[:8]: print(s)
print('worst t:',round(best[-1][0],2),' n variants',len(best))
