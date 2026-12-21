# Round 16: FX M5 scalping (see PREREGISTRATION.md)
import numpy as np, itertools, sys
from scipy.signal import lfilter
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
COST={'EURJPY':1.8,'GBPJPY':2.6,'AUDUSD':1.2,'AUDJPY':1.6,'CADJPY':2.0,'CHFJPY':2.6}
T0=1325376000  # 2012-01-01
def load(p):
    a=np.fromfile(f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); a=a[a['t']>=T0]
    t=a['t']; day=t//86400; mn=(t%86400)//60
    return day,mn,a['o'],a['h'],a['l'],a['c']
def walk(h,l,c,i,side,e,sl,tp,end):
    for j in range(i,end):
        if side>0:
            if l[j]<=sl: return (sl-e)
            if h[j]>=tp: return (tp-e)
        else:
            if h[j]>=sl: return (e-sl)
            if l[j]<=tp: return (e-tp)
    return (c[end-1]-e)*side
def orb(D,sess,rmin,k,fade):
    day,mn,o,h,l,c=D; out=[]
    st=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]
    for a,b in zip(st[:-1],st[1:]):
        m=mn[a:b]; i0=a+np.searchsorted(m,sess); i1=a+np.searchsorted(m,sess+rmin)
        if i0>=b or mn[i0]!=sess or i1>=b: continue
        H=h[i0:i1].max(); L=l[i0:i1].min(); R=H-L
        if R<=0: continue
        end=a+np.searchsorted(m,sess+rmin+120); end=min(end,b)
        for j in range(i1,end):
            if h[j]>=H: side=1;break
            if l[j]<=L: side=-1;break
        else: continue
        if not fade:
            e=H if side>0 else L; sl=(H+L)/2; risk=abs(e-sl)
            pnl=walk(h,l,c,j+1,side,e,sl,e+side*k*risk,end)
        else:
            side=-side; e=H if side<0 else L; risk=R; sl=e-side*risk
            pnl=walk(h,l,c,j+1,side,e,sl,e+side*k*risk,end)
        out.append((day[a],pnl,risk))
    return np.array(out)
def emap(D,k,hold):
    day,mn,o,h,l,c=D
    ema=lambda x,n: lfilter([2/(n+1)],[1,-(1-2/(n+1))],x,zi=[x[0]*(1-2/(n+1))])[0]
    E20,E50=ema(c,20),ema(c,50); out=[]; nb=hold//5; n=len(c)
    sig=np.zeros(n,int)
    sig[(E20>E50)&(l<=E20)&(c>E20)&(c>o)]=1; sig[(E20<E50)&(h>=E20)&(c<E20)&(c<o)]=-1
    sig[(mn<600)|(mn>=1320)]=0
    i=60; idx=np.flatnonzero(sig); last=-1
    for i in idx:
        if i<=last or i<3 or i+1>=n: continue
        side=sig[i]; e=o[i+1]
        sl=l[i-2:i+1].min() if side>0 else h[i-2:i+1].max()
        risk=(e-sl)*side
        if risk<=0: continue
        end=min(i+1+nb,n)
        while end>i+1 and day[end-1]!=day[i]: end-=1
        if end<=i+1: continue
        pnl=walk(h,l,c,i+1,side,e,sl,e+side*k*risk,end); out.append((day[i],pnl,risk)); last=end
    return np.array(out)
pairs=sys.argv[1:] or list(COST)
for p in pairs:
    D=load(p); pip=0.01 if 'JPY' in p else 0.0001; cst=COST[p]*pip
    vs=[(f'ORB {s//60:02d}:{s%60:02d} r{r} {k}R',lambda s=s,r=r,k=k: orb(D,s,r,k,False)) for s,r,k in itertools.product([120,600,990],[15,30],[1,2])]
    vs+=[(f'FADE {s//60:02d}:{s%60:02d} r{r}',lambda s=s,r=r: orb(D,s,r,1,True)) for s,r in itertools.product([120,600,990],[15,30])]
    vs+=[(f'EMA {k}R hold{hd}',lambda k=k,hd=hd: emap(D,k,hd)) for k,hd in itertools.product([1,2],[60,180])]
    for name,f in vs:
        x=f()
        if len(x)<50: print(p,name,'n<50');continue
        d,pnl,risk=x.T; r0=pnl/risk; r1=(pnl-cst)/risk; r2=(pnl-2*cst)/risk
        t=r1.mean()/r1.std()*np.sqrt(len(r1)); h1=d<17897  # 2019-01-01
        ok=t>=3 and r1[h1].mean()>0 and r1[~h1].mean()>0 and r2.mean()>0
        print(f'{p} {name:18s} n={len(r1):5d} zeroCost={r0.mean():+.3f} cost={r1.mean():+.3f} t={t:+5.2f} 12-18={r1[h1].mean():+.3f} 19-26={r1[~h1].mean():+.3f} 2x={r2.mean():+.3f} {"PASS" if ok else ""}',flush=True)
