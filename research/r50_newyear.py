# Biggest one-way runs (no 20-pip pullback; 0.1% for gold) around New Year, and what the strict Round 49 pyramid (20p, 50%, 1h entry) made.
import numpy as np,pandas as pd,subprocess,io,json,glob,sys
sys.path.insert(0,'research'); from r43 import gold
U='/mnt/user-data/uploads/XMGlobal-Real 29/'; dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('r','<i8')])
def runs(t,h,l,c,tr):
    # zigzag on closes: list of (start,end,size signed)
    out=[];s=0;ext=c[0];st=c[0];ti=t[0];te=t[0];hi=lo=c[0];th=tl=t[0]
    for i in range(1,len(c)):
        x=c[i]
        if s>=0 and x>hi: hi=x;th=t[i]
        if s<=0 and x<lo: lo=x;tl=t[i]
        if s>=0 and hi-x>=tr:
            if s>0: out.append((ti,th,hi-st))
            s=-1;st=hi;ti=th;lo=x;tl=t[i]
        elif s<=0 and x-lo>=tr:
            if s<0: out.append((ti,tl,lo-st))
            s=1;st=lo;ti=tl;hi=x;th=t[i]
    if s>0: out.append((ti,th,hi-st))
    if s<0: out.append((ti,tl,lo-st))
    return out
P=['EURUSD','GBPUSD','USDCAD','AUDUSD','EURJPY','GBPJPY','AUDJPY','CADJPY','CHFJPY','NZDJPY']; R=[]
for p in P:
    b=np.fromfile(f'{U}{p}5.hst',dtype=dt,offset=148); b=b[b['t']>=946684800]; d=pd.to_datetime(b['t'],unit='s'); pip=.01 if 'JPY' in p else 1e-4
    md=d.month*100+d.day; hr=d.hour; w=((md>=1227)|(md<=105)).nonzero()[0] if hasattr((md>=1227)|(md<=105),'nonzero') else np.flatnonzero((md>=1227)|(md<=105))
    x=b[w]; yr=np.array(d.year[w]+(d.month[w]==12))
    for y in np.unique(yr):
        z=x[yr==y]
        for a,e,s in runs(z['t'],z['h'],z['l'],z['c'],20*pip): R.append((p,a,e,s/pip,'week'))
        q=pd.to_datetime(z['t'],unit='s'); k=(q.month==12)&(q.day==31)&(q.hour>=2)&(q.hour<18); z=z[k]
        if len(z)>20:
            for a,e,s in runs(z['t'],z['h'],z['l'],z['c'],20*pip): R.append((p,a,e,s/pip,'eve'))
R=pd.DataFrame(R,columns='p a e pips w'.split()); R['abs']=R.pips.abs()
for w in('eve','week'):
    g=R[R.w==w].sort_values('abs',ascending=False); print('\n',{'eve':'DEC 31, 8 AM-midnight PHT','week':'DEC 27 - JAN 5, any hour'}[w])
    for _,r in g.head(8).iterrows(): print(f'  {r.p} {r.pips:+.0f} pips  {pd.Timestamp(r.a,unit="s")} -> {pd.Timestamp(r.e,unit="s")} server')
    if w=='eve': print('  best per pair:',{p:round(g[g.p==p]['abs'].max()) for p in P}, 'median of yearly best GBPJPY',round(g[g.p=="GBPJPY"].assign(y=lambda q:pd.to_datetime(q.a,unit="s").dt.year).groupby('y')['abs'].max().median()))
exec(open('research/r49.py').read().split("A=[]")[0].split('import subprocess')[1].split('\n',1)[1] if False else '')
C=dict(EURUSD=(1.1,1.06),GBPUSD=(1.1,1.27),USDCAD=(1.8,1),AUDUSD=(1.2,.65),EURJPY=(2.7,1.06),GBPJPY=(3,1.27),AUDJPY=(2.5,.65),CADJPY=(2.8,.72),CHFJPY=(3,1.15),NZDJPY=(2.6,.57)); print('\npyramid (20p, 50%) on past Dec 31s')
for p,(c,bu) in C.items():
    pip=.01 if 'JPY' in p else 1e-4; q=1 if p[3:]=='USD' else 1/1.4 if p=='USDCAD' else 1/162.3
    D=pd.read_csv(io.StringIO(subprocess.run(['/tmp/r49b',U+p+'5.hst',str(c*pip),str(pip),str(q),str(bu)],capture_output=True,text=True).stdout),sep=' ',names='x d w'.split()); D=D[D.x==9]; D['t']=pd.to_datetime(D.d*86400,unit='s'); E=D[(D.t.dt.month==12)&(D.t.dt.day==31)]
    b=E.loc[E.w.idxmax()]; print(f'  {p}: {len(E)} years, median ${E.w.median():.2f}, >=$10 {(E.w>=10).sum()}, best ${b.w:.2f} ({b.t.year}) | all days >=$10 {np.mean(D.w>=10):.1%}, >=$95 {np.sum(D.w>=95)}/{len(D)}')
T,H,L,K=gold(); d=pd.to_datetime(T*60,unit='s'); print('\ngold Dec 31, 2023-26 data:')
for y in(2023,2024,2025):
    k=(d.year==y)&(d.month==12)&(d.day==31)
    if k.sum()>20:
        r=runs(T[k]*60,H[k],L[k],K[k],.001*K[k][0]); m=max(r,key=lambda q:abs(q[2])) if r else None; print('  ',y,'biggest run $%.1f = %.2f%%'%(m[2],100*m[2]/K[k][0]) if m else 'none','day range %.2f%%'%(100*(H[k].max()-L[k].min())/K[k][0]))
print('\ncrypto Dec 31 daily range')
for f in glob.glob('/tmp/claude-tool-results/ef098308*/toolu_*.txt'):
    try: j=json.load(open(f))
    except Exception: continue
    if isinstance(j,list) and j and 'high' in j[0] and len(j)>2000:
        r=[(x['date'][:4],100*(float(x['high'])-float(x['low']))/float(x['open'])) for x in j if x['date'][5:]=='12-31']; print('  ',j[0]['symbol'],', '.join(f'{a} {v:.1f}%' for a,v in r))
