exec(open('r12.py').read().split("base=t2.R.mean()")[0])
t2=t2.reset_index(drop=True); agree=(np.sign(t2.dir)==t2.m252).values
R=t2.R.values; nr7=t2.nr7.values; yrs=t2.day.dt.year.values; days=t2.day.values
def sim(start,filt,rn,rr,maxT=900):
    bal=1.0; hw=1.0; n=0
    for k in range(start,min(start+maxT,len(R))):
        if filt and not agree[k]: continue
        r=min(rr if nr7[k] else rn,2.8)/100; pnl=bal*r*R[k]
        if pnl<0 and -pnl/bal>0.03: return 'fail',k-start
        bal+=pnl; hw=max(hw,bal)
        if bal<=hw-0.10: return 'fail',k-start
        if bal>=1.10: return 'pass',k-start   # k-start = trading days elapsed (all breakout days)
    return 'time',maxT
for lab,lo,hi in [('2010-17',2010,2017),('2018-26',2018,2026),('ALL',2010,2026)]:
    idx=[i for i in range(0,len(R)-300,5) if lo<=yrs[i]<=hi]
    for filt,rn,rr in [(False,1.5,2.5),(False,2.0,2.8),(True,2.0,2.8)]:
        res=[sim(i,filt,rn,rr) for i in idx]; p=np.mean([a=='pass' for a,_ in res]); tm=np.median([b for a,b in res if a=='pass'])
        print(f'{lab} {"12m-trend only" if filt else "all days     "} {rn}/{rr}%: pass {p:.0%}, median {tm:.0f} breakout-days (~{tm/170*12:.1f} mo)')
