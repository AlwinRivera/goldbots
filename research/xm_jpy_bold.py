import numpy as np, pandas as pd
fx=pd.read_pickle('fx_k0.pkl')
g=pd.read_csv('/home/claude/research/k0_gold_trades.csv',parse_dates=['day'])
jp=fx['USDJPY'].copy()
rng=np.random.default_rng(5)
def run(series, weeks, start=5.21, dep=5.0, target=100.0, maxrisk=1.0, N=20000):
    # sample random 2-year windows of the real trade sequence, ~81 USDJPY trades/yr -> ~1.56/week
    R=series.R.values; d=series.d.values; n=len(R); hit=0; wk_hit=[]
    per_wk=len(R)/((d[-1]-d[0]).astype('timedelta64[D]').astype(int)/7)
    for _ in range(N):
        i=rng.integers(0,n-int(per_wk*weeks)-5); eq=start
        for w in range(weeks):
            eq+=dep
            for _ in range(rng.poisson(per_wk)):
                risk=min(maxrisk*eq,(target-eq)/2)
                eq=max(0,eq+risk*R[i%n]); i+=1
                if eq>=target: break
            if eq>=target: hit+=1; wk_hit.append(w+1); break
    return hit/N
for wks in [8,12,17]:
    print(f'USDJPY bold (one win -> $100), $5/wk: P(reach $100 by week {wks}) = {run(jp,wks):.0%}   | deposits alone reach ${5.21+5*wks:.0f}')
