"""Round 9: exit rules for the daily breakout (pre-registered 2026-12-05). Run once."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5, round8 as R8

def run(H, spread, exit_h=23, target=2.0, extra_day=False, swap=0.25):
    R5.use(H); R5.costs(False)
    D = R.D; hh, ll = D.h.values, D.l.values; out = {}
    for i in range(7, len(R.DAYS) - 2):
        dh, dl = hh[i], ll[i]; nd = R.DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        day1 = g[(g.index.hour >= 2) & (g.index.hour < 23)]
        nd2 = R.DAYS[i + 2]; g2 = R.BYDAY.get(nd2)
        if extra_day:
            if g2 is None or not R.bar(nd2, 22): continue
            path = pd.concat([day1, g2[g2.index.hour < 22]]); exit_px = lambda: R.bar(nd2, 22)[0]
            entry_cut = 23
        else:
            path = day1[day1.index.hour < exit_h]; exit_px = lambda: R.bar(nd, exit_h)[0]
            if not R.bar(nd, exit_h): continue
            entry_cut = exit_h
        pos = None; res = None
        for t, o, hi, lo in zip(path.index, path.o.values, path.h.values, path.l.values):
            if pos is None:
                if t.normalize() != pd.Timestamp(nd).normalize() or t.hour >= entry_cut: break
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
                if target and hi >= eb + target * Rd: res = (target * Rd - spread) / Rd; break
            else:
                if hi + spread >= dh: res = (eb - (max(o, dh - spread) + spread)) / Rd; break
                if target and lo + spread <= eb - target * Rd: res = target; break
        if pos is not None and res is None:
            d, eb, Rd = pos; res = (d * (exit_px() - eb) - spread) / Rd
            if extra_day: res -= swap / Rd if spread > 0 else 0
        if pos is not None and res is not None: out[nd] = res
    return pd.Series(out)

def t(x): return x.mean() / (x.std() / len(x) ** .5)
VAR = {"X-1 exit 16:00": dict(exit_h=16), "X-2 exit 20:00": dict(exit_h=20), "X-3 no target": dict(target=0),
       "X-4 3R target": dict(target=3.0), "X-5 hold to next day 22:00": dict(extra_day=True)}
res = {}
for name, H, sp in (("GOLD", R8.GOLD_ALL, 0.30), ("SILVER", R5.SILVER_H, 0.0)):
    base = run(H, sp); res[name] = {"X-0": base}
    print(f"{name} X-0 baseline: n {len(base)} mean {base.mean():+.3f}R t {t(base):.2f}")
    for v, kw in VAR.items():
        x = run(H, sp, **kw); res[name][v] = x
        j = base.index.union(x.index); dif = x.reindex(j).fillna(0) - base.reindex(j).fillna(0)
        a, b = dif[dif.index.year <= 2014], dif[dif.index.year >= 2015]
        print(f"  {v:28s} n {len(x)} mean {x.mean():+.3f}R t {t(x):.2f} | diff vs X-0 {dif.mean():+.4f}R/day t {t(dif):+.2f}"
              f" | 2004-14 {a.mean():+.4f}  2015-26 {b.mean():+.4f}")
