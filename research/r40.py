import json,glob,numpy as np,pandas as pd
F={}
for f in glob.glob('/tmp/claude-tool-results/ef098308*/toolu_*.txt'):
    try:
        j=json.load(open(f))
        if isinstance(j,list) and 'high' in j[0] and len(j)>2000: F[j[0]['symbol']]=pd.DataFrame(j).sort_values('date').drop_duplicates('date').reset_index(drop=True)
    except Exception: pass
# spread %, swap long %, swap short % per night
K={'ETHUSD':(1.5/1565,.65/1565,.43/1565),'XRPUSD':(.006,.00066/.744,.00066/.744),'SOLUSD':(.003,.0503/59.2,.0503/59.2),'BTCUSD':(10/48560,19.6/48560,13.1/48560)}
def rep(n,x):
    for lab,c in(('gross','g'),('after spread','s'),('after spread+swap','n')):
        v=x[c]; dm=x.groupby('d')[c].mean(); print(f'  {n:10s}{lab:18s} n {len(x):5d} {v.mean():+.3f}R t {dm.mean()/dm.std()*len(dm)**.5:+.1f}')
for p,(sp,sl,ss) in K.items():
    D=F[p]; h,l,c=[D[k].values.astype(float) for k in('high','low','close')]; o=D.open.values.astype(float); T=[]
    for i in range(1,len(D)-1):
        H,L=h[i-1],l[i-1]; R=H-L
        if R/L<.002 or not L<o[i]<H: continue   # crypto days open where the last closed
        for s in(1,-1):
            e=H if s>0 else L; st=L if s>0 else H; tp=e+s*2*R
            if not (h[i]>=H if s>0 else l[i]<=L): continue
            r=None
            for k in range(i,min(i+10,len(D))):
                if (l[k]<=st if s>0 else h[k]>=st): r=-1;break
                if (h[k]>=tp if s>0 else l[k]<=tp): r=2;break
            if r is None: r=(c[k]-e)*s/R
            T.append((i,D.date[i][:4],s,r,r-sp*e/R,r-(sp+(k-i)*(sl if s>0 else ss))*e/R,R/e))
    x=pd.DataFrame(T,columns='d y s g s_ n rr'.split()).rename(columns={'s':'side','s_':'s'}); print(p,D.date.iloc[0],'median range %.1f%%'%(100*x.rr.median()),'median range last yr %.1f%%'%(100*x.rr[-300:].median())); rep('all',x)
    m=len(x)//2; rep('1st half',x[:m]); rep('2nd half',x[m:]); 
    for s in(1,-1): print('   ','buys' if s>0 else 'sells','%+.3f'%x[x.side==s].n.mean())
