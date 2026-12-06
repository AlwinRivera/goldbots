"""Loop 3 (pre-registered 2026-12-07 00:52 PHT). Run once."""
import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
from loop1 import R, D, DAYS, report, SP
h, l, c = D.h.values, D.l.values, D.c.values

def k0var(sp, lv, mid_stop=False):
    out = {}
    for i in range(50, len(DAYS) - 1):
        dh, dl = lv(i); nd = DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]; pos = None; res = None
        for bo, bh, bl in zip(g.o.values, g.h.values, g.l.values):
            if pos is None:
                up, dn = bh >= dh, bl <= dl
                if up and dn: break
                if up: eb = max(bo, dh); st = (dh + dl) / 2 if mid_stop else dl; pos = (1, eb, eb - st, st)
                elif dn: eb = min(bo, dl); st = (dh + dl) / 2 if mid_stop else dh; pos = (-1, eb, st - eb, st)
                else: continue
                if pos[2] <= 0: pos = None; break
                continue
            dr, eb, Rd, st = pos
            if dr > 0:
                if bl <= st: res = (min(bo, st) - eb - sp) / Rd; break
                if bh >= eb + 2 * Rd: res = (2 * Rd - sp) / Rd; break
            else:
                if bh + sp >= st: res = (eb - (max(bo, st - sp) + sp)) / Rd; break
                if bl + sp <= eb - 2 * Rd: res = 2.0 - sp / Rd; break
        if pos is not None and res is None:
            dr, eb, Rd, st = pos; res = (dr * (R.bar(nd, 23)[0] - eb) - sp) / Rd
        if pos is not None: out[nd] = res
    return pd.Series(out)

one = lambda i: (h[i], l[i]); two = lambda i: (max(h[i], h[i-1]), min(l[i], l[i-1]))
k0 = k0var(SP, one)
a = k0var(SP, one, True); report("L3-A K-0 mid-range stop", a, k0var(2 * SP, one, True))
# paired per day in % of equity at equal risk is R-vs-R: compare per day
j = k0.index.union(a.index); dif = a.reindex(j).fillna(0) - k0.reindex(j).fillna(0)
print(f"   L3-A vs K-0 paired: {dif.mean():+.4f}R t {dif.mean()/(dif.std()/len(dif)**.5):.2f} (needs >= 2.5)")
report("L3-B two-day breakout", k0var(SP, two), k0var(2 * SP, two))
tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
atr = pd.Series(np.r_[np.nan, tr]).rolling(20).mean(); med = atr.rolling(250).median()
hv = pd.Series((atr > med).values, index=DAYS).shift(1)   # regime known at yesterday's close -> trade day
keep = hv.reindex(k0.index).fillna(False).astype(bool)
x, y = k0[keep], k0[~keep]
report("L3-C K-0 in high-vol regime", x)
print(f"   L3-C filter: kept {x.mean():+.3f}R vs dropped {y.mean():+.3f}R, Welch t {(x.mean()-y.mean())/np.sqrt(x.var()/len(x)+y.var()/len(y)):.2f} (needs >= 2.5)")
