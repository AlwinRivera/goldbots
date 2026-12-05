import numpy as np, pandas as pd
import round5 as R5, round8 as R8, k0_check as K
ev = lambda i, r, h, l: True
s = K.run(R5.SILVER_H, 0.0, ev)
g = K.run(R8.GOLD_ALL, 0.30, ev)
print("silver median stop", s.stop.median(), "median price-ish years", s.index.min(), s.index.max())
for sp in (0.02, 0.03, 0.04, 0.05):
    x = s.R - sp / s.stop
    print(f"silver net spread {sp}: mean {x.mean():+.4f}R t {x.mean()/(x.std()/len(x)**.5):.2f}  2015+ {x[x.index.year>=2015].mean():+.4f}")
j = g.R.to_frame("g").join(s.R.to_frame("s"), how="inner")
print("same-day trades", len(j), "corr", round(j.g.corr(j.s), 2), "same direction share", (np.sign(g.dir.reindex(j.index)) == np.sign(s.dir.reindex(j.index))).mean())
print("both stopped (R<-0.9) same day share of joint days", ((j.g < -0.9) & (j.s < -0.9)).mean(), " gold stop rate", (g.R < -0.9).mean())
s.to_csv("k0_silver_trades.csv")
