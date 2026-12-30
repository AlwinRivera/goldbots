import numpy as np,pandas as pd
U='/mnt/user-data/uploads/XMGlobal-Real 29/'; C=dict(EURUSD=1.1e-4,EURJPY=.025,GBPJPY=.027,AUDJPY=.024)
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('r','<i8')])
Y=lambda y:(pd.Timestamp(f'{y}-01-01')-pd.Timestamp('1970-01-01')).days
ew=lambda x,n:pd.Series(x).ewm(span=n,adjust=False).mean().values
wi=lambda x,n:pd.Series(x).ewm(alpha=1/n,adjust=False).mean().values
A=[]
for p,cost in C.items():
    b=np.fromfile(f'{U}{p}5.hst',dtype=dt,offset=148); b=b[b['t']>=Y(1999)*86400]; T=b['t'];O,H,L,K=[b[k].astype(float) for k in'ohlc']
    for tf in(1,4):
        g=T//(3600*tf); st=np.flatnonzero(np.r_[True,g[1:]!=g[:-1]]); en=np.r_[st[1:],len(T)]
        o=O[st];h=np.maximum.reduceat(H,st);l=np.minimum.reduceat(L,st);c=K[en-1]
        e20,e50,e200=ew(c,20),ew(c,50),ew(c,200); pc=np.r_[c[0],c[:-1]]; atr=wi(np.maximum(h,pc)-np.minimum(l,pc),14); d=c-pc; rsi=100-100/(1+wi(np.maximum(d,0),14)/np.maximum(wi(np.maximum(-d,0),14),1e-12)); pr=np.r_[50,rsi[:-1]]
        up=(e50>e200)&(c>e200); dn=(e50<e200)&(c<e200)
        sig={'P':np.where(up&(l<=e20)&(c>e20)&(c>o),1,np.where(dn&(h>=e20)&(c<e20)&(c<o),-1,0)),'Q':np.where(up&(pr<40)&(rsi>=40),1,np.where(dn&(pr>60)&(rsi<=60),-1,0))}
        for q,s in sig.items():
            for rr in(2,3):
                busy=0
                for i in np.flatnonzero(s[:-1]):
                    if i<300: continue
                    x=st[i+1]
                    if x<busy or (T[x]%86400)//3600 in(0,23): continue
                    z=s[i]; R=1.5*atr[i]; e=O[x]; m=min(x+2880,len(T))
                    if z>0: a=L[x:m]<=e-R; w=H[x:m]>=e+rr*R
                    else: a=H[x:m]>=e+R; w=L[x:m]<=e-rr*R
                    ia=a.argmax() if a.any() else 10**9; iw=w.argmax() if w.any() else 10**9
                    if ia==iw==10**9: k=m-x-1; r=(K[m-1]-e)*z/R
                    elif ia<=iw: k=ia;r=-1.
                    else: k=iw;r=float(rr)
                    A.append((p,tf,q,rr,T[x]//86400,z,r,cost/R,(T[x+k]-T[x])/86400)); busy=x+k+1
D=pd.DataFrame(A,columns='p tf q rr d z g c hold'.split()); D['n']=D.g-D.c; D['wk']=(D.d+3)//7; D.to_pickle('/tmp/r44.pkl')
def t(x,c='n'): s=(x[c]-x[c].mean()).groupby(x.wk).sum(); return x[c].mean()*len(x)/np.sqrt((s**2).sum())
if __name__=='__main__':
    for (tf,q,rr),x in D.groupby(['tf','q','rr']):
        n=x[x.d>=Y(2012)]; f=lambda y:f'{y.n.mean():+.3f}'
        print(f'H{tf} {dict(P="EMA20 touch",Q="RSI dip")[q]:12s}{rr}R | 2012-26 n {len(n):6d} win {np.mean(n.n>0):.0%} gross {n.g.mean():+.3f} (t {t(n,"g"):+.1f}) net {f(n)} t {t(n):+.1f} | 12-18 {f(n[n.d<Y(2019)])} 19-26 {f(n[n.d>=Y(2019)])} | 00-11 {f(x[x.d<Y(2012)])} | cost {n.c.mean():.3f}R hold {n.hold.median():.1f}d |',' '.join(f'{p} {f(n[n.p==p])}' for p in C))
