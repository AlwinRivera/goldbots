import numpy as np, pandas as pd, glob
import sys
SYM=sys.argv[1] if len(sys.argv)>1 else 'NSXUSD'
fs=sorted(glob.glob(f'/tmp/nq/DAT_ASCII_{SYM}_M1_*.csv'))
df=pd.concat([pd.read_csv(f,sep=';',header=None,names=['t','o','h','l','c','v']) for f in fs])
t=pd.to_datetime(df.t,format='%Y%m%d %H%M%S')
ny=t.dt.tz_localize('Etc/GMT+5').dt.tz_convert('America/New_York').dt.tz_localize(None)
srv=ny+pd.Timedelta(hours=7)
day=((srv.dt.normalize()-pd.Timestamp('1970-01-01')).dt.days).values; mn=(srv.dt.hour*60+srv.dt.minute).values
dow=srv.dt.dayofweek.values; o,h,l,c=[df[k].values for k in 'ohlc']; n=len(c)
SPR=float(sys.argv[2])*2 if len(sys.argv)>2 else 0.000054*2
st=np.r_[0,np.flatnonzero(np.diff(day))+1]; en=np.r_[st[1:],n]
res={'A':[],'B':[]}
for di in range(1,len(st)):
    a0,b0=st[di],en[di]; pa,pb=st[di-1],en[di-1]
    if dow[a0]>=5 or b0-a0<300 or pb-pa<300: continue
    PH,PL=h[pa:pb].max(),l[pa:pb].min(); R=PH-PL
    m=mn[a0:b0]; i0=a0+np.searchsorted(m,120); i1=a0+np.searchsorted(m,1380)
    if i0>=i1: continue
    if h[a0:i0].max(initial=-1e18)>=PH or l[a0:i0].min(initial=1e18)<=PL or o[i0]>=PH or o[i0]<=PL: continue
    cost=SPR*o[i0]; yr=pd.Timestamp(day[a0]*86400,unit='s').year
    # A
    j=None
    for k in range(i0,i1):
        up,dn=h[k]>=PH,l[k]<=PL
        if up and dn: break
        if up or dn: j=k; break
    if j is not None:
        side=1 if h[j]>=PH else -1; e=PH if side>0 else PL; sl=PL if side>0 else PH; tp=e+side*2*R; r=None
        if (side>0 and l[j]<=sl) or (side<0 and h[j]>=sl): r=-R
        else:
            for k in range(j+1,i1):
                if side>0:
                    if l[k]<=sl: r=-R;break
                    if h[k]>=tp: r=2*R;break
                else:
                    if h[k]>=sl: r=-R;break
                    if l[k]<=tp: r=2*R;break
            if r is None: r=(c[i1-1]-e)*side
        res['A'].append((yr,(r-cost)/R,(r-2*cost)/R))
    # B
    for side,e,sl in ((1,PH,PL),(-1,PL,PH)):
        f=None
        for k in range(i0,i1):
            if (side>0 and h[k]>=e) or (side<0 and l[k]<=e): f=k;break
        if f is None: continue
        tp=e+side*2*R; r=None; kend=min(n,f+1440*10)
        if (side>0 and l[f]<=sl) or (side<0 and h[f]>=sl): r=-R; k=f
        else:
            for k in range(f+1,kend):
                if side>0:
                    if l[k]<=sl: r=-R;break
                    if h[k]>=tp: r=2*R;break
                else:
                    if h[k]>=sl: r=-R;break
                    if l[k]<=tp: r=2*R;break
            if r is None: r=(c[kend-1]-e)*side; k=kend-1
        nights=max(0,day[k]-day[f]); fin=0.015*nights
        res['B'].append((yr,(r-cost)/R-fin,(r-2*cost)/R-fin))
for kk,v in res.items():
    x=np.array(v); r1=x[:,1]; t_=r1.mean()/r1.std()*np.sqrt(len(r1)); h1=x[:,0]<=2016
    ok=t_>=2 and r1[h1].mean()>0 and r1[~h1].mean()>0 and x[:,2].mean()>0
    yrs={int(y):round(r1[x[:,0]==y].mean(),3) for y in np.unique(x[:,0])}
    print(f'{kk}: n {len(r1)} avg {r1.mean():+.3f}R t {t_:.2f} halves {r1[h1].mean():+.3f}/{r1[~h1].mean():+.3f} 2x {x[:,2].mean():+.3f} {"PASS" if ok else "FAIL"} by year {yrs}')
