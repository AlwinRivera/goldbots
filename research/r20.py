import numpy as np, pandas as pd
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
COST={'EURJPY':1.8,'GBPJPY':2.6,'AUDUSD':1.2,'AUDJPY':1.6,'CADJPY':2.0,'CHFJPY':2.6}
rows=[]
for p,sp in COST.items():
    a=np.fromfile(f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); a=a[a['t']>=1325376000-40*86400]
    t=a['t']; day=t//86400; mn=(t%86400)//60; o,h,l,c,v=a['o'],a['h'],a['l'],a['c'],a['v'].astype(float)
    cst=sp*(0.01 if 'JPY' in p else 0.0001)
    st=np.r_[0,np.flatnonzero(np.diff(day))+1]; en=np.r_[st[1:],len(day)]
    # per-day 5-min volume by clock slot for medians
    slotvol={}
    for di,(a0,b0) in enumerate(zip(st,en)):
        slotvol[di]=dict(zip(mn[a0:b0],v[a0:b0]))
    for di in range(21,len(st)):
        a0,b0=st[di],en[di]; pa,pb=st[di-1],en[di-1]
        if day[a0]<15340: continue  # 2012
        if pd.Timestamp(day[a0]*86400,unit='s').dayofweek>=5: continue
        PH,PL=h[pa:pb].max(),l[pa:pb].min(); R=PH-PL
        if R<=0: continue
        m=mn[a0:b0]; i0=a0+np.searchsorted(m,120); i1=a0+np.searchsorted(m,1380)
        if i0>=i1: continue
        if o[i0]>=PH or o[i0]<=PL: continue
        side=0
        for j in range(i0,i1):
            up,dn=h[j]>=PH,l[j]<=PL
            if up and dn: break
            if up: side=1;e=PH;sl=PL;break
            if dn: side=-1;e=PL;sl=PH;break
        if not side: continue
        tp=e+side*2*R; r=None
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
        # volume ratio
        w=range(max(a0,j-11),j+1); slots=[mn[k] for k in w]; vol=v[list(w)].sum()
        hist=[sum(slotvol[dd].get(s,np.nan) for s in slots) for dd in range(di-20,di)]
        med=np.nanmedian(hist)
        ratio=vol/med if med>0 else np.nan
        rows.append((p,day[a0],(r-cst)/R,ratio))
df=pd.DataFrame(rows,columns=['p','day','R','ratio']); df['yr']=pd.to_datetime(df.day*86400,unit='s').dt.year
def st_(s,name,base=None):
    t=s.R.mean()/s.R.std()*np.sqrt(len(s)); a,b=s[s.yr<=2018].R.mean(),s[s.yr>=2019].R.mean()
    ok='' if base is None else ('PASS' if s.R.mean()>=1.5*base and t>=3 and a>0 and b>0 else 'FAIL')
    print(f'{name:22s} n {len(s):5d} avg {s.R.mean():+.3f}R t {t:5.2f} halves {a:+.3f}/{b:+.3f} {ok}')
print(df.groupby('p').R.agg(['count','mean']).round(3))
st_(df,'K-0 unfiltered'); base=df.R.mean()
st_(df[df.ratio>=1.5],'O-HI ratio>=1.5',base); st_(df[df.ratio<1.0],'O-LO ratio<1 (contrast)',base)
st_(df[(df.ratio>=1)&(df.ratio<1.5)],'middle 1-1.5')
