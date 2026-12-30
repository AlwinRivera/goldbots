import subprocess,io,pandas as pd,numpy as np
C=dict(EURUSD=1.1,GBPUSD=1.6,USDCAD=1.8,AUDUSD=1.2,EURJPY=1.8,GBPJPY=2.6,AUDJPY=1.6,CADJPY=2.8,CHFJPY=3.0,NZDJPY=2.4)
nm=lambda c:f"N{[24,48][c//24]} k{[2,2.5,3][c%24//8]} s{[1,2][c%8//4]} min{[0,6][c%4//2]} {'AB'[c%2]}"
t=lambda x:x.mean()/x.std()*len(x)**.5
tot=0
for p,c in C.items():
    o=subprocess.run(['/tmp/r42',f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst','0.01' if 'JPY' in p else '0.0001'],capture_output=True,text=True).stdout
    D=pd.read_csv(io.StringIO(o),sep=' ',names=['cell','d','g']); H=D.d>=17897
    tr=D[~H].groupby('cell').g.agg(['mean','std','size']); tr=tr[tr['size']>=200]; best=((tr['mean']-c)/tr['std']*tr['size']**.5).idxmax(); braw=((tr['mean']-.8)/tr['std']*tr['size']**.5).idxmax()
    for lab,b,cc in(('XM',best,c),('raw 0.8',braw,.8)):
        i=D[(D.cell==b)&~H].g; h=D[(D.cell==b)&H].g
        print(f'{p} {lab:8s}{nm(b):22s} train gross {i.mean():+.2f} net {i.mean()-cc:+.2f} | HOLDOUT n {len(h):5d} win {np.mean(h>0):.0%} gross {h.mean():+.2f}p net {h.mean()-cc:+.2f}p t {t(h-cc):+.1f}')
    g=D[H].groupby('cell').g.mean(); tot+=(g>c).sum(); print(f'     all 48 cells in holdout: gross avg {g.mean():+.2f}p, max {g.max():+.2f}p, cells beating XM spread {(g>c).sum()}, beating 0.8p {(g>.8).sum()}')
print('cells beating XM cost in holdout:',tot,'of 480')
