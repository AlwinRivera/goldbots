import io,contextlib,numpy as np,pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
D=L.D; o,h,l,c=D.o.values,D.h.values,D.l.values,D.c.values; idx=D.index; n=len(D)
def rep(name,days,R,cst_extra):
    s=pd.Series(R,index=pd.to_datetime(days)); s2=pd.Series(np.array(R)-np.array(cst_extra),index=s.index)
    t=s.mean()/s.std()*np.sqrt(len(s)); a,b=s[s.index.year<=2014].mean(),s[s.index.year>=2015].mean()
    yrs=(s.groupby(s.index.year).sum()>0).mean(); ok=t>=3 and a>0 and b>0 and yrs>=.6 and s2.mean()>0
    print(f'{name:28s} n {len(s):4d} avg {s.mean():+.3f}R t {t:5.2f} | 04-14 {a:+.3f} 15-26 {b:+.3f} | yrs+ {yrs:.0%} | 2x {s2.mean():+.3f} -> {"PASS" if ok else "FAIL"}')
COST=0.60
def manage(j0,side,e,sl,tp,maxd):
    risk=abs(e-sl)
    for j in range(j0,min(j0+maxd,n)):
        if side>0:
            if l[j]<=sl: return (sl-e)/risk
            if h[j]>=tp: return (tp-e)/risk
        else:
            if h[j]>=sl: return (e-sl)/risk
            if l[j]<=tp: return (e-tp)/risk
    return (c[min(j0+maxd,n)-1]-e)*side/risk
# D-1
days,R,X=[],[],[]; i=21
while i<n-2:
    H20,L20=h[i-20:i].max(),l[i-20:i].min(); side=0
    if h[i]>H20 and c[i]<H20: side=-1; sl=h[i]
    elif l[i]<L20 and c[i]>L20: side=1; sl=l[i]
    if side:
        e=o[i+1]; risk=(e-sl)*side
        if risk>0:
            r=manage(i+1,side,e,sl,e+side*2*risk,5); days.append(idx[i+1]); R.append(r-COST/risk); X.append(COST/risk); i+=5; continue
    i+=1
rep('D-1 turtle soup',days,R,X)
# D-2
days,R,X=[],[],[]; i=2
while i<n-2:
    side=1 if l[i]>h[i-2] else (-1 if h[i]<l[i-2] else 0)
    if side:
        e=l[i] if side>0 else h[i]; sl=l[i-2] if side>0 else h[i-2]; risk=abs(e-sl); f=None
        for j in range(i+1,min(i+6,n)):
            if (side>0 and l[j]<=e) or (side<0 and h[j]>=e): f=j;break
        if f is not None and risk>0:
            # fill bar: stop only
            if (side>0 and l[f]<=sl) or (side<0 and h[f]>=sl): r=-1
            else: r=manage(f+1,side,e,sl,e+side*2*risk,10) if f+1<n else 0
            days.append(idx[f]); R.append(r-COST/risk); X.append(COST/risk); i=f+1; continue
    i+=1
rep('D-2 daily FVG retrace',days,R,X)
# D-3
k=pd.read_csv('k0_gold_trades.csv',parse_dates=['day']); pos=D.index.get_indexer(k.day)
keep=[]
for p,d in zip(pos,k.dir):
    if p<21: keep.append(False); continue
    H20,L20=h[p-21:p-1].max(),l[p-21:p-1].min(); mid=(H20+L20)/2; pc=c[p-1]
    keep.append((d>0 and pc<mid) or (d<0 and pc>mid))
keep=np.array(keep); base=k.R.values; f=base[keep]; s=pd.Series(f,index=k.day[keep])
t=f.mean()/f.std()*np.sqrt(len(f)); a,b=s[s.index.year<=2014].mean(),s[s.index.year>=2015].mean()
print(f'D-3 K-0 base n {len(base)} avg {base.mean():+.3f} | discount/premium filtered n {len(f)} avg {f.mean():+.3f} t {t:.2f} halves {a:+.3f}/{b:+.3f} -> {"PASS" if f.mean()>=1.5*base.mean() and t>=3 and a>0 and b>0 else "FAIL"}')
print(f'    (the excluded trades: n {(~keep).sum()} avg {base[~keep].mean():+.3f})')
