import numpy as np, itertools
D='/mnt/user-data/uploads/dev/GoldTurboScalper/data/'
def ld(f):
    a=np.genfromtxt(D+f,delimiter=',',dtype=None,encoding=None)
    t=np.array([int(x[0].replace('.',''))*100+int(x[1][:2]) for x in a]); return t,np.array([[x[2],x[3],x[4],x[5]] for x in a],float)
t1,x1=ld('GOLD_H1_2009_2014.csv'); t2,x2=ld('GOLD_H1_2015_2022.csv')
z=np.load('/home/claude/scalp/m1.npz'); day,hm,o,h,l,c=[z[k] for k in 'day hm o h l c'.split()]
key=day.astype(np.int64)*100+hm//60; idx=np.r_[0,np.flatnonzero(np.diff(key))+1]
t3=key[idx]; x3=np.c_[o[idx],np.maximum.reduceat(h,idx),np.minimum.reduceat(l,idx),c[np.r_[idx[1:]-1,len(c)-1]]]
T=np.r_[t1,t2,t3]; X=np.r_[x1,x2,x3]
def agg(tf):
    if tf=='D1': k=T//100
    else: k=(T//100)*10+(T%100)//4
    i=np.r_[0,np.flatnonzero(np.diff(k))+1]
    return k[i], X[i,0], np.maximum.reduceat(X[:,1],i), np.minimum.reduceat(X[:,2],i), X[np.r_[i[1:]-1,len(X)-1],3]
def mid(hh,ll,n):
    out=np.full(len(hh),np.nan)
    for i in range(n-1,len(hh)): out[i]=(hh[i-n+1:i+1].max()+ll[i-n+1:i+1].min())/2
    return out
COST=0.5
def test(tf,rule,exitr):
    k,O,Hh,Ll,Cc=agg(tf); n=len(Cc)
    tk,kj=mid(Hh,Ll,9),mid(Hh,Ll,26); sa=(tk+kj)/2; sb=mid(Hh,Ll,52)
    top=np.full(n,np.nan); bot=np.full(n,np.nan)
    top[26:]=np.fmax(sa[:-26],sb[:-26]); bot[26:]=np.fmin(sa[:-26],sb[:-26])
    res=[]; i=80
    while i<n-1:
        d=0
        if rule=='kumo':
            if Cc[i]>top[i] and Cc[i-1]<=top[i-1] and tk[i]>kj[i]: d=1
            if Cc[i]<bot[i] and Cc[i-1]>=bot[i-1] and tk[i]<kj[i]: d=-1
        else: # TK cross on the right side of the cloud + chikou
            if tk[i]>kj[i] and tk[i-1]<=kj[i-1] and Cc[i]>top[i] and Cc[i]>Cc[i-26]: d=1
            if tk[i]<kj[i] and tk[i-1]>=kj[i-1] and Cc[i]<bot[i] and Cc[i]<Cc[i-26]: d=-1
        if d==0: i+=1; continue
        e=O[i+1]; stop=kj[i]; R=abs(e-stop)
        if R<1 or (e-stop)*d<=0: i+=1; continue
        j=i+1; ex=None
        while j<n:
            if (d>0 and Ll[j]<=stop) or (d<0 and Hh[j]>=stop): ex=stop; break
            if exitr=='kijun' and (Cc[j]-kj[j])*d<0: ex=Cc[j]; break
            if exitr=='tk' and (tk[j]-kj[j])*d<0: ex=Cc[j]; break
            j+=1
        if ex is None: break
        res.append((k[i],((ex-e)*d-COST)/R,((ex-e)*d-2*COST)/R)); i=j+1
    r=np.array(res); y=(r[:,0]//(10000 if tf=='D1' else 100000)).astype(int)
    R1=r[:,1]; t=R1.mean()/R1.std()*np.sqrt(len(R1)); h=len(R1)//2
    yrs=[R1[y==yy].sum() for yy in np.unique(y)]
    print(f'{tf} {rule:4s} exit-{exitr:5s} n={len(R1):4d} avgR={R1.mean():+.3f} t={t:5.2f} halves {R1[:h].mean():+.3f}/{R1[h:].mean():+.3f} yrs+ {np.mean(np.array(yrs)>0):.0%} 2xcost {r[:,2].mean():+.3f}',flush=True)
for tf,rule,ex in itertools.product(['H4','D1'],['kumo','tk'],['kijun','tk']): test(tf,rule,ex)
