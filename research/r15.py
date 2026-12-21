import numpy as np, pandas as pd
exec(open('/home/claude/r13/r13.py').read().split('def k0(')[0])
D='/mnt/user-data/uploads/dev/GoldTurboScalper/data/'
def ldh1(f):
    a=np.genfromtxt(D+f,delimiter=',',dtype=None,encoding=None)
    return pd.DataFrame({'t':pd.to_datetime([x[0]+' '+x[1] for x in a],format='%Y.%m.%d %H:%M'),'o':[x[2] for x in a],'h':[x[3] for x in a],'l':[x[4] for x in a],'c':[x[5] for x in a]})
z=np.load('/home/claude/scalp/m1.npz')
g=pd.concat([ldh1('GOLD_H1_2009_2014.csv'),ldh1('GOLD_H1_2015_2022.csv'),pd.DataFrame({'t':pd.to_datetime(z['day'].astype(str))+pd.to_timedelta(z['hm'],unit='m'),'o':z['o'],'h':z['h'],'l':z['l'],'c':z['c']})])
mk={'GOLD':(g,0.5),'USDJPY':(hst('/mnt/user-data/uploads/FTMO-Demo2/USDJPY240.hst'),0.01),
    'EURJPY':(hst('/mnt/user-data/uploads/XMGlobal-Real 29/EURJPY240.hst'),0.01),'GBPJPY':(hst('/mnt/user-data/uploads/XMGlobal-Real 29/GBPJPY240.hst'),0.01)}
allr=[]
for name,(df,cost) in mk.items():
    d=df.set_index('t').resample('1D').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna()
    d=d[d.index>='2009-01-01']
    sma=d.c.rolling(25).mean(); dev=(d.c-sma)/sma; zz=dev/dev.rolling(250).std()
    tr=np.maximum(d.h-d.l,np.maximum(abs(d.h-d.c.shift()),abs(d.l-d.c.shift()))); atr=tr.rolling(20).mean()
    O,H,L,C=d.o.values,d.h.values,d.l.values,d.c.values; S=sma.values; Z=zz.values; A=atr.values; idx=d.index
    i=260
    while i<len(d)-6:
        side=1 if Z[i]<=-2 else (-1 if Z[i]>=2 else 0)
        if side==0 or np.isnan(A[i]): i+=1; continue
        e=O[i+1]; stop=e-side*2*A[i]; r=None; j=i+1
        for j in range(i+1,min(i+6,len(d))):
            if (side>0 and L[j]<=stop) or (side<0 and H[j]>=stop): r=-1.0; break
            if (C[j]-S[j])*side>=0 or j==i+5: r=(C[j]-e)*side/(2*A[i]); break
        if r is None: break
        allr.append((name,idx[i],side,r-cost/(2*A[i]),r-2*cost/(2*A[i]))); i=j+1
t=pd.DataFrame(allr,columns=['m','d','side','R','R2']).sort_values('d')
def rep(x,lab):
    r=x.R.values; n=len(r); tt=r.mean()/r.std()*np.sqrt(n) if n>2 else 0; h=n//2
    print(f'{lab:28s} n={n:4d} avgR={r.mean():+.3f} t={tt:5.2f} halves {r[:h].mean():+.3f}/{r[h:].mean():+.3f} 2xcost {x.R2.mean():+.3f}')
for m in mk: rep(t[t.m==m],m+' both'); rep(t[(t.m==m)&(t.side>0)],m+' long-only')
rep(t,'POOLED both'); rep(t[t.side>0],'POOLED long-only')
