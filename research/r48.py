import subprocess,io,heapq,numpy as np,pandas as pd
C=dict(GBPJPY=.030,EURJPY=.027,GBPUSD=1.1e-4,AUDJPY=.025,EURUSD=1e-4,CADJPY=.028)
D=pd.concat([pd.read_csv(io.StringIO(subprocess.run(['/tmp/r48',f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',str(c)],capture_output=True,text=True).stdout),sep=' ',names='t x n R'.split()).assign(q=1. if p[3:]=='USD' else 1/162.3) for p,c in C.items()]).sort_values('t')
D['d']=D.t//86400; D=D[D.t%86400<18*3600]; G=[g[['t','x','n','R','q']].values for _,g in D.groupby('d')]; print(len(G),'days, triggers/day',np.mean([len(g) for g in G]))
for cap in(.6,.9):
    for rk in(.05,.10,.20,.30,.50):
        W=[]
        for g in G:
            w=5.35;op=[];used=0
            for t,x,n,R,q in g:
                while op and op[0][0]<=t: _,ri,pl=heapq.heappop(op); w+=pl; used-=ri
                m=R*q*100; lots=min(max(np.floor(w*rk/m*10+1e-9)/10,1),1000)*1. if m>0 else 0; ri=lots*m
                if w<=0 or ri>max(rk,.15)*w*1.0001 or used+ri>cap*w: continue
                heapq.heappush(op,(x,ri,ri*n)); used+=ri
            for _,ri,pl in op: w+=pl
            W.append(max(w,0))
        W=np.array(W); print(f'cap {cap:.0%} risk {rk:.0%}: median ${np.median(W):.2f}, under $1 {np.mean(W<1):.0%}, >=$10 {np.mean(W>=10):.1%}, >=$20 {np.mean(W>=20):.1%}, >=$95 {np.mean(W>=95):.2%}, >=$1000 {np.mean(W>=1000):.2%}, best day ever ${W.max():.0f}',flush=True)
