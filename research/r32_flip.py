import numpy as np, pandas as pd
g={}; exec(open('/home/claude/goldbots/research/r27.py').read().split('def prep')[0].replace("1325376000","946684800"),g)
C={'EURJPY':.018,'GBPJPY':.026,'AUDJPY':.016}
def tr(K,cap=20):
    out=[]
    for p,cost in C.items():
        D=g['fx'](p); T=((D.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values; o,h,l,c=[D[x].values for x in 'ohlc']; n=len(c); day=T//1440; mn=T%1440
        st=np.r_[0,np.flatnonzero(np.diff(day))+1]; en=np.r_[st[1:],n]
        for q in range(1,len(st)):
            a,b=st[q],en[q]; pa,pb=st[q-1],en[q-1]
            if (day[a]+3)%7>=5 or pb-pa<150: continue
            H,L=h[pa:pb].max(),l[pa:pb].min(); R=H-L; i0=a+np.searchsorted(mn[a:b],120); i1=a+np.searchsorted(mn[a:b],1380)
            if i0>=i1 or h[a:i0].max(initial=-9)>=H or l[a:i0].min(initial=9e9)<=L or not L<o[i0]<H: continue
            for s,e,sl in ((1,H,L),(-1,L,H)):
                hit=np.flatnonzero((h[i0:i1]>=e) if s>0 else (l[i0:i1]<=e))
                if not len(hit): continue
                f=i0+hit[0]; z=min(n,f+288*cap); tp=e+s*K*R
                if (l[f]<=sl if s>0 else h[f]>=sl): r=-1.; k=f
                else:
                    x=(l[f+1:z]<=sl) if s>0 else (h[f+1:z]>=sl); y=(h[f+1:z]>=tp) if s>0 else (l[f+1:z]<=tp)
                    i=np.argmax(x) if x.any() else 10**9; j=np.argmax(y) if y.any() else 10**9
                    if i==j==10**9: r=(c[z-1]-e)*s/R; k=z-1
                    elif i<=j: r=-1.; k=f+1+i
                    else: r=float(K); k=f+1+j
                out.append((day[a]>=15340,r-cost/R,cost/R,day[k]-day[f]))
    return np.array(out,float)
rng=np.random.default_rng(3); N=100000
def play(x,mode,tg):
    w=np.full(N,5.35)
    for i in range(2 if mode=='two' else 60):
        live=(w<tg)&(w>=.7); 
        if not live.any(): break
        s=np.minimum(2.65,w*.97) if mode=='two' else np.minimum(w*.5,(tg-w)/x.max()*1.0 if True else w)
        s=np.maximum(s,0); w=np.where(live|(mode=='two'),np.maximum(w+s*x[rng.integers(0,len(x),N)],0),w)
    return w
for K in (2,3,5,10):
    X=tr(K); r=X[:,1]; rec=r[X[:,0]==1]; zero=r-(r.mean()+X[:,2].mean())
    print(f'K-0 {K}R n {len(r)} avg {r.mean():+.3f} (2012+ {rec.mean():+.3f}) t {r.mean()/r.std()*len(r)**.5:.1f} full-target {np.mean(r>K-.6):.0%} spread cost {X[:,2].mean():.3f}R median days {np.median(X[:,3]):.0f}, winners {np.mean(X[r>0,3]):.0f}')
    for nm,v in (('history',r),('no edge',zero-X[:,2].mean()*0)):
        a=play(v,'two',1e9); b=play(v,'half',20); d=play(v,'half',95)
        print(f'   {nm:8s} two shots: median ${np.median(a):.2f} >5.35 {np.mean(a>5.35):.0%} >=10 {np.mean(a>=10):.0%} >=20 {np.mean(a>=20):.0%} >=50 {np.mean(a>=50):.1%} <1 {np.mean(a<1):.0%} | keep betting 50%: reach $20 {np.mean(b>=19.9):.0%}, reach $95 {np.mean(d>=94.5):.1%}')
