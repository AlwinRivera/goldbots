# tiered risk (user-supplied) vs flat 50%: $5.35 -> $100k
import numpy as np
exec(open('/home/claude/goldbots/research/r31_lottery.py').read().split('rows=[]')[0])
x,_=trades(g['gold'](),.35,3,1); print('ICT gold trades',len(x),'avg %.3f win %.0f%%'%(x.mean(),100*np.mean(x>0)))
S={'ICT history repeats':x,'ICT, no edge (-0.05R)':x-x.mean()-.05,'their 50% wins at 2R':np.array([2.,-1.])}
N=200000; r=np.random.default_rng(11)
tier=lambda w:np.where(w<100,.225,np.where(w<2500,.10,np.where(w<25000,.05,.025)))
for nm,y in S.items():
    k=(y.mean()/y.var())
    print(f'{nm}: Kelly {max(k,0):.0%}')
    for pn,pol in (('tiers',tier),('flat 50%',lambda w:np.full_like(w,.5))):
        w=np.full(N,5.35); mx=w.copy(); t=np.full(N,-1)
        for i in range(1,2001):
            live=(w>=1)&(w<1e5)
            if not live.any(): break
            w=np.where(live,np.maximum(w*(1+pol(w)*y[r.integers(0,len(y),N)]),0),w); mx=np.maximum(mx,w); t[(t<0)&(w>=1e5)]=i
            if i==60: s=f'after 60 trades: median ${np.median(w):.2f}, hit $20 {np.mean(mx>=20):.0%}, hit $95 {np.mean(mx>=95):.1%}, under $1 {np.mean(w<1):.0%}'
        print(f'  {pn:9s}{s} | eventually: $95 {np.mean(mx>=95):.1%}, $1k {np.mean(mx>=1000):.2%}, $100k {np.mean(mx>=1e5):.3%}, median trades to $100k {np.median(t[t>0]) if (t>0).any() else float("nan"):.0f}')
print('9 wins in a row: at 50%% wins 1 in %.0f, at 1/3 wins 1 in %.0f'%(2**9,3**9))
