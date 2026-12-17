exec(open('sweep2.py').read().split("E={k:entries2(k)")[0])
import collections
# group trading days into weeks (Mon-Fri) using daynum & date
import datetime as dt
dates=[dt.date(int(str(Dy[dayidx[i]])[:4]),int(str(Dy[dayidx[i]])[4:6]),int(str(Dy[dayidx[i]])[6:])) for i in range(len(dayidx))]
wk=np.array([d.isocalendar()[0]*100+d.isocalendar()[1] for d in dates])
def week_ny(di_list,trail,addf,filt,eq=5.0):
    # chain NY ORB pyramid shots within the week; each holds until stopped or Friday close
    last_di=di_list[-1]; fri_end=dayidx[last_di+1]-1 if last_di+1<len(dayidx) else len(C)-1
    i_di=0
    while i_di<len(di_list) and eq>=0.5:
        di=di_list[i_di]; a=dayidx[di]; b=dayidx[di+1] if di+1<len(dayidx) else len(C)
        r=[k for k in range(a,b) if 930<=M[k]<960]
        if len(r)<2: i_di+=1; continue
        hi,lo=H[r].max(),L[r].min(); D=(hi-lo)/2+0.1
        ent=None
        if 1<=D<=40:
            for k in range(a,b):
                if M[k]<960: continue
                if C[k]>hi: ent=(k,1);break
                if C[k]<lo: ent=(k,-1);break
        if ent and filt:
            if np.isnan(MA[filt][di]) or (dc[di-1]-MA[filt][di])*ent[1]<=0: ent=None
        if not ent: i_di+=1; continue
        k,d=ent
        eq,kend=simw(k,d,D,trail,addf,eq,fri_end)
        # move to the day after the trade ended
        nd=daynum[kend]; i_di=next((j for j,x in enumerate(di_list) if daynum[dayidx[x]]>nd),len(di_list))
    return eq
def simw(i0,d,D,trail,addf,eq0,end):
    px=C[i0]+d*SP/2; q0=min(eq0/(trail*D),eq0*LEV/px*0.85)
    if q0<0.1: return eq0,i0
    pos=[(px,q0)]; stop=px-d*trail*D; last=px
    for k in range(i0+1,end+1):
        if (d>0 and L[k]<=stop) or (d<0 and H[k]>=stop): return max(0,eq0+sum(q*(stop-p)*d for p,q in pos)),k
        cur=H[k] if d>0 else L[k]
        while (cur-last)*d>=D:
            last+=d*D; ns=last-d*trail*D; stop=max(stop,ns) if d>0 else min(stop,ns)
            eqs=eq0+sum(q*(stop-p)*d for p,q in pos); eqn=eq0+sum(q*(last-p)*d for p,q in pos)
            marg=sum(q*last/LEV for p,q in pos); add=addf*min(max(0,eqs)/abs(last-stop),max(0,eqn-marg)*0.85*LEV/last)
            if add>=0.1: pos.append((last+d*SP/2,add))
    return max(0,eq0+sum(q*(C[end]-p)*d for p,q in pos)),end
weeks=collections.OrderedDict()
for i,w in enumerate(wk): weeks.setdefault(w,[]).append(i)
weeks=[v for v in weeks.values() if len(v)>=4 and v[0]>=60]
def report(name,vals):
    v=np.array(vals); print(f'{name:44s} weeks={len(v)} | >=$20 {np.mean(v>=20):5.1%} | >=$50 {np.mean(v>=50):5.1%} | >=$100 {np.mean(v>=100):5.1%} | bust {np.mean(v<0.5):4.0%} | avg ${v.mean():5.2f} | best ${v.max():,.0f}')
for trail,addf,filt in [(1.5,0.5,0),(1.5,0.5,20),(1.5,1.0,0),(2,0.5,0)]:
    report(f'nightly NY pyramid trail{trail} adds{addf} ma{filt}',[week_ny(w,trail,addf,filt) for w in weeks])
# weekly breakout pyramid: entry from Monday on break of last week's range, hold to Friday
def week_weekly(w,trail,addf,filt,eq=5.0):
    di=w[0]
    if di<5: return eq
    pa=dayidx[di-5]; a=dayidx[di]; end=(dayidx[w[-1]+1]-1) if w[-1]+1<len(dayidx) else len(C)-1
    hi,lo=H[pa:a].max(),L[pa:a].min(); D=(hi-lo)/4
    if D<1: return eq
    for k in range(a,end):
        d=1 if C[k]>hi else (-1 if C[k]<lo else 0)
        if d:
            if filt and (np.isnan(MA[filt][di]) or (dc[di-1]-MA[filt][di])*d<=0): return eq
            return simw(k,d,D,trail,addf,eq,end)[0]
    return eq
for trail,addf,filt in [(1.5,0.5,50),(1.5,0.5,0),(2,0.5,50),(1.5,1.0,50)]:
    report(f'weekly-breakout pyramid trail{trail} adds{addf} ma{filt}',[week_weekly(w,trail,addf,filt) for w in weeks])
# sanity: only ONE NY shot per week (Monday's), held to Friday
one=[]
for w in weeks:
    v=week_ny(w[:1],1.5,0.5,0)  # di_list only Monday -> fri_end = Monday end; so extend:
one=None
def one_shot(w,trail=1.5,addf=0.5,eq=5.0):
    end=(dayidx[w[-1]+1]-1) if w[-1]+1<len(dayidx) else len(C)-1
    for di in w:
        a=dayidx[di]; b=dayidx[di+1] if di+1<len(dayidx) else len(C)
        r=[k for k in range(a,b) if 930<=M[k]<960]
        if len(r)<2: continue
        hi,lo=H[r].max(),L[r].min(); D=(hi-lo)/2+0.1
        if not 1<=D<=40: continue
        for k in range(a,b):
            if M[k]<960: continue
            if C[k]>hi: return simw(k,1,D,trail,addf,eq,end)[0]
            if C[k]<lo: return simw(k,-1,D,trail,addf,eq,end)[0]
    return eq
report('ONE NY pyramid shot per week, hold to Fri',[one_shot(w) for w in weeks])
