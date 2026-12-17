import numpy as np, itertools
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
COST=0.35
starts=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]
res={}
def run(sess,rmin,k,hold):
    out=[]
    for a,b in zip(starts[:-1],starts[1:]):
        m=hm[a:b]; i0=np.searchsorted(m,sess); i1=np.searchsorted(m,sess+rmin)
        if i1>=len(m) or m[i0]!=sess or i1-i0<rmin*0.8: continue
        H=h[a+i0:a+i1].max(); L=l[a+i0:a+i1].min(); R=H-L
        if R<1.0: continue
        end=np.searchsorted(m,sess+rmin+hold)
        side=0
        for j in range(i1,min(end,len(m))):
            if h[a+j]>=H: side=1;break
            if l[a+j]<=L: side=-1;break
        if not side: continue
        e=H if side>0 else L; sl=(H+L)/2  # stop at range middle (like the XM ORB bot)
        risk=abs(e-sl); tp=e+side*k*risk; r=None
        for jj in range(j,min(end,len(m))):
            if side>0:
                if l[a+jj]<=sl: r=-1;break
                if h[a+jj]>=tp and jj>j: r=k;break
            else:
                if h[a+jj]>=sl: r=-1;break
                if l[a+jj]<=tp and jj>j: r=k;break
        if r is None: r=(c[a+min(end,len(m))-1]-e)*side/risk
        out.append((day[a],r-COST/risk))
    return np.array(out)
print(f"{'variant':34s} {'n':>4} {'avgR':>7} {'t':>5} {'23-24':>7} {'25-26':>7}")
for sess,rmin,k,hold in itertools.product([600,930,990],[5,15,30],[1,2,3],[60,180]):
    x=run(sess,rmin,k,hold)
    if len(x)<100: continue
    r=x[:,1]; t=r.mean()/r.std()*np.sqrt(len(r)); e=x[:,0]<20250101
    print(f"open {sess//60:02d}:{sess%60:02d} range{rmin:3d}m {k}R hold{hold:4d}m  {len(r):4d} {r.mean():+.3f} {t:5.2f} {r[e].mean():+.3f} {r[~e].mean():+.3f}",flush=True)
