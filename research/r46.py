import subprocess,io,numpy as np,pandas as pd
D=pd.concat([pd.read_csv(io.StringIO(subprocess.run(['/tmp/r46',f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',str(c)],capture_output=True,text=True).stdout),sep=' ',names='cell d n R hold'.split()).assign(p=p) for p,c in(('EURJPY',.025),('GBPJPY',.027),('AUDJPY',.024))])
rng=np.random.default_rng(46)
for c,x in D.groupby('cell'):
    N=[12,24,48,96][c//2]; rr=[2,3][c%2]; nd=x.d.nunique(); rec=x[x.d>19723].R.values*100/162.4; perday=len(x)/nd
    r=x.sort_values('d').n.values; W=[];h20=h95=0;L=[]
    for _ in range(3000):
        w=5.35;top=w;t=0;w5=None
        while t<perday*126:
            if t%30==0:k=rng.integers(0,len(r)-30)
            u=rec[rng.integers(len(rec))]; un=np.floor(max(w*.05/u,1)*10)/10
            if un*u<=.15*w: w+=un*u*r[k+t%30]
            t+=1; top=max(top,w)
            if w5 is None and t>=perday*5:w5=w
            if w>=95 or w<1.2:break
        W.append(w if w5 is None else w5);L.append(t/perday);h20+=top>=20;h95+=w>=95
    print(f'range {N*5//60}h {rr}R: {perday:.1f} trades/day, net {x.n.mean():+.3f}R t {x.n.mean()/x.n.std()*len(x)**.5:+.1f} 19-26 {x[x.d>=17897].n.mean():+.3f}, win {np.mean(x.n>0):.0%}, median hold {x.hold.median():.1f}h, min risk ${np.median(rec):.2f} | 1 week median ${np.median(W):.2f} (90%: {np.quantile(W,.9):.2f}) | $20 {h20/30:.1f}% $95 {h95/30:.1f}% | median life {np.median(L):.0f} days',flush=True)
