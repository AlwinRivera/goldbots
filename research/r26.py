import numpy as np, pandas as pd
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
COST={'EURJPY':1.8,'GBPJPY':2.6,'AUDJPY':1.6}
def run(r0,r1,o1):
    out=[]
    for p,sp in COST.items():
        a=np.fromfile(f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); a=a[a['t']>=1325376000]
        t=a['t']; day=t//86400; mn=(t%86400)//60; o,h,l,c=a['o'],a['h'],a['l'],a['c']; cst=sp*0.01; n=len(c)
        st=np.r_[0,np.flatnonzero(np.diff(day))+1]; en=np.r_[st[1:],n]
        for a0,b0 in zip(st,en):
            if pd.Timestamp(day[a0]*86400,unit='s').dayofweek>=5: continue
            m=mn[a0:b0]; i0=a0+np.searchsorted(m,r0); i1=a0+np.searchsorted(m,r1); j1=a0+np.searchsorted(m,o1)
            if i1-i0<50 or j1<=i1: continue
            H,L=h[i0:i1].max(),l[i0:i1].min(); R=H-L
            if R<=0 or o[i1]>=H or o[i1]<=L: continue
            cap=min(n,i1+12*24*5)
            for side,e,sl in ((1,H,L),(-1,L,H)):
                f=None
                for k in range(i1,j1):
                    if (side>0 and h[k]>=e) or (side<0 and l[k]<=e): f=k;break
                if f is None: continue
                tp=e+side*2*R; r=None
                if (side>0 and l[f]<=sl) or (side<0 and h[f]>=sl): r=-R
                else:
                    for k in range(f+1,cap):
                        if side>0:
                            if l[k]<=sl: r=-R;break
                            if h[k]>=tp: r=2*R;break
                        else:
                            if h[k]>=sl: r=-R;break
                            if l[k]<=tp: r=2*R;break
                    if r is None: r=(c[cap-1]-e)*side
                out.append((day[a0]<17897,(r-cst)/R,(r-2*cst)/R,r/R))
    x=np.array(out); r1_=x[:,1]; t_=r1_.mean()/r1_.std()*np.sqrt(len(r1_)); h1=x[:,0]==1
    ok=t_>=3 and r1_[h1].mean()>0 and r1_[~h1].mean()>0 and x[:,2].mean()>0
    return f'n {len(r1_)} zeroCost {x[:,3].mean():+.3f} avg {r1_.mean():+.3f}R t {t_:.2f} halves {r1_[h1].mean():+.3f}/{r1_[~h1].mean():+.3f} 2x {x[:,2].mean():+.3f} {"PASS" if ok else "FAIL"}'
print('S-ASIA', run(120,600,990)); print('S-LON ', run(600,990,1380))
