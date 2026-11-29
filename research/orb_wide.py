import numpy as np, pandas as pd
import bt, refine
from bt import load_m1, Sim
P = "/mnt/user-data/uploads/dev/GoldTurboScalper/data/"
def wide_entries(ctx):
    out = []
    for day, re_, hi, lo, after in refine.orb_days(ctx):
        for k in range(len(after) - 1):
            c = after["c"].iloc[k]; d = 1 if c > hi else (-1 if c < lo else 0)
            if d == 0: continue
            ref = lo if d > 0 else hi
            stop = abs(after["o"].iloc[k + 1] - ref) + 0.10
            if 1.0 <= stop <= 60: out.append({"time": after.index[k + 1], "dir": d, "stop": stop, "tp_r": 2.0, "_end": 19})
            break
    return out
res = {}
for spread in (0.0, 0.30):
    bt.SPREAD = spread; parts = []
    for f in ["GOLD_M1_2023_2024.csv", "GOLD_M1_2025.csv", "GOLD_M1.csv"]:
        m1 = load_m1(P + f); ctx = refine.build(m1)
        parts.append(Sim(m1).run(wide_entries(ctx)))
    res[spread] = pd.concat(parts).sort_values("time").reset_index(drop=True)
g, n = res[0.0], res[0.30]
print(f"WIDE-STOP ORB 2023-26: trades {len(n)}, median stop ${n.stop.median():.2f}, cost/trade {np.mean(0.30/n.stop):.3f}R, "
      f"gross mean {g.R.mean():+.3f}R, net mean {n.R.mean():+.3f}R (t {n.R.mean()/(n.R.std()/len(n)**.5):.2f}), win% {100*(n.R>0).mean():.0f}")
n.to_csv("orb_wide_trades.csv", index=False); g.to_csv("orb_wide_trades_gross.csv", index=False)
