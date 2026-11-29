import numpy as np, pandas as pd
import round4 as R
from asia_stop import asia
H, D = R.H, R.D
a = asia(H, 3.0); sma = D.c.rolling(200).mean()
on = (D.c > sma).shift(1).reindex(a.index)
def st(x, label):
    yrs = x.groupby(x.index.year).sum()
    print(f"{label:38s} days={len(x):5d}  mean={x.mean()*1e4:+.2f}bp/day  Sharpe={x.mean()/x.std()*252**.5:.2f}  t={x.mean()/(x.std()/len(x)**.5):.2f}  yrs+ {(yrs>0).sum()}/{len(yrs)}")
st(a[on == True],  "Asia drift on UPTREND days only")
st(a[on == False], "Asia drift on DOWNTREND days only")
st(a.loc[:'2017'], "Asia drift (no filter) 2009-2017")
st(a.loc['2018':], "Asia drift (no filter) 2018-2026")
st(a.loc['2015':'2022'], "Asia drift (no filter) 2015-2022")
b = asia(H.assign(o=H.o), 3.0)
import asia_stop, hyp
hyp.SPREAD = 0.60; asia_stop.SPREAD = 0.60
st(asia_stop.asia(H, 3.0), "Asia drift (no filter) at 2x spread")
