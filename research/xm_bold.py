import pandas as pd,numpy as np
d=pd.read_csv('k0_gold_trades.csv',parse_dates=['day']).sort_values('day')
d['rel']=d.stop/d.stop.rolling(20,min_periods=10).median().shift(1)
d=d.dropna()
rng=np.random.default_rng(3); MED=75.0; COST=0.035; TARGET=100
def sim(filt,mode,weeks=8,start=6.58,dep=5,N=20000,cap=1.0,minshot=0):
    sub=d[d.rel<=filt]; R=sub.R.values; rel=sub.rel.values; rate=len(sub)/22/52
    hit=np.zeros(N,bool); wk=np.full(N,99)
    for k in range(N):
        eq=start
        for w in range(weeks):
            eq+=dep
            for _ in range(rng.poisson(rate)):
                if eq<minshot: break
                i=rng.integers(len(R)); stop=rel[i]*MED*rng.uniform(0.8,1.25)
                if mode=='bold': risk=min(cap*eq,(TARGET-eq)/2)
                else: risk=mode*eq
                oz=max(0.1,round(risk/stop,2))
                if 0.1*stop>eq*max(cap,0.35): continue
                eq=max(0,eq+oz*stop*(R[i]-COST))
                if eq>=TARGET: break
            if eq>=TARGET: hit[k]=True; wk[k]=w+1; break
    return hit.mean(), np.median(wk[hit]) if hit.any() else None
print('8 weeks, $5/wk, start $6.58')
for filt in [0.8,9]:
    for mode in [0.2,'bold']:
        for cap in [0.5,1.0]:
            if mode!='bold' and cap==1.0: continue
            p,m=sim(filt,mode,cap=cap); print(f'filter {filt:>3} {str(mode):5s} cap {cap:.0%}: P(hit $100 in 8wk)={p:.0%} median week {m}')
for weeks in [12,17]:
    p,m=sim(0.8,'bold',weeks=weeks,cap=1.0); print(f'bold narrow, {weeks} weeks: P={p:.0%}')

def hybrid(switch=8,horizon=30,N=20000,filt=9,start=6.58,dep=5):
    sub=d[d.rel<=filt]; R=sub.R.values; rel=sub.rel.values; rate=len(sub)/22/52
    wk=np.full(N,99)
    for k in range(N):
        eq=start
        for w in range(horizon):
            eq+=dep
            for _ in range(rng.poisson(rate)):
                i=rng.integers(len(R)); stop=rel[i]*MED*rng.uniform(0.8,1.25)
                risk=min(eq,(TARGET-eq)/2) if w<switch else 0.2*eq
                if 0.1*stop>eq: continue
                oz=max(0.1,round(risk/stop,2)); eq=max(0,eq+oz*stop*(R[i]-COST))
                if eq>=TARGET: break
            if eq>=TARGET: wk[k]=w+1; break
    return wk
print('--- hybrid: bold first 8 weeks, then steady')
w=hybrid(); s=hybrid(switch=0)
for k in [6,8,12,17,22]: print(f'by week {k:2d}: hybrid {(w<=k).mean():.0%} | steady {(s<=k).mean():.0%}')
print('median week hybrid',np.median(w),'steady',np.median(s))
