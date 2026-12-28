import numpy as np, pandas as pd
s=open('/home/claude/goldbots/research/r27.py').read().split('def prep')[0].replace("a[a['t']>=1325376000]","a[a['t']>=946684800]"); g={}; exec(s,g); D=g['fx']('AUDUSD')
T=((D.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values; o,h,l,c=[D[k].values for k in 'ohlc']; n=len(c); ST=((2,12,48),(3,12,12),(6,3,24),(6,3,12),(1,3,48),(2,3,48))
hold=np.zeros(n,int); Z={}
for lb in (3,12):
    mv=np.full(n,np.nan); mv[lb:]=(c[lb:]-c[:-lb])/c[:-lb]; bad=np.ones(n,bool); bad[lb:]=(T[lb:]-T[:-lb])!=5*lb; mv[bad]=np.nan
    Z[lb]=mv/pd.Series(mv).rolling(288,min_periods=100).std().shift(1).values
hr=((T+5)%1440)//60
for hr0,lb,H in ST: hold=np.where((hr==hr0)&(Z[lb]>=-2)&(Z[lb]<-1),np.maximum(hold,H),hold)
def run(delay,stop=None):
    out=[]; free=0; i=0
    for i in np.flatnonzero(hold):
        if i<free: continue
        H=hold[i]; e=i+1+delay; x=e+H-1
        if x>=n or T[x]-T[i]!=5*(x-i): continue
        p=o[e]; q=c[x]
        if stop:
            k=np.flatnonzero(l[e:x+1]<=p-stop)
            if len(k): q=min(p-stop,o[e+k[0]]) if k[0] else p-stop; x=e+k[0]
        out.append((T[i],q-p,hr[i],H)); free=x
    return pd.DataFrame(out,columns=['t','g','hr','H'])
def st(v): return f'{v.mean()*1e4:+.2f}p t{v.mean()/v.std()*len(v)**.5:+.1f}'
base={}
yrs=D.index.year.values
for H in (12,24,48):
    f=np.full(n,np.nan); f[:n-H-1]=c[H+1:]-o[2:n-H+1]; good=np.zeros(n,bool); good[:n-H-1]=(T[H+1:]-T[:n-H-1])==5*(H+1)
    q=pd.Series(f[good]).groupby([yrs[good],hr[good]]).mean(); base.update({(y,a,H):v for (y,a),v in q.items()})
for nm,X in (('5-min late',run(1)),('15-min late',run(3)),('5-min late + 40-pip stop',run(1,.0040))):
    y=pd.to_datetime(X.t*60,unit='s').dt.year; X['b']=[base[(a,b,c_)] for a,b,c_ in zip(y,X.hr,X.H)]; print('==',nm)
    for p,m in (('2000-11',y<=2011),('2012-18',(y>2011)&(y<=2018)),('2019-26',y>=2019),('2023-26',y>=2023)):
        q=X[m]; print(f'  {p} n {len(q):4d} gross {st(q.g)} | 1.2 {st(q.g-1.2e-4)} | 1.6 {st(q.g-1.6e-4)} | 2.0 {st(q.g-2e-4)} | 2.5 {st(q.g-2.5e-4)} | drift-adj@1.2 {st(q.g-q.b-1.2e-4)} | sd {q.g.std()*1e4:.0f}p win {np.mean(q.g>1.2e-4):.0%}')
    if nm=='5-min late':
        print('  yearly net @1.2 (pips/trade):',((X.g-1.2e-4)*1e4).groupby(y).mean().round(1).to_dict())
        cu=((X.g-1.2e-4)*1e4)[y>=2019].cumsum(); print('  2019-26 total',round(cu.iloc[-1]),'pips, worst drawdown',round((cu-cu.cummax()).min()),'pips')
