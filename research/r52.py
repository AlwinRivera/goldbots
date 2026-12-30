import subprocess,io,numpy as np,pandas as pd
U='/mnt/user-data/uploads/XMGlobal-Real 29/'; dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('r','<i8')])
C=dict(EURUSD=(1.1,1.06),GBPUSD=(1.1,1.27),USDCAD=(1.8,1),AUDUSD=(1.2,.65),EURJPY=(2.7,1.06),GBPJPY=(3,1.27),AUDJPY=(2.5,.65),CADJPY=(2.8,.72),CHFJPY=(3,1.15),NZDJPY=(2.6,.57)); A=[];today={}
for p,(c,bu) in C.items():
    pip=.01 if 'JPY' in p else 1e-4; q=1 if p[3:]=='USD' else 1/1.4 if p=='USDCAD' else 1/162.3
    b=np.fromfile(U+p+'5.hst',dtype=dt,offset=148); d=b['t']//86400; g=pd.DataFrame(dict(d=d,h=b['h'],l=b['l'],c=b['c'])).groupby('d').agg(h=('h','max'),l=('l','min'),c=('c','last'),n=('h','size')); g=g[g.n>150]; r=(g.h-g.l)/g.c*100; v=r.rolling(5).mean(); today[p]=(round(v.iloc[-1],2),str(pd.Timestamp(int(g.index[-1])*86400,unit='s').date())); vol=v.shift(1)
    for m in(1,2):
        D=pd.read_csv(io.StringIO(subprocess.run(['/tmp/r49b',U+p+'5.hst',str(c*pip*m),str(pip),str(q),str(bu)],capture_output=True,text=True).stdout),sep=' ',names='x d w'.split()); D=D[D.x==0].copy(); D['vol']=D.d.map(vol); D['p']=p; D['m']=m; A.append(D.dropna())
D=pd.concat(A); D['b']=pd.cut(D.vol,[0,.6,.9,1.2,1.6,2,99],labels=['<0.6','0.6-0.9','0.9-1.2','1.2-1.6','1.6-2.0','>2.0']); D.to_pickle('/tmp/r52.pkl')
for m in(1,2):
    for n,E in(('ALL PAIRS 2000-11',D[(D.d<15340)]),('ALL PAIRS 2012-26',D[D.d>=15340]),('GBPUSD all',D[D.p=='GBPUSD'])):
        print(f'\n{n}, spread x{m}')
        for b,g in E[E.m==m].groupby('b',observed=True):
            w=g.w.sort_values(); print(f'  range {b:8s} pair-days {len(g):6d} avg ${w.mean():9.2f} trimmed ${w[:-3].mean() if len(w)>10 else 0:6.2f} median ${w.median():.2f} <$1 {np.mean(w<1):.0%} >=10 {np.mean(w>=10):.1%} >=95 {(w>=95).sum()} (1 in {len(w)/max((w>=95).sum(),1):.0f}) >=1000 {(w>=1000).sum()} >=100k {(w>=1e5).sum()}')
print('\nnow (last full days in file):',today)
