import numpy as np, pandas as pd
import round4 as R
from asia_stop import asia
H, D = R.H, R.D
# 1) independent re-implementation of H-M from the older asia() function + a vectorised filter
a = asia(H, 3.0)                                   # 01->10 long, 3% stop, every weekday
sma = D.c.rolling(200).mean()
on = (D.c > sma).shift(1)                          # yesterday's close above its 200d average
on = on.reindex(a.index)
alt = a.where(on == True, 0.0)[on.notna() & sma.shift(1).reindex(a.index).notna()]
mine = R.h_m(0.30)
j = pd.concat([mine, alt], axis=1, keys=["round4", "independent"]).dropna()
print("1) days compared:", len(j), " max abs diff:", float((j.round4 - j.independent).abs().max()),
      " Sharpe round4/indep:", round(j.round4.mean()/j.round4.std()*252**.5, 3), round(j.independent.mean()/j.independent.std()*252**.5, 3))
# 2) time-zone alignment of the three data files: average H1 range by server hour (US data spike should be at 15:00)
for lo, hi in (("2009", "2014"), ("2015", "2022"), ("2023", "2026")):
    x = H.loc[lo:hi]; rr = ((x.h - x.l) / x.c).groupby(x.index.hour).mean() * 1e4
    print(f"2) {lo}-{hi}: biggest-range hours {list(rr.sort_values(ascending=False).index[:3])}  01h={rr.get(1,np.nan):.1f}bp 15h={rr.get(15,np.nan):.1f}bp")
# 3) mechanism: is the Asia window special, or is this just 'be long gold in uptrends'?
hr = H.copy(); hr["ret"] = hr.c / hr.o - 1; hr["day"] = hr.index.normalize()
hr["on"] = hr.day.map((D.c > sma).shift(1))
hr = hr[hr.on.notna()]
asia_h = hr.index.hour.isin(range(1, 10))
for state in (True, False):
    s = hr[hr.on == state]; m = asia_h[hr.on.values == state]
    print(f"3) trend {'UP  ' if state else 'DOWN'}: avg return per hour  Asia 01-10h = {s.ret[m].mean()*1e4:+.2f}bp   rest of day = {s.ret[~m].mean()*1e4:+.2f}bp   (hours: {m.sum()} / {(~m).sum()})")
# 4) knife-edge check (diagnostic only, NOT used to pick anything)
for n in (100, 150, 200, 250):
    s2 = D.c.rolling(n).mean(); o2 = (D.c > s2).shift(1).reindex(a.index)
    x = a.where(o2 == True, 0.0)[o2.notna()]
    yrs = x.groupby(x.index.year).sum()
    print(f"4) SMA{n}: Sharpe {x.mean()/x.std()*252**.5:.2f}  t {x.mean()/(x.std()/len(x)**.5):.2f}  yrs+ {(yrs>0).sum()}/{len(yrs)}")
for sp in (None, 2.0):
    b = asia(H, sp); x = b.where(on.reindex(b.index) == True, 0.0)[on.reindex(b.index).notna()]
    print(f"4) stop {sp}: Sharpe {x.mean()/x.std()*252**.5:.2f}")
# 5) the unfiltered Asia drift over the same 2009-2026, for comparison
yrs = a.groupby(a.index.year).sum()
print(f"5) NO filter 2009-2026: Sharpe {a.mean()/a.std()*252**.5:.2f}  t {a.mean()/(a.std()/len(a)**.5):.2f}  yrs+ {(yrs>0).sum()}/{len(yrs)}")
f = mine
print("   2015-2022 sum: filter", round(100*f.loc['2015':'2022'].sum(),1), "% vs no filter", round(100*a.loc['2015':'2022'].sum(),1), "%")
# 6) where are we now?
print(f"6) last close {D.c.iloc[-1]:.2f} on {D.index[-1].date()}, 200d avg {sma.iloc[-1]:.2f} -> filter is {'ON (trades allowed)' if D.c.iloc[-1] > sma.iloc[-1] else 'OFF (no trades)'}; "
      f"% of days filter ON in 2026: {100*(D.c>sma).loc['2026'].mean():.0f}%")
