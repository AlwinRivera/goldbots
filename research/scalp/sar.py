import numpy as np
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
starts=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]; SP=0.30; LEV=1000
def night(a,b,eq=6.58,maxflips=10):
    m=hm[a:b]; s=np.searchsorted(m,930); e=np.searchsorted(m,960); end=min(np.searchsorted(m,1140),len(m))
    if e>=len(m) or m[s]!=930: return None
    Hh=h[a+s:a+e].max(); Ll=l[a+s:a+e].min()
    if Hh-Ll<1: return None
    j=None
    for k in range(e+4,end,5):
        if c[a+k]>Hh: d=1;j=k;break
        if c[a+k]<Ll: d=-1;j=k;break
    if j is None: return None
    D=abs(c[a+j]-(Hh+Ll)/2)+0.1
    if D<1 or D>40: return None
    flips=0; px=c[a+j]
    while True:
        bal=eq; px=px+d*SP/2; pos=[(px,min(bal/D,bal*LEV/px*0.85))]
        if pos[0][1]<0.1: return eq
        stop=px-d*D; last=px; out=None
        for k in range(j+1,end):
            if (d>0 and l[a+k]<=stop) or (d<0 and h[a+k]>=stop):
                out=max(0,bal+sum(q*(stop-p)*d for p,q in pos)); j=k; break
            cur=h[a+k] if d>0 else l[a+k]
            while (cur-last)*d>=D:
                last+=d*D; stop=last-d*D
                eqs=bal+sum(q*(stop-p)*d for p,q in pos); eqn=bal+sum(q*(last-p)*d for p,q in pos)
                marg=sum(q*last/LEV for p,q in pos); add=min(eqs/D,max(0,eqn-marg)*0.85*LEV/last)
                if add>=0.1: pos.append((last+d*SP/2,add))
        if out is None: return max(0,bal+sum(q*(c[a+end-1]-p)*d for p,q in pos))
        eq=out; flips+=1
        if eq<0.5 or flips>=maxflips: return eq
        d=-d; px=stop
r=np.array([x for x in (night(a,b) for a,b in zip(starts[:-1],starts[1:])) if x is not None])
print(f'pyramid + reverse: nights {len(r)} bust {np.mean(r<0.5):.0%} | >=$26 {np.mean(r>=26):.1%} | >=$100 {np.mean(r>=100):.1%} | >=$1000 {np.mean(r>=1000):.2%} | best ${r.max():,.0f} | avg ${r.mean():.2f}')
