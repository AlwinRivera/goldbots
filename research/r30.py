import numpy as np, pandas as pd
R='/home/claude/goldbots/research/'; A,B=946684800,1325376000
rd=lambda f:open(R+f).read()
def rep(n,v,yr):
    v=np.asarray(v,float); yr=np.asarray(yr); t=v.mean()/v.std()*len(v)**.5; a,b=v[yr<=2005].mean(),v[yr>2005].mean()
    print(f'{n:34s} n {len(v):6d} net {v.mean():+.4f} t {t:+.2f} halves {a:+.4f}/{b:+.4f} {"PASS" if v.mean()>0 and t>=2 and a>0 and b>0 else "FAIL"}',flush=True)
Y=lambda d:pd.to_datetime(np.asarray(d)*86400,unit='s').year.values
# L1
g={}; exec(rd('r27.py').split('def prep')[0].replace("a[a['t']>=1325376000]",f"a[(a['t']>={A})&(a['t']<{B})]"),g); D=g['fx']('AUDUSD')
T=((D.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values; o,c=D.o.values,D.c.values; n=len(c); parts=[]; gr=[]
for hr0,lb,H in ((2,12,48),(3,12,12),(6,3,24),(6,3,12),(1,3,48),(2,3,48)):
    mv=np.full(n,np.nan); mv[lb:]=(c[lb:]-c[:-lb])/c[:-lb]; bad=np.ones(n,bool); bad[lb:]=(T[lb:]-T[:-lb])!=5*lb; mv[bad]=np.nan
    z=mv/pd.Series(mv).rolling(288,min_periods=100).std().shift(1).values; b=np.digitize(z,[-3,-2,-1,1,2,3]); i=np.arange(n-H-2)
    i=i[((T[i+H+1]-T[i])==5*(H+1))&np.isfinite(z[i])&(((T[i]+5)%1440)//60==hr0)&(b[i]==2)]
    parts.append(pd.DataFrame({'d':T[i]//1440,'r':(c[i+H+1]-o[i+2]-1.2e-4)/o[i+2]*1e4,'g':(c[i+H+1]-o[i+2])/o[i+2]*1e4,'s':hr0*1000+lb*10+H}))
P=pd.concat(parts).groupby(['s','d']).mean().groupby('d').mean(); rep('L1 AUDUSD dips (bp)',P.r,Y(P.index)); rep('   same, before spread',P.g,Y(P.index))
# L2
s=rd('r29.py').split('MK={')[0].replace("a[a['t']>=1325376000]",f"a[(a['t']>={A})&(a['t']<{B})]"); g={}; exec(s,g)
D=g['fx']('EURJPY').resample('15min').agg({'o':'first','h':'max','l':'min','c':'last'}).dropna(); x=g['run'](D,g['prep'](D),.018,.25,0,1); 
ty=D.index.year.values[np.searchsorted(D.index.asi8,x[:,0].astype(np.int64))]; rep('L2 EURJPY M15 pullback (R)',(x[:,1]-.018)/x[:,2],ty)
# L3
s=rd('r26.py').split("print('S-ASIA'")[0].replace("a[a['t']>=1325376000]",f"a[(a['t']>={A})&(a['t']<{B})]").replace('out.append((day[a0]<17897,','out.append((day[a0],').replace('    x=np.array(out); r1_','    return np.array(out)\n    x=np.array(out); r1_')
g={}; exec(s,g)
for nm,a in (('L3 S-ASIA (R)',(120,600,990)),('L3 S-LON (R)',(600,990,1380))): x=g['run'](*a); rep(nm,x[:,1],Y(x[:,0]))
# L4
s=rd('r21.py').split("for k,v in out.items()")[0].replace("a[a['t']>=1325376000-5*86400]",f"a[(a['t']>={A}-5*86400)&(a['t']<{B})]").replace('day[a0]<15340','day[a0]<10957')
g={}; exec(s,g)
for k in 'BA':
    v=g['out'][k]; rep(f'L4 K-0 mode {k} (R)',[q[2] for q in v],Y([q[1] for q in v]))
    for p in ('EURJPY','GBPJPY','AUDJPY'): w=[q for q in v if q[0]==p]; rep('     '+p,[q[2] for q in w],Y([q[1] for q in w]))
