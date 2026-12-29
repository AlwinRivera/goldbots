import numpy as np, pandas as pd, itertools
U='/mnt/user-data/uploads/'
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
def hst(f):
    a=np.fromfile(U+f,dtype=dt,offset=148); a=a[a['t']>=1325376000-6*86400]; return pd.DataFrame({k:a[k] for k in 'ohlc'},index=pd.to_datetime(a['t'],unit='s'))
def csv(*fs):
    d=pd.concat([pd.read_csv(U+'dev/GoldTurboScalper/data/'+f,header=None,usecols=range(6),names=['d','m','o','h','l','c']) for f in fs]); d.index=pd.to_datetime(d.d+' '+d.m,format='%Y.%m.%d %H:%M')
    return d[~d.index.duplicated()].sort_index()[['o','h','l','c']]
m1=csv('GOLD_M1_2023_2024.csv','GOLD_M1_2025.csv','GOLD_M1.csv')
gh=pd.concat([csv('GOLD_H1_2009_2014.csv','GOLD_H1_2015_2022.csv').loc['2011-12-20':'2022-12-31'],m1.resample('60min').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna().loc['2023':]])
MK={'GOLD':(gh,.35,120),'USDJPY':(hst('FTMO-Demo2/USDJPY240.hst'),.012,240),'EURJPY':(hst('XMGlobal-Real 29/EURJPY5.hst'),.018,120),'GBPJPY':(hst('XMGlobal-Real 29/GBPJPY5.hst'),.026,120),'AUDJPY':(hst('XMGlobal-Real 29/AUDJPY5.hst'),.016,120)}
def k0(D,cost,start):
    ts=D.index; D=D[ts.dayofweek<5]; day=D.index.normalize(); mn=D.index.hour*60+D.index.minute; o,h,l,c=[D[k].values for k in 'ohlc']; mn=np.asarray(mn)
    st=np.r_[0,np.flatnonzero(np.diff(day.asi8))+1]; en=np.r_[st[1:],len(D)]; res={}
    for q in range(1,len(st)):
        a,b=st[q],en[q]; pa,pb=st[q-1],en[q-1]; H,L=h[pa:pb].max(),l[pa:pb].min(); R=H-L; i0=a+np.searchsorted(mn[a:b],start); i1=a+np.searchsorted(mn[a:b],1380)
        if R<=0 or i0>=i1 or h[a:i0].max(initial=-9)>=H or l[a:i0].min(initial=9e9)<=L or not L<o[i0]<H: continue
        for j in range(i0,i1):
            u,d=h[j]>=H,l[j]<=L
            if u or d: break
        else: continue
        if u and d: r=-1.
        else:
            s=1 if u else -1; e=H if u else L; r=None
            for k in range(j+1,i1):
                if (l[k]<=e-R if s>0 else h[k]>=e+R): r=-1.;break
                if (h[k]>=e+2*R if s>0 else l[k]<=e-2*R): r=2.;break
            if r is None: r=(c[i1-1]-e)*s/R
        res[day[a]]=r-cost/R
    return pd.Series(res)
S={m:k0(*v) for m,v in MK.items()}; X=pd.DataFrame(S).loc['2012':'2026-11-20']
for m in X: s=X[m].dropna(); print(f'{m:7s} n {len(s)} avg {s.mean():+.3f}R sd {s.std():.2f} t {s.mean()/s.std()*len(s)**.5:+.1f} | 2019+ {s["2019":].mean():+.3f}')
print('daily correlation of results\n',X.corr().round(2).to_string())
def onestep(d,step=5):
    v=d.values; n=len(v); ok=ko=0; T=[]
    for s in range(0,n-260,step):
        b=hi=100.; best=pos=0.
        for i in range(s,n):
            p=v[i]
            if p<=-3 or b+p<=max(min(hi-10,100),90): ko+=1;break
            b+=p; hi=max(hi,b); 
            if p>0: pos+=p; best=max(best,p)
            if b>=110 and best<=.5*pos: ok+=1;T.append(i-s+1);break
    return ok/(ok+ko),np.median(T)/21 if T else np.nan
B={'B2 gold+USDJPY':2,'B3 +EURJPY':3,'B4 +GBPJPY':4,'B5 +AUDJPY':5}
for nm,k in B.items():
    A=X.iloc[:,:k]; tot=A.sum(axis=1,min_count=1).fillna(0); ntr=A.notna().sum().sum()/((X.index[-1]-X.index[0]).days/30.44)
    al=A.stack(); print(f'\n{nm}: {ntr:.0f} trades/month, avg {al.mean():+.3f}R')
    for r in (.5,.75,1.,1.5,2.):
        d=tot*r; m=d.groupby(d.index.to_period('M')).sum(); m2=m['2019':]; p,t=onestep(d); eq=d.cumsum(); dd=(eq-eq.cummax()).min()
        print(f'  risk {r:.2f}%: month avg {m.mean():+.2f}% (2019+ {m2.mean():+.2f}%), >=10% {np.mean(m>=10):.0%}, >=5% {np.mean(m>=5):.0%}, losing {np.mean(m<0):.0%}, worst {m.min():.1f}% | days<=-3%: {np.mean(d<=-3):.2%} | worst drawdown {dd:.0f}% | 1-Step pass {p:.0%}, median {t:.1f} months')
