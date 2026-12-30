import subprocess,io,numpy as np,pandas as pd
C=dict(GBPUSD=(1.1,1.27),EURUSD=(1.0,1.06),GBPJPY=(3,1.27),EURJPY=(2.7,1.06)); A=[]
for p,(c,bu) in C.items():
    pip=.01 if 'JPY' in p else 1e-4; q=1 if p[3:]=='USD' else 1/162.3
    for m in(1,3):
        D=pd.read_csv(io.StringIO(subprocess.run(['/tmp/r53',f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',str(c*pip*m),str(pip),str(q),str(bu)],capture_output=True,text=True).stdout),sep=' ',names='x d w'.split()); A.append(D[D.x.isin([0,1,8,9])].assign(p=p,m=m))
D=pd.concat(A); t=pd.to_datetime(D.d*86400,unit='s'); D['nf']=(t.dt.dayofweek==4)&(t.dt.day<=7)&~((t.dt.month==1)&(t.dt.day<=3)); N={0:'5p/8h',1:'5p/1h',8:'20p/8h',9:'20p/1h'}
def s(g): w=g.w.sort_values(); return f'{len(w):6d} days avg ${w.mean():.2f} trimmed ${w[:-3].mean():.2f} median ${w.median():.2f} >=10 {np.mean(w>=10):.1%} >=20 {np.mean(w>=20):.1%} >=95 {(w>=95).sum()} max ${w.max():,.0f}'
for m in(1,3):
    for x in N:
        g=D[(D.m==m)&(D.x==x)]; print(f'spread x{m} {N[x]}\n   jobs day {s(g[g.nf])}\n   other    {s(g[~g.nf])}\n   jobs 2000-11 trimmed ${g[g.nf&(g.d<15340)].w.sort_values()[:-3].mean():.2f} 2012-26 ${g[g.nf&(g.d>=15340)].w.sort_values()[:-3].mean():.2f} | GBPUSD jobs {s(g[g.nf&(g.p=="GBPUSD")])}')
