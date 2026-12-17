exec(open('sweep.py').read().split("E={k:entries(k)")[0])
# daily closes for trend filter
dc=np.array([C[(dayidx[i+1]-1) if i+1<len(dayidx) else len(C)-1] for i in range(len(dayidx))])
def ma(n): return np.array([dc[max(0,i-n):i].mean() if i>=n else np.nan for i in range(len(dc))])
MA={20:ma(20),50:ma(50)}
def entries2(kind):
    out=[]
    for di in range(5,len(dayidx)):
        a=dayidx[di]; b=dayidx[di+1] if di+1<len(dayidx) else len(C)
        if kind=='weekly':
            if di%5: continue
            pa=dayidx[di-5]; hi,lo=H[pa:a].max(),L[pa:a].min(); D=(hi-lo)/4; b=dayidx[min(di+5,len(dayidx)-1)]; ok=range(a,b)
        elif kind=='daily':
            pa=dayidx[di-1]; hi,lo=H[pa:a].max(),L[pa:a].min(); D=(hi-lo)/2; ok=[k for k in range(a,b) if M[k]>=120]
        else:
            t0=930 if kind=='ny' else 600
            r=[k for k in range(a,b) if t0<=M[k]<t0+30]
            if len(r)<2: continue
            hi,lo=H[r].max(),L[r].min(); D=(hi-lo)/2+0.1; ok=[k for k in range(a,b) if M[k]>=t0+30]
        if D<1 or D>80: continue
        for k in ok:
            if C[k]>hi: out.append((k,1,D,di)); break
            if C[k]<lo: out.append((k,-1,D,di)); break
    return out
E={k:entries2(k) for k in ['daily','london','ny','weekly']}
print({k:len(v) for k,v in E.items()},flush=True)
rows=[]
for kind,filt,trail,addf,hold in itertools.product(['daily','london','ny','weekly'],[0,20,50],[1.5,2],[0.5,0.25],[2,5,10]):
    ents=[(k,d,D,di) for k,d,D,di in E[kind] if filt==0 or (not np.isnan(MA[filt][di]) and (dc[di-1]-MA[filt][di])*d>0)]
    if len(ents)<60: continue
    r=np.array([sim(k,d,D,1,trail,addf,hold,6.58) for k,d,D,di in ents],dtype=float); ok=~np.isnan(r)
    yr=np.array([Dy[k]<20250101 for k,_,_,_ in ents])
    a,b2=r[ok&yr],r[ok&~yr]
    rows.append((min(np.mean(a>=100),np.mean(b2>=100)),np.mean(r[ok]>=100),np.mean(r[ok]>=1000),np.mean(a>=100),np.mean(b2>=100),np.mean(r[ok]<0.5),r[ok].max(),r[ok].mean(),kind,filt,trail,addf,hold,ok.sum()))
rows.sort(reverse=True)
print('minHalf P>=100 P>=1000  23-24  25-26 bust   best     avg  entry  trendMA trail addf hold n')
for x in rows[:14]: print(f'{x[0]:.2%} {x[1]:.2%} {x[2]:.2%}  {x[3]:.2%} {x[4]:.2%} {x[5]:.0%} ${x[6]:7,.0f} ${x[7]:6.2f}  {x[8]:6s} {x[9]:3} {x[10]:4} {x[11]:4} {x[12]:3} {x[13]}')
print('\nby P>=1000:'); 
for x in sorted(rows,key=lambda x:x[2],reverse=True)[:6]: print(f'{x[2]:.2%} P>=100 {x[1]:.2%} best ${x[6]:,.0f} {x[8]} ma{x[9]} trail{x[10]} addf{x[11]} hold{x[12]} n{x[13]}')
