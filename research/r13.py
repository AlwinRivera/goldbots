import numpy as np, struct, pandas as pd
def hst(p):
    b=open(p,'rb').read(); rec=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
    a=np.frombuffer(b[148:148+(len(b)-148)//60*60],dtype=rec)
    df=pd.DataFrame({'t':pd.to_datetime(a['t'],unit='s'),'o':a['o'],'h':a['h'],'l':a['l'],'c':a['c']}); return df
def k0(df,cost,k=2.0):
    df=df.copy(); df['d']=df.t.dt.normalize(); df['hr']=df.t.dt.hour
    days=list(df.groupby('d')); out=[]
    for i in range(1,len(days)):
        yd=days[i-1][1]; td=days[i][1]
        if len(yd)<4 or len(td)<4: continue
        H,L=yd.h.max(),yd.l.min(); R=H-L
        if R<=0: continue
        first=td[td.hr<4]
        if len(first) and (first.h.max()>=H or first.l.min()<=L): continue
        rest=td[td.hr>=4]; side=0
        for j,(idx,b) in enumerate(rest.iterrows()):
            up=b.h>=H; dn=b.l<=L
            if up and dn: side=9; break
            if up: side=1; e=H; break
            if dn: side=-1; e=L; break
        if side==0: continue
        if side==9: out.append((days[i][0],-1-cost/R)); continue
        sl=L if side>0 else H; tp=e+side*k*R; r=None
        for jj,(idx,b) in enumerate(rest.iloc[j:].iterrows()):
            hs=(b.l<=sl) if side>0 else (b.h>=sl); ht=(b.h>=tp) if side>0 else (b.l<=tp)
            if hs: r=-1;break
            if ht and jj>0: r=k;break
        if r is None: r=(rest.c.iloc[-1]-e)*side/R
        out.append((days[i][0],r-cost/R))
    return pd.DataFrame(out,columns=['d','R'])
def rep(name,x,cost2):
    r=x.R.values; n=len(r); t=r.mean()/r.std()*np.sqrt(n); h=n//2; yrs=x.groupby(x.d.dt.year).R.sum()
    print(f'{name:8s} n={n:5d} ({x.d.min().year}-{x.d.max().year}) avgR={r.mean():+.3f} t={t:5.2f} halves {r[:h].mean():+.3f}/{r[h:].mean():+.3f} yrs+ {(yrs>0).mean():.0%} 2xcost {cost2:+.3f}',flush=True)
# sanity: gold H4 from M1 2023-26 + H1 2009-22
z=np.load('/home/claude/scalp/m1.npz'); D='/mnt/user-data/uploads/dev/GoldTurboScalper/data/'
def ldh1(f):
    a=np.genfromtxt(D+f,delimiter=',',dtype=None,encoding=None)
    return pd.DataFrame({'t':pd.to_datetime([x[0]+' '+x[1] for x in a],format='%Y.%m.%d %H:%M'),'o':[x[2] for x in a],'h':[x[3] for x in a],'l':[x[4] for x in a],'c':[x[5] for x in a]})
g=pd.concat([ldh1('GOLD_H1_2015_2022.csv')])
m=pd.DataFrame({'t':pd.to_datetime(z['day'].astype(str))+pd.to_timedelta(z['hm'],unit='m'),'o':z['o'],'h':z['h'],'l':z['l'],'c':z['c']})
g=pd.concat([g,m]); g4=g.set_index('t').resample('4h').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna().reset_index()
x=k0(g4,0.5); rep('GOLD',x,(x.R-0.5/1).mean())
res={}
for s,pip in [('EURUSD',0.0001),('GBPUSD',0.0001),('USDJPY',0.01),('USDCHF',0.0001)]:
    df=hst(f'/mnt/user-data/uploads/FTMO-Demo2/{s}240.hst'); x=k0(df,pip); x2=k0(df,2*pip); res[s]=x; rep(s,x,x2.R.mean())
pd.to_pickle(res,'fx_k0.pkl')
