import numpy as np, pandas as pd, itertools
U='/mnt/user-data/uploads/'
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
def fx(p):
    a=np.fromfile(f'{U}XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); a=a[a['t']>=1325376000]
    return pd.DataFrame({k:a[k] for k in 'ohlc'},index=pd.to_datetime(a['t'],unit='s'))
def gold():
    D=f'{U}dev/GoldTurboScalper/data/'
    d=pd.concat([pd.read_csv(D+f,header=None,usecols=range(6),names=['d','m','o','h','l','c']) for f in ('GOLD_M1_2023_2024.csv','GOLD_M1_2025.csv','GOLD_M1.csv')])
    d.index=pd.to_datetime(d.d+' '+d.m,format='%Y.%m.%d %H:%M'); d=d[~d.index.duplicated()].sort_index()
    return d[['o','h','l','c']].resample('5min').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna()
def prep(D):
    ny=(D.index-pd.Timedelta(hours=7)); utc=ny.tz_localize('America/New_York',ambiguous=True,nonexistent='shift_forward').tz_convert('UTC')
    win=np.asarray((utc.hour>=7)&(utc.hour<16)); day=np.asarray(ny.normalize().asi8)
    M=D.resample('60min').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna()
    e20,e50=M.c.ewm(span=20,adjust=False).mean(),M.c.ewm(span=50,adjust=False).mean()
    hh,ll=M.h.rolling(8).max(),M.l.rolling(8).min()
    up=(M.c>e20)&(e20>e50)&(e20>e20.shift(4))&(hh>hh.shift(8))&(ll>ll.shift(8))
    dn=(M.c<e20)&(e20<e50)&(e20<e20.shift(4))&(hh<hh.shift(8))&(ll<ll.shift(8))
    b=pd.Series(up.astype(int)-dn.astype(int)); b.index=b.index+pd.Timedelta(minutes=60)   # known only once the M15 bar has closed
    bias=b.reindex(D.index+pd.Timedelta(minutes=15),method='ffill').fillna(0).values.astype(int)   # M5 signal bar closes 5 min after its stamp
    return win,day,bias
def run(D,P,cost,maxstop,be,strict):
    win,day,bias=P; o,h,l,c=[D[k].values for k in 'ohlc']; n=len(c); T=D.index.asi8
    e20=D.c.ewm(span=20,adjust=False).mean().values; e50=D.c.ewm(span=50,adjust=False).mean().values
    body=np.abs(c-o); po,pc=np.r_[o[0],o[:-1]],np.r_[c[0],c[:-1]]; rg=np.maximum(h-l,1e-12)
    bull=((c>o)&(pc<po)&(c>=po)&(o<=pc))|((np.minimum(o,c)-l>=2*body)&(c>=l+rg*2/3))
    bear=((c<o)&(pc>po)&(c<=po)&(o>=pc))|((h-np.maximum(o,c)>=2*body)&(c<=l+rg/3))
    L=(bias>0)&(l<=e20)&(c>e20)&(c>e50); S=(bias<0)&(h>=e20)&(c<e20)&(c<e50)
    if strict: L&=bull; S&=bear
    idx=np.flatnonzero((L|S)&win); out=[]; busy=-1; cd=None; losses=0; done=False
    for i in idx:
        if i<60 or i+1>=n or i<busy: continue
        if day[i]!=cd: cd=day[i]; losses=0; done=False
        if done: continue
        s=1 if L[i] else -1; e=o[i+1]; sl=l[i-5:i+1].min() if s>0 else h[i-5:i+1].max(); risk=(e-sl)*s
        if risk<maxstop*.6 or risk>maxstop: continue
        tp=e+s*2*risk; stop=sl; r=None; j=i+1; end=min(n,i+1+96)
        for j in range(i+1,end):
            if (s>0 and l[j]<=stop) or (s<0 and h[j]>=stop):
                px=stop if j==i+1 else (min(stop,o[j]) if s>0 else max(stop,o[j])); r=(px-e)*s; break
            if (s>0 and h[j]>=tp) or (s<0 and l[j]<=tp): r=2*risk; break
            if be and ((s>0 and h[j]>=e+risk) or (s<0 and l[j]<=e-risk)): stop=e
        if r is None: r=(c[j]-e)*s
        out.append((T[i],r,risk)); busy=j+1
        net=r-cost
        if r>=2*risk-1e-12: done=True
        losses=losses+1 if net<0 else 0
        if losses>=2: done=True
    return np.array(out,dtype=float)
MK={'AUDUSD':(1.2e-4,25e-4),'EURJPY':(.018,.25),'GBPJPY':(.026,.25),'AUDJPY':(.016,.25)}
for m,(cost,ms) in MK.items():
    D=fx(m).resample('15min').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); P=prep(D); print(m,D.index[0].date(),D.index[-1].date(),'bars',len(D))
    for be,strict in itertools.product([1,0],[1,0]):
        x=run(D,P,cost,ms,be,strict); t0,r,risk=x.T; g=r/risk; a=(r-cost)/risk; b=(r-2*cost)/risk; lo=(r-.3*cost)/risk
        half=t0<np.median(D.index.asi8); t=a.mean()/a.std()*len(a)**.5
        ok=t>=3 and a[half].mean()>0 and a[~half].mean()>0 and b.mean()>0
        print(f'  {"BE" if be else "noBE"} {"strict" if strict else "loose "} n {len(a):5d} full-win {np.mean(g>1.99):.0%} zero {g.mean():+.3f} (t {g.mean()/g.std()*len(g)**.5:+.1f}) low-cost {lo.mean():+.3f} XM {a.mean():+.3f} t {t:+.1f} halves {a[half].mean():+.3f}/{a[~half].mean():+.3f} 2x {b.mean():+.3f} medstop {np.median(risk):.4g} {"PASS" if ok else "FAIL"}',flush=True)
