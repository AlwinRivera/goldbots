import numpy as np
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
# 15-min bars to keep it fast
g=(day.astype(np.int64)*10000+hm//15*15); idx=np.r_[0,np.flatnonzero(np.diff(g))+1]
H=np.maximum.reduceat(h,idx); L=np.minimum.reduceat(l,idx); C=c[np.r_[idx[1:]-1,len(c)-1]]; Dy=day[idx]; M=hm[idx]
SP=0.30
def run(i0,D,d,eq0=6.58,lev=1000,maxdays=15):
    px=C[i0]+d*SP/2; pos=[(px,min(eq0/D, eq0*lev/px*0.85))]; stop=px-d*D; last=px; days={Dy[i0]}
    for k in range(i0+1,len(C)):
        days.add(Dy[k])
        if len(days)>maxdays: return sum(q*(C[k]-p)*d for p,q in pos)+eq0
        if (d>0 and L[k]<=stop) or (d<0 and H[k]>=stop): return max(0,eq0+sum(q*(stop-p)*d for p,q in pos))
        cur=H[k] if d>0 else L[k]
        while (cur-last)*d>=D:
            last+=d*D; stop=last-d*D
            eqs=eq0+sum(q*(stop-p)*d for p,q in pos); eqn=eq0+sum(q*(last-p)*d for p,q in pos)
            marg=sum(q*last/lev for p,q in pos); add=min(eqs/D,max(0,eqn-marg)*0.85*lev/last)
            if add>=0.1: pos.append((last+d*SP/2,add))
    return None
# entry: each night's 15:30-16:00 range breakout (same as tonight), stop dist D = half range; no 1 AM exit
res=[]; ud=np.unique(Dy)
for dd in ud:
    w=np.flatnonzero(Dy==dd); r=w[(M[w]>=930)&(M[w]<960)]
    if len(r)<2: continue
    hi,lo=H[r].max(),L[r].min(); D=(hi-lo)/2+0.1
    if D<1 or D>40: continue
    after=w[M[w]>=960]
    for k in after:
        if C[k]>hi: x=run(k,D,1); break
        if C[k]<lo: x=run(k,D,-1); break
    else: continue
    if x is not None: res.append(x)
r=np.array(res)
print(f'multi-day pyramid (hold up to 15 trading days): n={len(r)} bust {np.mean(r<0.5):.0%} | >=$100 {np.mean(r>=100):.1%} | >=$1000 {np.mean(r>=1000):.2%} | >=$5000 {np.mean(r>=5000):.2%} | best ${r.max():,.0f}')
print('top 10:',np.round(np.sort(r)[-10:]))

def run2(i0,D,d,trail,eq0=6.58,lev=1000,maxdays=40):
    px=C[i0]+d*SP/2; pos=[(px,min(eq0/(trail*D), eq0*lev/px*0.85))]; stop=px-d*trail*D; last=px; days={Dy[i0]}
    for k in range(i0+1,len(C)):
        days.add(Dy[k])
        if len(days)>maxdays: return eq0+sum(q*(C[k]-p)*d for p,q in pos)
        if (d>0 and L[k]<=stop) or (d<0 and H[k]>=stop): return max(0,eq0+sum(q*(stop-p)*d for p,q in pos))
        cur=H[k] if d>0 else L[k]
        while (cur-last)*d>=D:
            last+=d*D; stop=max(stop,last-trail*D) if d>0 else min(stop,last+trail*D)
            eqs=eq0+sum(q*(stop-p)*d for p,q in pos); eqn=eq0+sum(q*(last-p)*d for p,q in pos)
            marg=sum(q*last/lev for p,q in pos); add=min(max(0,eqs)/abs(last-stop),max(0,eqn-marg)*0.85*lev/last)
            if add>=0.1: pos.append((last+d*SP/2,add))
    return None
for trail in [2,3,5]:
  res=[]
  for dd in ud[::3]:
    w=np.flatnonzero(Dy==dd); r_=w[(M[w]>=930)&(M[w]<960)]
    if len(r_)<2: continue
    hi,lo=H[r_].max(),L[r_].min(); D=(hi-lo)/2+0.1
    if D<1 or D>40: continue
    for k in w[M[w]>=960]:
        if C[k]>hi: x=run2(k,D,1,trail); break
        if C[k]<lo: x=run2(k,D,-1,trail); break
    else: continue
    if x is not None: res.append(x)
  r=np.array(res)
  print(f'trail {trail} stops, hold<=40 days: n={len(r)} bust {np.mean(r<0.5):.0%} >=$100 {np.mean(r>=100):.1%} >=$1000 {np.mean(r>=1000):.2%} best ${r.max():,.0f}')
