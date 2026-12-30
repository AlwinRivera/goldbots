import numpy as np
s=open('/home/claude/goldbots/research/r34.py').read(); exec(s.split("S={m:k0")[0].replace("'GBPJPY':(hst('XMGlobal-Real 29/GBPJPY5.hst'),.026,120),'AUDJPY':(hst('XMGlobal-Real 29/AUDJPY5.hst'),.016,120)",""))
exec("def onestep"+s.split("def onestep")[1].split("B={'B2")[0])
SW={'GOLD':.5,'USDJPY':.01,'EURJPY':.01}
def modeC(D,cost,start,sw):
    D=D[D.index.dayofweek<5]; day=D.index.normalize(); mn=np.asarray(D.index.hour*60+D.index.minute); o,h,l,c=[D[k].values for k in 'ohlc']
    st=np.r_[0,np.flatnonzero(np.diff(day.asi8))+1]; en=np.r_[st[1:],len(D)]; res={}; two=0; held=0; ntr=0
    for q in range(1,len(st)-1):
        a,b=st[q],en[q]; pa,pb=st[q-1],en[q-1]; H,L=h[pa:pb].max(),l[pa:pb].min(); R=H-L; i0=a+np.searchsorted(mn[a:b],start); i1=a+np.searchsorted(mn[a:b],1380)
        if R<=0 or i0>=i1 or h[a:i0].max(initial=-9)>=H or l[a:i0].min(initial=9e9)<=L or not L<o[i0]<H: continue
        x1=st[q+1]+np.searchsorted(mn[st[q+1]:en[q+1]],start); x1=min(x1,len(c)-1); tot=0; k0=0
        for s,e in ((1,H),(-1,L)):
            f=next((j for j in range(i0,i1) if (h[j]>=e if s>0 else l[j]<=e)),None)
            if f is None: continue
            k0+=1; r=None; k=f
            if (l[f]<=e-R if s>0 else h[f]>=e+R): r=-1.
            else:
                for k in range(f+1,x1):
                    if (l[k]<=e-R if s>0 else h[k]>=e+R): r=-1.;break
                    if (h[k]>=e+2*R if s>0 else l[k]<=e-2*R): r=2.;break
                if r is None: r=(o[x1]-e)*s/R; k=x1
            if k>=b: r-=sw/R; held+=1
            tot+=r-cost/R; ntr+=1
        if k0: res[day[a]]=tot
        two+=k0==2
    return pd.Series(res),ntr,two,held
A=pd.DataFrame({m:k0(*v) for m,v in MK.items()}); Cc={}
for m,v in MK.items():
    s,n,two,held=modeC(*v,SW[m]); Cc[m]=s; s=s['2012':]; print(f'{m} C: per day {s.mean():+.3f}R t {s.mean()/s.std()*len(s)**.5:+.1f} (2019+ {s["2019":].mean():+.3f}), both sides filled {two/len(Cc[m]):.0%}, held overnight {held/n:.0%} | A {A[m].dropna().mean():+.3f}R')
C=pd.DataFrame(Cc); rng=np.random.default_rng(2)
idx=A.index.union(C.index); idx=idx[(idx>='2012')&(idx<='2026-11-20')]
T={'A laptop on all day':A.reindex(idx).sum(axis=1),'C morning only':C.reindex(idx).sum(axis=1)}
for nm,d0 in T.items():
    print(nm,f'avg/day {d0.mean():+.3f}R t {d0.mean()/d0.std()*len(d0)**.5:.1f}')
    for r in (.5,.75,1.): d=d0*r; m=d.groupby(d.index.to_period("M")).sum(); p,t=onestep(d); print(f'   {r}%: month {m.mean():+.2f}% losing {np.mean(m<0):.0%} worst {m.min():.1f}% pass {p:.0%} median {t:.1f} mo, days<=-3% {np.mean(d<=-3):.2%}')
a=[]
for _ in range(8): d=T['A laptop on all day']*.75*(rng.random(len(idx))>.4); a.append(onestep(d,15))
print('A missing 40%% of days, 0.75%%: pass %.0f%%, median %.1f months'%(100*np.mean([x[0] for x in a]),np.mean([x[1] for x in a])))
