import numpy as np, pandas as pd
import round4 as R, round5 as R5, round6 as R6
for name, H in (("GOLD", R5.GOLD_H), ("SILVER", R5.SILVER_H)):
    R5.use(H); R5.costs(False)
    g = R6.g1(0.0); g.index = pd.to_datetime(g.index)
    t = g.mean() / (g.std() / len(g) ** .5)
    price = R.D.c.mean()
    print(f"{name} G-1 GROSS momentum: mean {g.mean()*1e4:+.2f} bp/trade  t {t:.2f}  "
          f"(reversal would earn {-g.mean()*1e4:+.2f} bp gross; typical spread cost {0.30/price*1e4 if name=='GOLD' else 0.03/price*1e4:.2f} bp)")
R5.use(R5.GOLD_H); R5.costs(False)
g = R6.g3(0.0); print(f"GOLD G-3 GROSS: mean {g.mean()*1e4:+.2f} bp/trade  t {g.mean()/(g.std()/len(g)**.5):.2f}")
