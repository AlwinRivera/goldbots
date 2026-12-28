import numpy as np, pandas as pd, itertools
g={}; exec(open('/home/claude/goldbots/research/r27.py').read().split('def prep')[0],g)
MK={'EURJPY':.018,'GBPJPY':.026,'AUDJPY':.016,'AUDUSD':1.2e-4,'GOLD':.35}
def trades(D,cost,k,bias,entry='mid'):
    T=((D.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values; o,h,l,c=[D[x].values for x in 'ohlc']; day=T//1440; mn=T%1440; out=[]
    st=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]
    for a,b in zip(st[:-1],st[1:]):
        m=mn[a:b]; w0,w1,x1,l0,l1=[a+np.searchsorted(m,q) for q in (1020,1080,1380,600,990)]
        if w1-w0<3 or l1-l0<3: continue
        LH,LL=h[l0:l1].max(),l[l0:l1].min()
        for i in range(w0+2,w1):
            s=1 if l[i]>h[i-2] else -1 if h[i]<l[i-2] else 0
            if not s: continue
            if bias:
                up,dn=h[l1:i+1].max()>LH,l[l1:i+1].min()<LL
                if up==dn or (s==1 and not dn) or (s==-1 and not up): continue
            e=(l[i]+h[i-2])/2 if s==1 else (h[i]+l[i-2])/2; sl=min(l[i-2],l[i-1]) if s==1 else max(h[i-2],h[i-1]); risk=(e-sl)*s
            if risk<5*cost: continue
            f=next((j for j in range(i+1,w1) if (l[j]<=e if s==1 else h[j]>=e)),None)
            if f is None: continue
            tp=e+s*k*risk; r=None
            if (l[f]<=sl if s==1 else h[f]>=sl): r=-risk
            else:
                for j in range(f+1,x1):
                    if (l[j]<=sl if s==1 else h[j]>=sl): r=-risk;break
                    if (h[j]>=tp if s==1 else l[j]<=tp): r=k*risk;break
                if r is None: r=(c[x1-1]-e)*s
            out.append((r-cost)/risk); break
    return np.array(out),len(st)/5/52
rng=np.random.default_rng(7); N=20000
def odds(x,f,start,tg,nmax):
    w=np.full(N,start); hit=np.zeros(N,bool)
    for _ in range(nmax):
        on=~hit&(w>=.5)
        if not on.any(): break
        need=(tg-w)/max(x.max(),1e-9)                      # never stake more than needed to land on the target
        w=np.where(on,w+np.minimum(w*f,np.maximum(need,0))*np.maximum(x[rng.integers(0,len(x),N)],-1.0 if f==1 else -9),w); w=np.maximum(w,0); hit|=w>=tg*.995
    return hit.mean()
rows=[]
for m,cost in MK.items():
    D=g['gold']() if m=='GOLD' else g['fx'](m)
    for bias,k in itertools.product((0,1),(2,3,5)):
        x,wk=trades(D,cost,k,bias)
        if len(x)<100: print(m,bias,k,'only',len(x),'trades'); continue
        for f in (.2,.35,.5,1.): rows.append((m,'sweep' if bias else 'any',k,f,len(x),len(x)/wk/5 if 0 else len(x)/(len(D)/288/5),x.mean(),(x>0).mean(),odds(x,f,5.35,10.7,200),odds(x,f,5.35,20,200),odds(x,f,5.35,95,200)))
R=pd.DataFrame(rows,columns='mkt bias R bet n perWeek avgR win p10 p20 p95'.split()).round(3)
print('fair game: $10.70 50% | $20 27% | $95 5.6%'); print(R.sort_values('p95',ascending=False).head(14).to_string(index=False)); print(R.groupby(['mkt','bias','R'])[['n','perWeek','avgR','win']].first().to_string())
