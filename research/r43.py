import numpy as np,pandas as pd,glob
U='/mnt/user-data/uploads/'
def fx(p):
    dt=np.dtype([('t','<i8'),('o','<f8'),('h','<f8'),('l','<f8'),('c','<f8'),('v','<i8'),('s','<i4'),('r','<i8')])
    b=np.fromfile(f'{U}XMGlobal-Real 29/{p}5.hst',dtype=dt,offset=148); return b['t']//60,b['h'],b['l'],b['c']
def gold():
    D=pd.concat([pd.read_csv(f,header=None) for f in glob.glob(U+'dev/GoldTurboScalper/data/GOLD_M1*.csv')]); D.index=pd.to_datetime(D[0]+' '+D[1],format='%Y.%m.%d %H:%M'); D=D[~D.index.duplicated()].sort_index()
    R=D.resample('5min').agg({3:'max',4:'min',5:'last'}).dropna(); return ((R.index-pd.Timestamp('1970-01-01'))//pd.Timedelta(minutes=1)).values,R[3].values,R[4].values,R[5].values
def run(T,H,L,C,sp,mode,rr):
    out=[]; NL,NH,NC=-L,-H,-C; day=T//1440; mn=T%1440; st=np.flatnonzero(np.r_[True,day[1:]!=day[:-1]]); en=np.r_[st[1:],len(T)]
    for a,b in zip(st,en):
        d=day[a]
        if (d+4)%7 in(0,6) or d<10957: continue
        m=mn[a:b]; w0=a+np.searchsorted(m,840); w1=a+np.searchsorted(m,1050); e=a+np.searchsorted(m,1380); l0=a+np.searchsorted(m,600)
        if w1-w0<36 or w0-l0<40 or e<=w1: continue
        # work in "buy" orientation for both sides: side -1 uses negated prices
        if mode=='F':
            q=np.arange(max(0,w0-400),w1); g=T[q]//15; u,ix=np.unique(g,return_index=True); h15=np.maximum.reduceat(H[q],ix); l15=np.minimum.reduceat(L[q],ix); 
            sh=[(u[z+3]*15+15,h15[z],u[z]) for z in range(3,len(u)-3) if h15[z]>=h15[z-3:z+4].max()]; sl_=[(u[z+3]*15+15,l15[z],u[z]) for z in range(3,len(u)-3) if l15[z]<=l15[z-3:z+4].min()]
        else: LH,LL=H[l0:w0].max(),L[l0:w0].min()
        S=[]   # setups: k, side, mid, stop, opposing level
        for s in(1,-1):
            lo,hi,cl=(L,H,C) if s>0 else(NH,NL,NC); i=w0; used=None
            while i<w1:
                if mode=='F':
                    A=[x for x in(sl_ if s>0 else sh) if x[0]<=T[i] and T[i]//15-x[2]<=48]; B=[x for x in(sh if s>0 else sl_) if x[0]<=T[i] and T[i]//15-x[2]<=48]
                    if not A or not B: i+=1; continue
                    lv,op,idl=s*A[-1][1],s*B[-1][1],A[-1][2]
                else: lv,op,idl=(LL,LH,0) if s>0 else(-LH,-LL,0)
                if idl==used or lo[i]>=lv: i+=1; continue
                j=next((z for z in range(i,min(i+3,w1)) if cl[z]>lv),None)
                if j is None: i+=3; continue
                k=next((z for z in range(max(j,i+2),min(j+13,w1)) if lo[z]>hi[z-2]),None)
                if k is None: i=j+1; continue
                S.append((k,s,(lo[k]+hi[k-2])/2,lo[i:k+1].min()-1.5*sp,op)); used=idl if mode=='F' else None; i=k+1
        S.sort(); busy=0; n=0
        for k,s,mid,sl,op in S:
            if k<busy or n>=2: continue
            lo,hi,cl=(L,H,C) if s>0 else(NH,NL,NC); R=mid-sl
            if s<0: ent_shift=0.; ex=-sp      # short: enters at bid, exits at ask -> negated exit price is worse by sp
            else: ent_shift=sp; ex=0.          # long: fills when ask touches
            tp=mid+rr*R if rr else op
            if tp-mid<R or R<=0: continue
            f=next((z for z in range(k+1,min(k+5,e)) if lo[z]+ent_shift<=mid),None)
            if f is None: continue
            r=None
            for z in range(f,e):
                if lo[z]+ex<=sl: r=-1.;break
                if z>f and hi[z]+ex>=tp: r=(tp-mid)/R;break
            else: z=e-1; r=(cl[z]+ex-mid)/R
            out.append((d,r,R)); busy=z+1; n+=1
    return pd.DataFrame(out,columns=['d','r','R'])
def line(x):
    if len(x)<30: return f'n {len(x)}'
    return f'n {len(x):4d} win {np.mean(x.r>0):.0%} {x.r.mean():+.3f}R t {x.r.mean()/x.r.std()*len(x)**.5:+.1f}'
Y=lambda y:(pd.Timestamp(f'{y}-01-01')-pd.Timestamp('1970-01-01')).days
if __name__=='__main__':
    from multiprocessing import Pool
    J=[];P=Pool()
    for nm,D,sp,cuts in(('EURUSD',fx('EURUSD'),1e-4,((2012,2027),(2012,2019),(2019,2027),(2000,2012))),('GOLD',gold(),.20,((2023,2027),(2023,2025),(2025,2027)))):
        for mode in'LF':
            for rr in(2.5,3,0):
                J.append((nm,mode,rr,cuts,P.apply_async(run,(*D,sp,mode,rr)),P.apply_async(run,(*D,1e-9,mode,rr))))
    for nm,mode,rr,cuts,x,z in J:
        x,z=x.get(),z.get()
        print(nm,{'L':'London range','F':'M15 swing'}[mode],f'{rr}R' if rr else 'opposing level',f'median stop {x.R.median()*(1e4 if nm=="EURUSD" else 1):.1f}',flush=True)
        for a,b in cuts: print(f'   {a}-{b-1}: with spread {line(x[(x.d>=Y(a))&(x.d<Y(b))])} | zero spread {line(z[(z.d>=Y(a))&(z.d<Y(b))])}')
