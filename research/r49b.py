import subprocess,io,numpy as np,pandas as pd
C=dict(EURUSD=(1.1,1.06),GBPUSD=(1.1,1.27),USDCAD=(1.8,1),AUDUSD=(1.2,.65),EURJPY=(2.7,1.06),GBPJPY=(3,1.27),AUDJPY=(2.5,.65),CADJPY=(2.8,.72),CHFJPY=(3,1.15),NZDJPY=(2.6,.57)); A=[]
for p,(c,bu) in C.items():
    pip=.01 if 'JPY' in p else 1e-4; q=1 if p[3:]=='USD' else 1/1.4 if p=='USDCAD' else 1/162.3
    A.append(pd.read_csv(io.StringIO(subprocess.run(['/tmp/r49b',f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',str(c*pip),str(pip),str(q),str(bu)],capture_output=True,text=True).stdout),sep=' ',names='x d w'.split()).assign(p=p))
D=pd.concat(A); print(len(D)//16,'pair-days')
for x,g in D.groupby('x'):
    w=g.w; m=g.loc[w.idxmax()] if g.index.is_unique else g.iloc[w.values.argmax()]
    print(f'trail {[5,10,20,40][x//4]}p bet {[50,80][x%4//2]}% entry {["8h","1h"][x%2]}: median ${w.median():.2f} under $1 {np.mean(w<1):.0%} | >=$10 {np.mean(w>=10):.1%} >=$95 {np.sum(w>=95)} >=$1000 {np.sum(w>=1000)} >=$100k {np.sum(w>=1e5)} | best ${m.w:,.0f} {m.p} {pd.Timestamp(int(m.d)*86400,unit="s").date()}')
import collections
T=D.d%1; D['dt']=pd.to_datetime(D.d*86400,unit='s')
big=D[D.w>=1e4].groupby('dt').agg(best=('w','max'),pairs=('p',lambda s:','.join(sorted(set(s))))).sort_values('best',ascending=False); print('days that reached $10k in any cell:',len(big)); print(big.head(15))
y=D[(D.dt.dt.month==12)&(D.dt.dt.day==31)]; print('Dec 31 only:',len(y)//16,'pair-days, best $%.0f, >=$10 %.1f%%, >=$95 %d'%(y.w.max(),100*np.mean(y.w>=10),(y.w>=95).sum()))
print('days in sample',D.d.nunique())
