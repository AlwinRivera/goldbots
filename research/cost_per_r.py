import numpy as np, pandas as pd
import round4 as R, round5 as R5
orb = pd.read_csv("orb_all_years.csv")
# NR7 stop distances (R in price units) from the exact H-K rules
R5.use(R5.GOLD_H); rng = R.D.h - R.D.l; rd = []
for i in range(6, len(R.DAYS) - 1):
    if not (rng.iloc[i] < rng.iloc[i-6:i].min()): continue
    rd.append(rng.iloc[i])                       # stop distance ~ yesterday's range (entry at one edge, stop at other)
rd = pd.Series(rd, index=[R.DAYS[i] for i in range(6, len(R.DAYS)-1) if rng.iloc[i] < rng.iloc[i-6:i].min()])
for spread in (0.30, 0.20, 0.15):
    print(f"spread ${spread:.2f}:  ORB cost/trade = {np.mean(spread/orb.stop):.3f}R (median stop ${orb.stop.median():.2f}) | "
          f"NR7 2023-26 cost/trade = {np.mean(spread/rd.loc['2023':]):.3f}R (median stop ${rd.loc['2023':].median():.2f})")
print(f"trades per month: ORB {len(orb)/ (len(set(pd.to_datetime(orb.time).dt.to_period('M')))):.1f}, NR7 {len(rd.loc['2023':])/47:.1f}")
