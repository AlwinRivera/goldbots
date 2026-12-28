# Round 23: ICT Silver Bullet (Round 17 rules) on Nasdaq 100 (histdata NSXUSD M1, EST no-DST -> NY local)
import numpy as np, pandas as pd, itertools, sys, glob
fs=sorted(glob.glob('/tmp/nq/DAT_ASCII_NSXUSD_M1_*.csv'))
df=pd.concat([pd.read_csv(f,sep=';',header=None,names=['t','o','h','l','c','v']) for f in fs])
t=pd.to_datetime(df.t,format='%Y%m%d %H%M%S')
ny=t.dt.tz_localize('Etc/GMT+5').dt.tz_convert('America/New_York').dt.tz_localize(None)
day=((ny.dt.normalize()-pd.Timestamp('1970-01-01')).dt.days).values; mn=(ny.dt.hour*60+ny.dt.minute).values
o,h,l,c=[df[k].values for k in 'ohlc']
print(fs[0][-12:],'..',fs[-1][-12:],'bars',len(df))
SPR=0.000054
def run(entry,k,bias):
    out=[]; st=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]
    for a,b in zip(st[:-1],st[1:]):
        m=mn[a:b]
        w0=a+np.searchsorted(m,600); w1=a+np.searchsorted(m,660); x1=a+np.searchsorted(m,720)
        if w1-w0<3: continue
        cost=SPR*c[w0]
        if bias:
            l0=a+np.searchsorted(m,180); l1=a+np.searchsorted(m,570)
            if l1-l0<3: continue
            LH,LL=h[l0:l1].max(),l[l0:l1].min()
        for i in range(w0+2,w1):
            if l[i]>h[i-2]: side=1
            elif h[i]<l[i-2]: side=-1
            else: continue
            if bias:
                up=h[l1:i+1].max()>LH; dn=l[l1:i+1].min()<LL
                if up==dn or (side==1 and not dn) or (side==-1 and not up): break
            if side==1: e=l[i] if entry=='top' else (l[i]+h[i-2])/2; sl=min(l[i-2],l[i-1])
            else: e=h[i] if entry=='top' else (h[i]+l[i-2])/2; sl=max(h[i-2],h[i-1])
            risk=(e-sl)*side
            if risk<cost: break
            tp=e+side*k*risk; f=None
            for j in range(i+1,w1):
                if (side==1 and l[j]<=e) or (side==-1 and h[j]>=e): f=j;break
            if f is None: break
            r=None
            if (side==1 and l[f]<=sl) or (side==-1 and h[f]>=sl): r=-risk
            else:
                for j in range(f+1,min(x1,b)):
                    if side==1:
                        if l[j]<=sl: r=-risk;break
                        if h[j]>=tp: r=k*risk;break
                    else:
                        if h[j]>=sl: r=-risk;break
                        if l[j]<=tp: r=k*risk;break
                if r is None: r=(c[min(x1,b)-1]-e)*side
            out.append((day[a],r,risk,cost)); break
    return np.array(out)
for entry,k,bias in itertools.product(['top','mid'],[2,3],[0,1]):
    x=run(entry,k,bias); d,pnl,risk,cost=x.T
    r0=pnl/risk; r1=(pnl-cost)/risk; r2=(pnl-2*cost)/risk; t_=r1.mean()/r1.std()*np.sqrt(len(r1))
    print(f'NQ SB {entry} {k}R {"sweep" if bias else "none"}: n={len(r1)} zeroCost={r0.mean():+.3f} cost={r1.mean():+.3f} t={t_:+.2f} 2x={r2.mean():+.3f} medRiskPts={np.median(risk):.1f}')
