import numpy as np, pandas as pd
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
COST={'EURJPY':1.8,'GBPJPY':2.6,'AUDJPY':1.6}
SPK=0.0
def sim(h,l,c,j0,side,e,sl,tp,jmax):
    for k in range(j0,jmax):
        if side>0:
            if l[k]<=sl: return k,sl-e
            if h[k]>=tp: return k,tp-e
        else:
            if h[k]+(SPK if (mn[k]>=1410 or mn[k]<60) else 0)>=sl: return k,e-max(sl,min(h[k]+SPK,sl+SPK)) if h[k]<sl else e-sl
            if l[k]<=tp: return k,e-tp
    return jmax-1,(c[jmax-1]-e)*side
for SPK in (0.0,0.10,0.15):
    print('--- rollover ask spike',SPK*100,'pips')
    out={'A':[],'B':[]}; days=0
    for p,sp in COST.items():
        a=np.fromfile(f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); a=a[a['t']>=1325376000-5*86400]
        t=a['t']; day=t//86400; mn=(t%86400)//60; o,h,l,c=a['o'],a['h'],a['l'],a['c']; cst=sp*0.01
        st=np.r_[0,np.flatnonzero(np.diff(day))+1]; en=np.r_[st[1:],len(day)]; n=len(c)
        for di in range(1,len(st)):
            a0,b0=st[di],en[di]; pa,pb=st[di-1],en[di-1]
            if day[a0]<15340 or pd.Timestamp(day[a0]*86400,unit='s').dayofweek>=5: continue
            PH,PL=h[pa:pb].max(),l[pa:pb].min(); R=PH-PL
            if R<=0: continue
            m=mn[a0:b0]; i0=a0+np.searchsorted(m,120); i1=a0+np.searchsorted(m,1380)
            if i0>=i1 or o[i0]>=PH or o[i0]<=PL: continue
            days+=1; cap=min(n,i0+12*24*10)
            # A
            for j in range(i0,i1):
                up,dn=h[j]>=PH,l[j]<=PL
                if up and dn: j=None;break
                if up or dn: break
            else: j=None
            if j is not None:
                side=1 if h[j]>=PH else -1; e=PH if side>0 else PL; sl=PL if side>0 else PH
                if (side>0 and l[j]<=sl) or (side<0 and h[j]>=sl): r=-R
                else: _,r=sim(h,l,c,j+1,side,e,sl,e+side*2*R,i1)
                out['A'].append((p,day[a0],(r-cst)/R))
            # B: each stop order independently, live until 23:00, exits only at SL/TP
            for side,e,sl in ((1,PH,PL),(-1,PL,PH)):
                f=None
                for j in range(i0,i1):
                    if (side>0 and h[j]>=e) or (side<0 and l[j]<=e): f=j;break
                if f is None: continue
                if (side>0 and l[f]<=sl) or (side<0 and h[f]>=sl): r=-R
                else: _,r=sim(h,l,c,f+1,side,e,sl,e+side*2*R,cap)
                out['B'].append((p,day[a0],(r-cst)/R))
    for k,v in out.items():
        x=np.array([r for _,_,r in v]); t=x.mean()/x.std()*np.sqrt(len(x))
        print(f'{k}: trades {len(x)} avg {x.mean():+.3f}R t {t:.2f} | total R per eligible day {x.sum()/days:+.4f} (days {days})')
        df=pd.DataFrame(v,columns=['p','d','r']); print('   by pair', df.groupby('p').r.mean().round(3).to_dict())
