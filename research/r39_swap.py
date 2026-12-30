# What the swap rates stored in XM's symbols.raw would do to the live yen breakout, IF they are really charged. Points/night, today's rates.
import pandas as pd, numpy as np
SW={'EURJPY':(-3.87,-22.42),'GBPJPY':(3.09,-40.51),'AUDJPY':(4.64,-16.59)}; C={'EURJPY':.018,'GBPJPY':.026,'AUDJPY':.016}; A=[]
for p in SW:
    x=pd.read_csv(f'/tmp/dur_{p}.txt',sep=' ',names='s R d S r f h'.split()); x=x[(x.d>=15340)&x.S.isin([10,14,18])]
    n=x.h/24   # swap nights ~ calendar days (Wednesday counts triple)
    x['net']=x.r-C[p]/x.R; x['sw']=np.where(x.s>0,SW[p][0],SW[p][1])*.001*n/x.R; x['p']=p; A.append(x)
    for s,nm in((1,'buy'),(-1,'sell')): y=x[x.s==s]; print(p,nm,f'before swap {y.net.mean():+.3f}R swap {y.sw.mean():+.3f}R after {(y.net+y.sw).mean():+.3f}R')
a=pd.concat(A); print(f'ALL before {a.net.mean():+.3f}R after {(a.net+a.sw).mean():+.3f}R')
b=a[a.d>=17897]; print(f'2019-26 before {b.net.mean():+.3f}R after {(b.net+b.sw).mean():+.3f}R')
