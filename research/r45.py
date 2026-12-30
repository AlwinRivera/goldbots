import numpy as np,re
s=open('research/r26.py').read().split("print('S-ASIA'")[0].replace("COST={'EURJPY':1.8,'GBPJPY':2.6,'AUDJPY':1.6}","COST={'EURJPY':2.5,'GBPJPY':2.7,'AUDJPY':2.4}")
s=s.replace("out.append((day[a0]<17897,(r-cst)/R,(r-2*cst)/R,r/R))","out.append((day[a0],(r-cst)/R,R,k-f))").split("    x=np.array(out)")[0]+"    return np.array(out)\n"
s=s.replace("r=-R\n                else:","r=-R;k=f\n                else:")
g={}; exec(s,g); A=g['run'](120,600,990); B=g['run'](600,990,1380)
t=lambda v:v.mean()/v.std()*len(v)**.5
for n,x in(('S-ASIA',A),('S-LON',B)):
    h=x[:,0]<17897; print(n,len(x),f'net {x[:,1].mean():+.3f}R t {t(x[:,1]):+.1f} halves {x[h,1].mean():+.3f}/{x[~h,1].mean():+.3f} win {np.mean(x[:,1]>0):.0%} median hold {np.median(x[:,3])/12:.1f}h; 0.10 lot risks $',np.round(np.quantile(x[x[:,0]>19723,2]*100/162.4,[.1,.5,.9]),2))
X=np.vstack([A,B]); d=X[:,0]; o=np.argsort(d,kind='stable'); X=X[o]; days,ix=np.unique(X[:,0],return_index=True); D=np.split(X,ix[1:]); print('trades/day',len(X)/len(days))
rec=X[X[:,0]>19723,2]*100/162.4; rng=np.random.default_rng(45); m0=X[:,1].mean()
for edge in(1,0):
    for rk in(.05,.10,.15,.20):
        N=4000; e=[];h20=h95=0;life=[];w5=[]
        for _ in range(N):
            w=5.35;top=w;k=0
            for t_ in range(126):
                if t_%10==0:k=rng.integers(0,len(D)-10)
                w0=w
                for r in D[k+t_%10]:
                    u=rec[rng.integers(len(rec))]; un=np.floor(max(w0*rk/u,1)*10)/10
                    if un*u<=max(.15,rk)*w0: w+=un*u*(r[1]-(0 if edge else m0+.045))
                w=max(w,0);top=max(top,w)
                if t_==4:w5.append(w)
                if w>=95 or w<1.2:break
            if t_<4:w5.append(w)
            h20+=top>=20;h95+=w>=95;e.append(w);life.append(t_+1)
        print(f'{"history" if edge else "costs only"} risk {rk:.0%}: after 1 week median ${np.median(w5):.2f} (10-90%: {np.quantile(w5,.1):.2f}-{np.quantile(w5,.9):.2f}) | 6 mo reach $20 {h20/N:.1%} $95 {h95/N:.1%} under $1.20 {np.mean(np.array(e)<1.2):.0%} median end ${np.median(e):.2f}',flush=True)
