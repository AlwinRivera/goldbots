# Round 17: ICT Silver Bullet M1/M5 (see PREREGISTRATION.md)
import numpy as np, itertools, sys, datetime as dtm
dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('rv','<i8')])
COST={'EURJPY':1.8,'GBPJPY':2.6,'AUDUSD':1.2,'AUDJPY':1.6,'CADJPY':2.0,'CHFJPY':2.6}
def loadfx(p):
    a=np.fromfile(f'/mnt/user-data/uploads/XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); a=a[a['t']>=1325376000]
    t=a['t']; return t//86400, (t%86400)//60, a['o'],a['h'],a['l'],a['c']
def loadgold():
    z=np.load('/home/claude/scalp/m1.npz')
    d=np.array([(dtm.date(x//10000,x//100%100,x%100)-dtm.date(1970,1,1)).days for x in z['day']])
    return d,z['hm'],z['o'],z['h'],z['l'],z['c']
def run(D,cost,entry,k,bias):
    day,mn,o,h,l,c=D; out=[]
    st=np.r_[0,np.flatnonzero(np.diff(day))+1,len(day)]
    for a,b in zip(st[:-1],st[1:]):
        m=mn[a:b]
        w0=a+np.searchsorted(m,1020); w1=a+np.searchsorted(m,1080); x1=a+np.searchsorted(m,1140)
        if w1-w0<3: continue
        allow=(1,-1)
        if bias:
            l0=a+np.searchsorted(m,600); l1=a+np.searchsorted(m,990)
            if l1-l0<3: continue
            LH,LL=h[l0:l1].max(),l[l0:l1].min()
        for i in range(w0+2,w1):
            if l[i]>h[i-2]: side=1
            elif h[i]<l[i-2]: side=-1
            else: continue
            if bias:
                up=h[l1:i+1].max()>LH; dn=l[l1:i+1].min()<LL
                if up==dn: break
                if (side==1 and not dn) or (side==-1 and not up): break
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
                for j in range(f+1,max(x1,f+1)):
                    if j>=b: break
                    if side==1:
                        if l[j]<=sl: r=-risk;break
                        if h[j]>=tp: r=k*risk;break
                    else:
                        if h[j]>=sl: r=-risk;break
                        if l[j]<=tp: r=k*risk;break
                if r is None: r=(c[min(x1,b)-1]-e)*side
            out.append((day[a],r,risk)); break
    return np.array(out)
mk=sys.argv[1:] or ['GOLD']+list(COST)
for p in mk:
    if p=='GOLD': D=loadgold(); cst=0.35; split=(dtm.date(2025,1,1)-dtm.date(1970,1,1)).days
    else: D=loadfx(p); cst=COST[p]*(0.01 if 'JPY' in p else 0.0001); split=17897
    for entry,k,bias in itertools.product(['top','mid'],[2,3],[0,1]):
        x=run(D,cst,entry,k,bias); name=f'SB {entry} {k}R {"sweep" if bias else "none"}'
        if len(x)<50: print(p,name,'n',len(x)); continue
        d,pnl,risk=x.T; r0=pnl/risk; r1=(pnl-cst)/risk; r2=(pnl-2*cst)/risk
        t=r1.mean()/r1.std()*np.sqrt(len(r1)); h1=d<split
        ok=t>=3 and r1[h1].mean()>0 and r1[~h1].mean()>0 and r2.mean()>0
        print(f'{p} {name:18s} n={len(r1):5d} zeroCost={r0.mean():+.3f} cost={r1.mean():+.3f} t={t:+5.2f} H1={r1[h1].mean():+.3f} H2={r1[~h1].mean():+.3f} 2x={r2.mean():+.3f} {"PASS" if ok else ""}',flush=True)
