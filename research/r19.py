import numpy as np, pandas as pd
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
SP={'EURJPY':1.8,'GBPJPY':2.6,'AUDUSD':1.2,'AUDJPY':1.6,'CADJPY':2.0,'CHFJPY':2.6,'EURUSD':1.0,'GBPUSD':1.4,'USDCHF':1.4,'USDJPY':1.2}
def daily(p):
    f=f'/mnt/user-data/uploads/{"FTMO-Demo2" if p in ("EURUSD","GBPUSD","USDCHF","USDJPY") else "XMGlobal-Real 29"}/{p}240.hst'
    a=pd.DataFrame(np.fromfile(f,dtype=dt,offset=148)); a['d']=pd.to_datetime(a.t,unit='s').dt.normalize()
    a.loc[a.d.dt.dayofweek==6,'d']+=pd.Timedelta(days=1)
    d=a.groupby('d').agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last')); return d[d.index>='2009-01-01']
def d2(D,cost):
    o,h,l,c=D.o.values,D.h.values,D.l.values,D.c.values; n=len(D); out=[]; i=2
    def manage(j0,side,e,sl,tp,maxd):
        risk=abs(e-sl)
        for j in range(j0,min(j0+maxd,n)):
            if side>0:
                if l[j]<=sl: return -1
                if h[j]>=tp: return 2
            else:
                if h[j]>=sl: return -1
                if l[j]<=tp: return 2
        return (c[min(j0+maxd,n)-1]-e)*side/risk
    while i<n-2:
        side=1 if l[i]>h[i-2] else (-1 if h[i]<l[i-2] else 0)
        if side:
            e=l[i] if side>0 else h[i]; sl=l[i-2] if side>0 else h[i-2]; risk=abs(e-sl); f=None
            for j in range(i+1,min(i+6,n)):
                if (side>0 and l[j]<=e) or (side<0 and h[j]>=e): f=j;break
            if f is not None and risk>0:
                if (side>0 and l[f]<=sl) or (side<0 and h[f]>=sl): r=-1
                else: r=manage(f+1,side,e,sl,e+side*2*risk,10) if f+1<n else 0
                out.append((D.index[f],r-cost/risk)); i=f+1; continue
        i+=1
    return out
allr=[]; pos=0
for p in SP:
    D=daily(p); pip=0.01 if 'JPY' in p else 0.0001; x=d2(D,2*SP[p]*pip)
    s=pd.Series([r for _,r in x],index=[d for d,_ in x]); t=s.mean()/s.std()*np.sqrt(len(s)); pos+=s.mean()>0
    print(f'{p}: {D.index[0].date()}..{D.index[-1].date()} n {len(s)} avg {s.mean():+.3f}R t {t:+.2f}'); allr.append(s)
S=pd.concat(allr); t=S.mean()/S.std()*np.sqrt(len(S)); a,b=S[S.index.year<=2017].mean(),S[S.index.year>=2018].mean()
print(f'POOLED n {len(S)} avg {S.mean():+.3f}R t {t:.2f} halves {a:+.3f}/{b:+.3f} pairs+ {pos}/10 -> {"PASS" if t>=3 and a>0 and b>0 and pos>=6 else "FAIL"}')
