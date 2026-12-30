# XM multi-pair daily breakout from $5.35 at real lot sizes (0.10 min, 0.01 step, 100 units per 0.10). Mode B (Round 21), 2R.
import numpy as np
s=open('/home/claude/goldbots/research/r21.py').read().split("for k,v in out.items()")[0]
s=s.replace("out['B'].append((p,day[a0],(r-cst)/R))","out['B'].append((p,day[a0],(r-cst)/R,R))"); g={}; exec(s,g)
B=[q for q in g['out']['B']]; rng=np.random.default_rng(6); N=60000
for ps in (('EURJPY',),('EURJPY','GBPJPY'),('EURJPY','GBPJPY','AUDJPY')):
    Q=[q for q in B if q[0] in ps and q[1]>=19723]; H=np.array([q[2] for q in B if q[0] in ps]); usd=np.array([q[3] for q in Q])*100/162.6   # $ risk of 0.10 lot, 2024-26 ranges
    days=len({q[1] for q in Q}); pm=len(Q)/((20808-19723)/30.44)
    print(ps,f'{pm:.0f} trades/month, avg {H.mean():+.3f}R, smallest trade risks ${np.median(usd):.2f} ({np.quantile(usd,.1):.2f}-{np.quantile(usd,.9):.2f})')
    for nm,h in (('history',H),('no edge',H-H.mean()-.015)):
        w=np.full(N,5.35); out=[]
        for t in range(1,int(pm*6)+1):
            m=usd[rng.integers(0,len(usd),N)]; units=np.floor(np.maximum(w*.15/m,1)*10)/10; risk=units*m; ok=(risk<=.25*w)&(w<95)
            w=np.where(ok,w+risk*h[rng.integers(0,len(h),N)],w); w=np.maximum(w,0)
            if t in(int(pm),int(pm*3),int(pm*6)): out.append((w.copy()))
        a,b,c=out; print(f'   {nm}: after 1 month median ${np.median(a):.2f}, up>=5% {np.mean(a>=5.62):.0%}, down>=50% {np.mean(a<2.7):.0%} | 3 mo median ${np.median(b):.2f}, >=$20 {np.mean(b>=20):.0%} | 6 mo median ${np.median(c):.2f}, >=$20 {np.mean(c>=20):.0%}, hit $95 {np.mean(c>=94):.1%}, below $2.70 {np.mean(c<2.7):.0%}')
