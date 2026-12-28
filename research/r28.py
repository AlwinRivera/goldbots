import numpy as np, pandas as pd
src=open('/home/claude/goldbots/research/r27.py').read().split('def prep')[0]; exec(src)
MK={'AUDUSD':1.2e-4,'EURJPY':.018,'GBPJPY':.026,'AUDJPY':.016,'GOLD':.35}
def daily(v,d):   # mean per day -> mean, t, ndays
    s=pd.Series(v).groupby(d).mean().values
    return s.mean(), (s.mean()/s.std(ddof=1)*len(s)**.5 if len(s)>2 and s.std()>0 else 0), len(s)
tot=0; grosspos=0; pool=[]; rows=[]
for m,cost in MK.items():
    D=gold() if m=='GOLD' else fx(m); T=((D.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values
    o,c=D.o.values,D.c.values; n=len(c); day=T//1440; cut=(pd.Timestamp('2025-01-01' if m=='GOLD' else '2019-01-01')-pd.Timestamp('1970-01-01')).days
    ent=np.r_[T[1:],0]; hr=(ent%1440)//60; nxt=np.r_[o[1:],np.nan]; price=pd.Series(c)
    for lb in (1,3,12,48):
        mv=np.full(n,np.nan); mv[lb:]=(c[lb:]-c[:-lb])/c[:-lb]; same=np.zeros(n,bool); same[lb:]=(T[lb:]-T[:-lb])==5*lb; mv[~same]=np.nan
        sd=pd.Series(mv).rolling(288,min_periods=100).std().shift(1).values; z=mv/sd; b=np.digitize(z,[-3,-2,-1,1,2,3])
        for H in (3,6,12,24,48):
            f=np.full(n,np.nan); f[:n-H]=(c[H:]-nxt[:n-H]); okt=np.zeros(n,bool); okt[:n-H]=((T[H:]-T[:n-H])==5*H)&(ent[:n-H]-T[:n-H]==5)
            ok=okt&np.isfinite(z)&(hr>=1)&(hr<=22)&np.isfinite(f)
            fr=f/nxt; cr=cost/c   # returns; cost scaled to price
            if m!='GOLD': cr=cost/c
            I=np.flatnonzero(ok); key=hr[I]*7+b[I]; od=np.argsort(key,kind='stable'); I=I[od]; key=key[od]
            u,s=np.unique(key,return_index=True); s=np.r_[s,len(I)]
            for q,k in enumerate(u):
                J=I[s[q]:s[q+1]]; tr=J[day[J]<cut]; te=J[day[J]>=cut]
                if len(tr)<100 or len(te)<30: continue
                g,_,nd=daily(fr[tr],day[tr])
                if nd<100: continue
                tot+=1; side=1 if g>0 else -1; nt,tt,_=daily(side*fr[tr]-cr[tr],day[tr])
                if nt>0: grosspos+=1
                if nt>0 and tt>=3:
                    ho,th,ndh=daily(side*fr[te]-cr[te],day[te]); hg,_,_=daily(side*fr[te],day[te])
                    rows.append((m,k//7,lb,k%7,H,side,nt*1e4,tt,hg*1e4,ho*1e4,th,ndh)); pool.append(pd.DataFrame({'d':day[te],'r':side*fr[te]-cr[te],'s':len(rows)}))
print('states tested',tot,'| train net>0:',grosspos,'| selected (t>=3):',len(rows))
if rows:
    R=pd.DataFrame(rows,columns='mkt hour lookback bucket hold side trainNet_bp trainT holdGross_bp holdNet_bp holdT days'.split())
    print(R.round(2).sort_values('trainT',ascending=False).to_string())
    P=pd.concat(pool).groupby(['s','d']).r.mean().groupby('d').mean(); print('selected still net positive in holdout:',(R.holdNet_bp>0).sum(),'of',len(R))
    print(f'POOLED HOLDOUT net {P.mean()*1e4:+.2f} bp/trade, t {P.mean()/P.std()*len(P)**.5:+.2f}, days {len(P)}')
