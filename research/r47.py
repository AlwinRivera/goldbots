import subprocess,io,numpy as np,pandas as pd
C=dict(EURUSD=1.1,GBPUSD=1.6,USDCAD=1.8,AUDUSD=1.2,EURJPY=2.7,GBPJPY=3.0,AUDJPY=2.5,CADJPY=2.8,CHFJPY=3.0,NZDJPY=2.6)
def g(x,p,c,n): return pd.read_csv(io.StringIO(subprocess.run([x,f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',str(c*(.01 if 'JPY' in p else 1e-4))],capture_output=True,text=True).stdout),sep=' ',names=n)
for p,c in C.items():
    x=g('/tmp/r46b',p,c,'cell d n R hold'.split()); x=x[x.cell==6]; y=g('/tmp/r47b',p,c,'m d n c'.split())
    q=1 if p[3:]=='USD' else 1.4 if p=='USDCAD' else 162.3; r=x[x.d>19723].R.median()*100/q
    print(f'{p} fireworks: net {x.n.mean():+.3f}R 19-26 {x[x.d>=17897].n.mean():+.3f} {len(x)/x.d.nunique():.1f}/day min risk ${r:.2f} hold {x.hold.median():.0f}h | always-in momentum {y[y.m==0].n.mean():+.3f} (19-26 {y[(y.m==0)&(y.d>=17897)].n.mean():+.3f}) reversal {y[y.m==1].n.mean():+.3f} cost {y[y.m==0].c.mean():.3f}/{y[y.m==1].c.mean():.3f}',flush=True)
