import numpy as np, itertools, sys
z=np.load('m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
g=(day.astype(np.int64)*10000+hm//15*15); idx=np.r_[0,np.flatnonzero(np.diff(g))+1]
H=np.maximum.reduceat(h,idx); L=np.minimum.reduceat(l,idx); C=c[np.r_[idx[1:]-1,len(c)-1]]; Dy=day[idx]; M=hm[idx]
dayidx=np.r_[0,np.flatnonzero(np.diff(Dy))+1]; daynum=np.cumsum(np.r_[0,np.diff(Dy)!=0])
SP=0.30; LEV=1000
def sim(i0,d,D,step,trail,addf,hold,eq0):
    px=C[i0]+d*SP/2; q0=min(eq0/(trail*D),eq0*LEV/px*0.85)
    if q0<0.1: return eq0
    pos=[(px,q0)]; stop=px-d*trail*D; last=px; endday=daynum[i0]+hold
    for k in range(i0+1,len(C)):
        if daynum[k]>endday or (hold==0 and M[k]>=1140): return max(0,eq0+sum(q*(C[k]-p)*d for p,q in pos))
        if (d>0 and L[k]<=stop) or (d<0 and H[k]>=stop): return max(0,eq0+sum(q*(stop-p)*d for p,q in pos))
        cur=H[k] if d>0 else L[k]
        while (cur-last)*d>=step*D:
            last+=d*step*D; ns=last-d*trail*D
            stop=max(stop,ns) if d>0 else min(stop,ns)
            eqs=eq0+sum(q*(stop-p)*d for p,q in pos); eqn=eq0+sum(q*(last-p)*d for p,q in pos)
            marg=sum(q*last/LEV for p,q in pos)
            add=addf*min(max(0,eqs)/abs(last-stop), max(0,eqn-marg)*0.85*LEV/last)
            if add>=0.1: pos.append((last+d*SP/2,add))
    return None
# entries: (a) 15:30 ORB breakout, (b) 10:00 London ORB, (c) daily breakout of yesterday's range
def entries(kind):
    out=[]
    for di in range(1,len(dayidx)):
        a=dayidx[di]; b=dayidx[di+1] if di+1<len(dayidx) else len(C)
        if kind=='daily':
            pa=dayidx[di-1]; hi,lo=H[pa:a].max(),L[pa:a].min(); D=(hi-lo)/2; ks=range(a,b); ok=[k for k in ks if M[k]>=120]
        else:
            t0=930 if kind=='ny' else 600
            r=[k for k in range(a,b) if t0<=M[k]<t0+30]
            if len(r)<2: continue
            hi,lo=H[r].max(),L[r].min(); D=(hi-lo)/2+0.1; ok=[k for k in range(a,b) if M[k]>=t0+30]
        if D<1 or D>60: continue
        for k in ok:
            if C[k]>hi: out.append((k,1,D)); break
            if C[k]<lo: out.append((k,-1,D)); break
    return out
E={k:entries(k) for k in ['ny','london','daily']}
print({k:len(v) for k,v in E.items()},flush=True)
rows=[]
for kind,step,trail,addf,hold in itertools.product(['ny','london','daily'],[0.5,1,2],[1,1.5,2],[1.0,0.5],[0,1,5]):
    ents=E[kind][::2]
    r=np.array([x for x in (sim(k,d,D,step,trail,addf,hold,6.58) for k,d,D in ents) if x is not None])
    rows.append((np.mean(r>=1000),np.mean(r>=100),r.max(),r.mean(),kind,step,trail,addf,hold,len(r)))
rows.sort(key=lambda x:(x[0],x[1]),reverse=True)
print('P>=1000  P>=100   best     avg   entry  step trail addf holdDays n')
for x in rows[:12]: print(f'{x[0]:.2%}  {x[1]:.2%}  ${x[2]:8,.0f} ${x[3]:6.2f}  {x[4]:6s} {x[5]:4} {x[6]:5} {x[7]:4} {x[8]:3} {x[9]}')
