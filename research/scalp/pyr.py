import numpy as np
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
starts=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]; SPREAD=0.30
def night(a,b,eq0,lev):
    m=hm[a:b]; s=np.searchsorted(m,930); e=np.searchsorted(m,960); end=np.searchsorted(m,1140)
    if e>=len(m) or m[s]!=930: return None
    H=h[a+s:a+e].max(); L=l[a+s:a+e].min()
    if H-L<1: return None
    j=None
    for k in range(e+4,min(end,len(m)),5):       # M5 closes
        if c[a+k]>H: d=1;j=k;break
        if c[a+k]<L: d=-1;j=k;break
    if j is None: return None
    px=c[a+j]+d*SPREAD/2; D=abs(px-(H+L)/2)+0.1
    if D<1 or D>40: return None
    pos=[(px,min(eq0/D, eq0*lev/px*0.85))]; stop=px-d*D; last=px; bal=eq0
    for k in range(j+1,min(end,len(m))):
        lo,hi=l[a+k],h[a+k]
        if (d>0 and lo<=stop) or (d<0 and hi>=stop):
            return max(0,bal+sum(q*(stop-p)*d for p,q in pos))
        cur=hi if d>0 else lo
        while (cur-last)*d>=D:
            last=last+d*D; stop=last-d*D
            eqs=bal+sum(q*(stop-p)*d for p,q in pos)
            eqnow=bal+sum(q*(last-p)*d for p,q in pos)
            marg=sum(q*last/lev for p,q in pos)
            add=min(eqs/D, max(0,(eqnow-marg)*0.85)*lev/last)
            if add>=0.1: pos.append((last+d*SPREAD/2,add))
    cl=c[a+min(end,len(m))-1]
    return max(0,bal+sum(q*(cl-p)*d for p,q in pos))
for lev in [200,1000]:
    r=[night(a,b,6.58,lev) for a,b in zip(starts[:-1],starts[1:])]; r=np.array([x for x in r if x is not None])
    print(f'leverage 1:{lev}: nights traded {len(r)} | bust {np.mean(r<0.5):.0%} | >$26 {np.mean(r>=26):.1%} | >=$100 {np.mean(r>=100):.1%} | >=$1000 {np.mean(r>=1000):.2%} | best ${r.max():,.0f} | median ${np.median(r):.2f}')
def plain(a,b,eq0,lev,k=3):
    m=hm[a:b]; s=np.searchsorted(m,930); e=np.searchsorted(m,960); end=np.searchsorted(m,1140)
    if e>=len(m) or m[s]!=930: return None
    H=h[a+s:a+e].max(); L=l[a+s:a+e].min()
    if H-L<1: return None
    j=None
    for kk in range(e+4,min(end,len(m)),5):
        if c[a+kk]>H: d=1;j=kk;break
        if c[a+kk]<L: d=-1;j=kk;break
    if j is None: return None
    px=c[a+j]+d*SPREAD/2; D=abs(px-(H+L)/2)+0.1
    if D<1 or D>40: return None
    q=min(eq0/D, eq0*lev/px*0.85); stop=px-d*D; tp=px+d*k*D
    for kk in range(j+1,min(end,len(m))):
        if (d>0 and l[a+kk]<=stop) or (d<0 and h[a+kk]>=stop): return max(0,eq0-q*D)
        if (d>0 and h[a+kk]>=tp) or (d<0 and l[a+kk]<=tp): return eq0+q*k*D
    return max(0,eq0+q*(c[a+min(end,len(m))-1]-px)*d)
for k in [3,6]:
    r=np.array([x for x in (plain(a,b,6.58,1000,k) for a,b in zip(starts[:-1],starts[1:])) if x is not None])
    print(f'plain all-in {k}R: bust {np.mean(r<0.5):.0%} | >=$26 {np.mean(r>=26):.1%} | >=$40 {np.mean(r>=40):.1%} | median ${np.median(r):.2f} | avg ${r.mean():.2f}')
