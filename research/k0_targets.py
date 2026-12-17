import pandas as pd,numpy as np
h=pd.read_pickle('h1_2023_2026.pkl'); h['d']=h.index.normalize()
days=sorted(h.d.unique()); COST=0.40
out={k:[] for k in [2,3,4,6,8]}; meta=[]
for i in range(1,len(days)):
    y=h[h.d==days[i-1]]; t=h[h.d==days[i]]
    if len(y)<10 or len(t)<10: continue
    H,L=y.h.max(),y.l.min(); rng_=H-L
    pre=t[t.index.hour<2]
    if len(pre) and (pre.h.max()>=H or pre.l.min()<=L): continue
    s=t[(t.index.hour>=2)&(t.index.hour<23)]
    side=None
    for ts,b in s.iterrows():
        up=b.h>=H; dn=b.l<=L
        if up and dn: side='both';break
        if up: side=1;entry_i=ts;break
        if dn: side=-1;entry_i=ts;break
    if side is None: continue
    meta.append((days[i],rng_))
    for k in out:
        if side=='both': out[k].append(-1-COST/rng_); continue
        e=H if side==1 else L; sl=L if side==1 else H; tp=e+side*k*rng_
        rest=s[s.index>=entry_i]; r=None
        for j,(ts,b) in enumerate(rest.iterrows()):
            hit_sl=(b.l<=sl) if side==1 else (b.h>=sl)
            hit_tp=(b.h>=tp) if side==1 else (b.l<=tp)
            if j==0: hit_tp=hit_tp and ((b.c-tp)*side>=0)  # entry bar: require close beyond tp
            if hit_sl: r=-1;break
            if hit_tp: r=k;break
        if r is None: r=(rest.c.iloc[-1]-e)*side/rng_
        out[k].append(r-COST/rng_)
m=pd.DataFrame(meta,columns=['day','stop'])
for k,v in out.items():
    v=np.array(v); print(f'target {k}R: n={len(v)} avgR={v.mean():+.3f} t={v.mean()/v.std()*np.sqrt(len(v)):.2f} hit-target={np.mean(v>k-0.5):.0%}')
    m[f'R{k}']=v
m.to_csv('k0_targets_2023.csv',index=False)
