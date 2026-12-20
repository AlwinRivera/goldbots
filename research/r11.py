exec(open('r10.py').read().split("def st(")[0])
t=t.reset_index(drop=True)
lv=t.lowvol.astype(bool).values; mom=(np.sign(t.dir)==t.mom5).values; anti=(np.sign(t.dir)==-t.mom5).values
tilt=np.where(lv&mom,1.5,np.where((~lv)&anti,0.5,1.0))
R=t.R.values; nr7=t.nr7.values; yrs=t.day.dt.year.values
def sim(start,use,rn=1.5,rr=2.5,maxT=500):
    bal=1.0; hw=1.0
    for k in range(start,min(start+maxT,len(R))):
        r=(rr if nr7[k] else rn)*(tilt[k] if use else 1.0); r=min(r,2.8)/100
        pnl=bal*r*R[k]
        if pnl<0 and -pnl/bal>0.03: return 'fail',k-start
        bal+=pnl; hw=max(hw,bal)
        if bal<=hw-0.10: return 'fail',k-start
        if bal>=1.10: return 'pass',k-start
    return 'time',maxT
for lab,lo,hi in [('2010-17',2010,2017),('2018-26',2018,2026),('ALL',2010,2026)]:
    idx=[i for i in range(0,len(R)-200,5) if lo<=yrs[i]<=hi]
    for use in [False,True]:
        res=[sim(i,use) for i in idx]; p=np.mean([a=='pass' for a,_ in res]); tm=np.median([b for a,b in res if a=='pass'])
        print(f'{lab} {"TILT " if use else "plain"}: pass {p:.0%}, median trades {tm:.0f}')
w=np.where(nr7,2.5,1.5); wt=np.minimum(w*tilt,2.8)
for lab,ww in [('plain',w),('tilt',wt)]:
    x=ww*R; print(lab,'risk-weighted R per unit risk',round(x.sum()/ww.sum(),4),'t',round(x.mean()/x.std()*np.sqrt(len(x)),2))
