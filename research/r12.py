exec(open('r10.py').read().split("def st(")[0])
exec("def st("+open('r10.py').read().split("def st(")[1].split("base=t.R.mean()")[0])
c=dd.c
for L in [21,63,252]: f[f'm{L}']=np.sign(c-c.shift(L)).shift(1)
t2=t.merge(f[['date','m21','m63','m252']],left_on='day',right_on='date',suffixes=('','_y')).dropna(subset=['m252'])
base=t2.R.mean(); st(t2,'ALL (with 12m history)',0)
for L in [21,63,252]: st(t2[np.sign(t2.dir)==t2[f'm{L}']],f'A: breakout agrees with {L}d momentum',base)
for L in [21,63,252]: st(t2[np.sign(t2.dir)==-t2[f'm{L}']],f'   (against {L}d momentum)',base)
# B standalone monthly TSMOM
dd2=dd.copy(); dd2['ret']=dd2.c.diff(); atr20=tr.rolling(20).mean()
dd2['mo']=dd2.date.dt.to_period('M')
for L in [21,63,252]:
    sig=np.sign(c-c.shift(L)); first=dd2.groupby('mo').head(1).index
    pos=pd.Series(np.nan,index=dd2.index); pos[first]=sig[first]; pos=pos.ffill().shift(1)
    size=(1/atr20).shift(1); pnl=pos*size*dd2.ret - abs(pos.diff().fillna(0))*size*0.5
    pnl=pnl[dd2.date>='2010-03-01'].dropna(); mon=pnl.groupby(dd2.loc[pnl.index,'mo']).sum()
    h=len(mon)//2; t_=mon.mean()/mon.std()*np.sqrt(len(mon))
    print(f'B: TSMOM {L}d monthly: Sharpe {mon.mean()/mon.std()*np.sqrt(12):.2f} t {t_:.2f} halves {mon[:h].mean():+.3f}/{mon[h:].mean():+.3f} (units: ATR-risk per month)')
