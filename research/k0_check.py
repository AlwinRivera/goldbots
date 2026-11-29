import numpy as np, pandas as pd
import round4 as R, round5 as R5, round8 as R8
def run(H, spread, setup, cost_on=False):
    R5.use(H); R5.costs(cost_on)
    D = R.D; rng = (D.h - D.l).values; hh, ll = D.h.values, D.l.values; rows = []
    # re-run the EA logic but keep direction + stop distance
    for i in range(7, len(R.DAYS) - 1):
        if not setup(i, rng, hh, ll): continue
        dh, dl = hh[i], ll[i]; nd = R.DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]; pos = None; res = None
        for t, o, hi, lo in zip(g.index, g.o.values, g.h.values, g.l.values):
            if pos is None:
                up, dn = hi >= dh, lo <= dl
                if up and dn: break
                if up: eb = max(o, dh); pos = (1, eb, eb - dl)
                elif dn: eb = min(o, dl); pos = (-1, eb, dh - eb)
                else: continue
                if pos[2] <= 0: pos = None; break
                continue
            d, eb, Rd = pos
            if d > 0:
                if lo <= dl: res = (min(o, dl) - eb - spread) / Rd; break
                if hi >= eb + 2 * Rd: res = (2 * Rd - spread) / Rd; break
            else:
                if hi + spread >= dh: res = (eb - (max(o, dh - spread) + spread)) / Rd; break
                if lo + spread <= eb - 2 * Rd: res = 2.0; break
        if pos is not None and res is None:
            d, eb, Rd = pos; res = (d * (R.bar(nd, 23)[0] - eb) - spread) / Rd
        if res is not None: rows.append({"day": nd, "dir": pos[0], "R": res, "stop": pos[2], "nr7": rng[i] < rng[i-6:i].min()})
    return pd.DataFrame(rows).set_index("day")
every = lambda i, r, h, l: True
def tt(x): return f"n {len(x)} mean {x.mean():+.3f}R t {x.mean()/(x.std()/len(x)**.5):.2f}"
for name, H, sp in (("GOLD 2004-26 net", R8.GOLD_ALL, 0.30), ("SILVER 2009-26 gross", R5.SILVER_H, 0.0)):
    df = run(H, sp, every)
    print(f"\n{name}:  LONGS {tt(df[df.dir>0].R)}  |  SHORTS {tt(df[df.dir<0].R)}  |  non-NR7 days {tt(df[~df.nr7].R)}")
    if name.startswith("GOLD"):
        yr = df.R.groupby(df.index.year).sum()
        gy = R.D.c.groupby(R.D.index.year).last() / R.D.c.groupby(R.D.index.year).first() - 1
        tab = pd.DataFrame({"K-0 R": yr.round(1), "gold %": (gy * 100).round(0)})
        print("   down years for gold:", tab[tab["gold %"] < 0].to_dict("index"))
        print(f"   corr(yearly K-0 R, gold yearly %) = {tab['K-0 R'].corr(tab['gold %']):.2f};  median stop ${df.stop.median():.2f} -> cost {np.mean(0.30/df.stop):.3f}R/trade")
