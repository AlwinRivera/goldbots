"""Loop 2 (pre-registered 2026-12-07 00:42 PHT). Run once."""
import numpy as np, pandas as pd
import loop1 as L
from loop1 import R, D, DAYS, report, swap, SP
h, l = D.h.values, D.l.values

def sim(bars, hi, lo, sp, target=2.0, stop_mode="other"):
    pos = None
    for t, bo, bh, bl in zip(bars.index, bars.o.values, bars.h.values, bars.l.values):
        if pos is None:
            up, dn = bh >= hi, bl <= lo
            if up and dn: return None
            if up: eb = max(bo, hi); pos = (1, eb, eb - lo)
            elif dn: eb = min(bo, lo); pos = (-1, eb, hi - eb)
            else: continue
            if pos[2] <= 0: return None
            continue
        dr, eb, Rd = pos
        if dr > 0:
            if bl <= lo: return (min(bo, lo) - eb - sp) / Rd
            if target and bh >= eb + target * Rd: return (target * Rd - sp) / Rd
        else:
            if bh + sp >= hi: return (eb - (max(bo, hi - sp) + sp)) / Rd
            if target and bl + sp <= eb - target * Rd: return target - sp / Rd
    return ("open", pos)

def l2a(sp):
    out = {}
    for d in DAYS:
        g = R.BYDAY.get(d)
        if g is None or not R.bar(d, 20): continue
        asia = g[(g.index.hour >= 2) & (g.index.hour < 7)]
        if len(asia) < 4: continue
        hi, lo = asia.h.max(), asia.l.min()
        r = sim(g[(g.index.hour >= 7) & (g.index.hour < 20)], hi, lo, sp)
        if r is None: continue
        if isinstance(r, tuple):
            if r[1] is None: continue
            dr, eb, Rd = r[1]; r = (dr * (R.bar(d, 20)[0] - eb) - sp) / Rd
        out[d] = r
    return pd.Series(out)

def l2b(sp):   # close confirmation
    out = {}
    for i in range(50, len(DAYS) - 1):
        dh, dl = h[i], l[i]; nd = DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]
        cl = g.c.values; ent = None
        for k in range(len(g) - 1):
            if cl[k] > dh: ent = (k + 1, 1); break
            if cl[k] < dl: ent = (k + 1, -1); break
        if ent is None: continue
        k, dr = ent; rest = g.iloc[k:]; eb = rest.o.values[0]; Rd = eb - dl if dr > 0 else dh - eb
        if Rd <= 0: continue
        res = None
        for bo, bh, bl in zip(rest.o.values[1:], rest.h.values[1:], rest.l.values[1:]):
            if dr > 0:
                if bl <= dl: res = (min(bo, dl) - eb - sp) / Rd; break
                if bh >= eb + 2 * Rd: res = (2 * Rd - sp) / Rd; break
            else:
                if bh + sp >= dh: res = (eb - (max(bo, dh - sp) + sp)) / Rd; break
                if bl + sp <= eb - 2 * Rd: res = 2.0 - sp / Rd; break
        if res is None: res = (dr * (R.bar(nd, 23)[0] - eb) - sp) / Rd
        out[nd] = res
    return pd.Series(out)

def l2c(sp):
    out = {}; months = {}
    for d in DAYS: months.setdefault((d.year, d.month), []).append(d)
    ml = list(months.values())
    for m in range(1, len(ml)):
        prev, cur = ml[m - 1], ml[m]
        if len(prev) < 15 or len(cur) < 15: continue
        hi = max(D.h[d] for d in prev); lo = min(D.l[d] for d in prev)
        days = cur[1:]
        early = R.BYDAY.get(cur[0])
        if early is not None and (early.h.max() >= hi or early.l.min() <= lo): continue
        bars = pd.concat([R.BYDAY[d] for d in days if d in R.BYDAY])
        first = bars[(bars.index.normalize() == days[0]) & (bars.index.hour < 2)]
        if len(first) and (first.h.max() >= hi or first.l.min() <= lo): continue
        bars = bars[~((bars.index.normalize() == days[0]) & (bars.index.hour < 2))]
        last = days[-1]; ex = R.bar(last, 22)
        if not ex: continue
        bars = bars[~((bars.index.normalize() == last) & (bars.index.hour >= 22))]
        r = sim(bars, hi, lo, sp, target=0)
        if r is None: continue
        if isinstance(r, tuple):
            if r[1] is None: continue
            dr, eb, Rd = r[1]; r = (dr * (ex[0] - eb) - sp) / Rd
        out[cur[0]] = r - 0.0002 * 15 * hi / (hi - lo)   # ~15 nights swap at long rate, in R (conservative)
    return pd.Series(out)

report("L2-A London break of Asian range", l2a(SP), l2a(2 * SP))
k0 = L.df.R
b = l2b(SP); report("L2-B K-0 close confirmation", b, l2b(2 * SP))
j = k0.index.union(b.index); dif = b.reindex(j).fillna(0) - k0.reindex(j).fillna(0)
print(f"   L2-B vs K-0 paired per day: {dif.mean():+.4f}R t {dif.mean()/(dif.std()/len(dif)**.5):.2f} (needs >= 2.5)")
report("L2-C monthly breakout", l2c(SP), l2c(2 * SP))
w = L.l1a(SP)
mk = k0.groupby([k0.index.year, k0.index.month]).sum(); mw = w.groupby([w.index.year, w.index.month]).sum()
jj = pd.concat([mk, mw], axis=1).fillna(0); jj.columns = ["k0", "wk"]; comb = jj.k0 + jj.wk
print(f"L2-D K-0 + weekly: monthly corr {jj.k0.corr(jj.wk):.2f}; combined monthly mean {comb.mean():+.3f}R t {comb.mean()/(comb.std()/len(comb)**.5):.2f} vs K-0 alone t {jj.k0.mean()/(jj.k0.std()/len(jj)**.5):.2f}")
