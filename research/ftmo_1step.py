import numpy as np, pandas as pd
d=pd.read_csv('k0_gold_trades.csv'); R=d.R.values; nr7=d.nr7.values; n=len(R)
def run(start,mode,rn,rr,maxT=400):
    bal=1.0; hw=1.0; i=start; phase=1; t=0
    while t<maxT and i<n:
        r=(rr if nr7[i] else rn)/100; pnl=bal*r*R[i]  # simple: risk on current balance
        dayloss=-pnl/bal if pnl<0 else 0
        if mode=='1step':
            if dayloss>0.03: return 'fail',t
            bal+=pnl; hw=max(hw,bal)
            if bal<=hw-0.10: return 'fail',t
            if bal>=1.10: return 'pass',t      # best-day rule: a 2R win at <=3% << 50% of 10% -> ok after >=2 wins... approx
        else:
            if dayloss>0.05: return 'fail',t
            bal+=pnl
            if bal<=0.90: return 'fail',t
            tgt=1.10 if phase==1 else 1.05
            if bal>=tgt:
                if phase==1: phase=2; bal=1.0
                else: return 'pass',t
        i+=1; t+=1
    return 'timeout',t
starts=range(0,n-400,7)
for mode,rn,rr in [('1step',1.5,2.5),('1step',2.0,2.8),('1step',1.0,2.0),('2step',2.0,4.0),('2step',1.5,3.0)]:
    res=[run(s,mode,rn,rr) for s in starts]; p=np.mean([r=='pass' for r,_ in res]); tt=np.median([t for r,t in res if r=='pass'])
    print(f'{mode} risk {rn}%/{rr}% NR7: pass {p:.0%}  median trades to pass {tt:.0f} (~{tt/170*12:.1f} months)')
