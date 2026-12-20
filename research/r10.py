import numpy as np, pandas as pd
D='/mnt/user-data/uploads/dev/GoldTurboScalper/data/'
def ld(f):
    a=np.genfromtxt(D+f,delimiter=',',dtype=None,encoding=None)
    return pd.DataFrame({'d':[int(x[0].replace('.','')) for x in a],'h':[x[3] for x in a],'l':[x[4] for x in a],'c':[x[5] for x in a]})
h1=pd.concat([ld('GOLD_H1_2009_2014.csv'),ld('GOLD_H1_2015_2022.csv')])
z=np.load('/home/claude/scalp/m1.npz'); m=pd.DataFrame({'d':z['day'],'h':z['h'],'l':z['l'],'c':z['c']})
x=pd.concat([h1,m]); dd=x.groupby('d').agg(h=('h','max'),l=('l','min'),c=('c','last')).reset_index()
dd['date']=pd.to_datetime(dd.d.astype(str))
def mid(n): return (dd.h.rolling(n).max()+dd.l.rolling(n).min())/2
tk,kj=mid(9),mid(26); top=np.fmax((tk+kj)/2,mid(52)).shift(26); bot=np.fmin((tk+kj)/2,mid(52)).shift(26)
tr=np.maximum(dd.h-dd.l,np.maximum(abs(dd.h-dd.c.shift()),abs(dd.l-dd.c.shift()))); atr=tr.rolling(20).mean(); atrmed=atr.rolling(100).median()
rng=dd.h-dd.l
# features known at the START of the trade day = values of the PREVIOUS day row
f=pd.DataFrame({'date':dd.date})
f['above']=(dd.c>top); f['below']=(dd.c<bot); f['tkup']=(tk>kj)
f['inside']=(dd.h<dd.h.shift())&(dd.l>dd.l.shift()); f['nr4']=rng<=rng.rolling(4).min()
f['lowvol']=atr<atrmed; f['mom5']=np.sign(dd.c-dd.c.shift(5))
f=f.shift(1); f['date']=dd.date
t=pd.read_csv('/home/claude/research/k0_gold_trades.csv',parse_dates=['day']).merge(f,left_on='day',right_on='date')
t=t[t.day>='2010-03-01'].dropna(subset=['mom5'])
def st(x,lab,base):
    r=x.R.values; n=len(r); tt=r.mean()/r.std()*np.sqrt(n); h=n//2; y=x.groupby(x.day.dt.year).R.sum()
    ok=tt>=3 and r.mean()>=1.5*base and r[:h].mean()>0 and r[h:].mean()>0 and (y>0).mean()>=0.6 and r.mean()-0.03>0
    print(f'{lab:34s} n={n:4d} avgR={r.mean():+.3f} t={tt:5.2f} halves {r[:h].mean():+.3f}/{r[h:].mean():+.3f} yrs+ {(y>0).mean():.0%}  {"PASS" if ok else ""}')
base=t.R.mean(); st(t,'ALL (2010-26)',0)
d=t.dir
st(t[((d>0)&t.above)|((d<0)&t.below)],'F1 cloud agrees',base)
st(t[((d>0)&t.tkup.astype(bool))|((d<0)&~t.tkup.astype(bool))],'F2 TK agrees',base)
st(t[t.inside.astype(bool)],'F3 inside day',base)
st(t[t.nr4.astype(bool)],'F4 NR4',base)
st(t[t.lowvol.astype(bool)],'F5 low vol',base)
st(t[~t.lowvol.astype(bool)],'F6 high vol',base)
st(t[np.sign(d)==t.mom5],'F7 with 5d momentum',base)
st(t[np.sign(d)==-t.mom5],'F8 against 5d momentum',base)
st(t[t.day.dt.dayofweek<=1],'F9 Mon/Tue',base)
st(t[t.day.dt.dayofweek>=3],'F10 Thu/Fri',base)
