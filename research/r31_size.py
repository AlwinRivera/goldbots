# growth of the live mode (Round 21 B, EURJPY+GBPJPY) by bet size, 2000-2026 trades
import numpy as np
s=open('/home/claude/goldbots/research/r21.py').read().split("for k,v in out.items()")[0].replace("a[a['t']>=1325376000-5*86400]","a[a['t']>=946684800-5*86400]").replace('day[a0]<15340','day[a0]<10957').replace(",'AUDJPY':1.6","")
g={}; exec(s,g); R=np.array([q[2] for q in g['out']['B']]); d=np.array([q[1] for q in g['out']['B']])
rec=R[d>=15340]; print(f'all 2000-26 n {len(R)} avg {R.mean():+.3f}R sd {R.std():.2f} t {R.mean()/R.std()*len(R)**.5:.2f}; 2012-26 avg {rec.mean():+.3f}R; trades/month {len(R)/27/12:.0f}')
print('Kelly bet: all',f'{R.mean()/R.var():.1%}','| 2012-26',f'{rec.mean()/rec.var():.1%}')
rng=np.random.default_rng(1); 
for nm,x in (('all',R),('2012-26',rec)):
    for f in (.01,.02,.05,.10,.12,.15,.25):
        W=np.prod(np.maximum(1+f*x[rng.integers(0,len(x),(20000,120))],0),axis=1)   # 120 trades
        print(f'{nm:8s} bet {f:4.0%}: median after 120 trades x{np.median(W):.2f}, chance ahead {np.mean(W>1):.0%}, chance down >50% {np.mean(W<.5):.0%}')
a,b=[np.fromfile(f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',dtype=g['dt'],offset=148)[-60*288:] for p in ('EURJPY','GBPJPY')]
for p,q in (('EURJPY',a),('GBPJPY',b)):
    dd=q['t']//86400; rg=[q['h'][dd==k].max()-q['l'][dd==k].min() for k in np.unique(dd) if (dd==k).sum()>200]; m=np.median(rg); print(p,f'median daily range {m*100:.0f} pips -> smallest trade risks ${m*100/162.7:.2f} = {m*100/162.7/5.35:.0%} of $5.35')
