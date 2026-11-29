import numpy as np, pandas as pd
import round4 as R, round5 as R5
def asia_from(spread, start_h):
    out = {}
    for d in R.DAYS:
        a, b = R.bar(d, start_h), R.bar(d, 10)
        if not a or not b: continue
        p0 = a[0] + spread; g = R.BYDAY[d]
        seg = g[(g.index.hour >= start_h) & (g.index.hour < 10)]
        px, sl = b[0], p0 * 0.97
        hit = seg[seg.l <= sl]
        if len(hit): px = min(sl, hit.o.iloc[0])
        out[d] = (px - p0) / p0
    return pd.Series(out)
def show(label, s):
    s.index = pd.to_datetime(s.index); yrs = s.groupby(s.index.year).sum()
    print(f"{label:44s} mean {s.mean()*1e4:+.2f}bp/day  t {s.mean()/(s.std()/len(s)**.5):.2f}  Sharpe {s.mean()/s.std()*252**.5:.2f}  yrs+ {(yrs>0).sum()}/{len(yrs)}")
R5.use(R5.GOLD_H)
show("GOLD Asia 01:00->10:00 net (as backtested)", asia_from(0.30, 1))
show("GOLD Asia 02:00->10:00 net (skips reopen)", asia_from(0.30, 2))
show("GOLD Asia 02:00->10:00 GROSS", asia_from(0.0, 2))
g = asia_from(0.30, 2); g.index = pd.to_datetime(g.index)
show("GOLD Asia 02:00->10:00 net, 2015-2022 only", g.loc['2015':'2022'])
show("GOLD Asia 02:00->10:00 net, 2023-2026 only", g.loc['2023':])
R5.use(R5.SILVER_H)
show("SILVER Asia 01:00->10:00 GROSS (S-A as run)", asia_from(0.0, 1))
show("SILVER Asia 02:00->10:00 GROSS (skips reopen)", asia_from(0.0, 2))
# NR7: how much comes from trades triggered in the reopen hour (01:00)?
for name, Hx in (("GOLD", R5.GOLD_H), ("SILVER", R5.SILVER_H)):
    R5.use(Hx); R5.costs(name == "GOLD")
    sp = 0.30 if name == "GOLD" else 0.0
    rng = R.D.h - R.D.l; first_hour = []
    k = R.h_k(sp); k.index = pd.to_datetime(k.index)
    # re-derive which NR7 days triggered in the 01:00 hour
    trig1 = set()
    for i in range(6, len(R.DAYS) - 1):
        if not (rng.iloc[i] < rng.iloc[i-6:i].min()): continue
        nd = R.DAYS[i+1]; b = R.bar(nd, 1)
        if b and (b[1] >= R.D.h.iloc[i] or b[2] <= R.D.l.iloc[i]): trig1.add(nd)
    m = k.index.isin(list(trig1))
    x = k[~m]
    print(f"{name} NR7 ({'net' if sp else 'gross'}): all {len(k)} trades mean {k.mean():.3f}R | triggered at 01:00 hour: {m.sum()} trades mean {k[m].mean():.3f}R | "
          f"excluding them: mean {x.mean():.3f}R t {x.mean()/(x.std()/len(x)**.5):.2f}")
