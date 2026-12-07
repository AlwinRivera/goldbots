"""Loop 5 fast-growth variants (pre-registered 2026-12-07 21:52 PHT). Run once."""
import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
from loop1 import R, D, DAYS, report, SP
h, l = D.h.values, D.l.values

def run(sp, mode):
    out = {}
    for i in range(50, len(DAYS) - 2):
        dh, dl = h[i], l[i]; nd = DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]
        pos = None; done = None; added = False; stop = None
        tgtR = {"k0": 2, "g1": 3, "g2": 5, "g3": 2}[mode]
        for bo, bh, bl in zip(g.o.values, g.h.values, g.l.values):
            if pos is None:
                up, dn = bh >= dh, bl <= dl
                if up and dn: break
                if up: eb = max(bo, dh); pos = (1, eb, eb - dl)
                elif dn: eb = min(bo, dl); pos = (-1, eb, dh - eb)
                else: continue
                if pos[2] <= 0: pos = None; break
                stop = dl if pos[0] > 0 else dh
                continue
            dr, eb, Rd = pos
            units = 2 if added else 1
            # stop
            hit_stop = (bl <= stop) if dr > 0 else (bh + sp >= stop)
            if hit_stop:
                px = min(bo, stop) if dr > 0 else max(bo, stop - sp) + sp
                pnl = dr * (px - eb) - sp
                if added: pnl += dr * (px - (eb + dr * Rd)) - sp
                done = pnl / Rd; break
            tp = eb + dr * tgtR * Rd
            hit_tp = (bh >= tp) if dr > 0 else (bl + sp <= tp)
            if hit_tp:
                pnl = tgtR * Rd - sp
                if added: pnl += (tgtR - 1) * Rd - sp
                done = pnl / Rd; break
            if mode == "g1" and not added and ((bh >= eb + Rd) if dr > 0 else (bl + sp <= eb - Rd)):
                added = True; stop = eb
        if pos is None: continue
        if done is None:
            dr, eb, Rd = pos; px = R.bar(nd, 23)[0]
            if mode == "g3" and dr * (px - eb) > Rd:
                g2 = R.BYDAY.get(nd); nd2 = DAYS[i + 2]; g2 = R.BYDAY.get(nd2)
                ex = None
                if g2 is not None and R.bar(nd2, 22):
                    for bo, bh, bl in zip(g2.o.values[g2.index.hour < 22], g2.h.values[g2.index.hour < 22], g2.l.values[g2.index.hour < 22]):
                        if (dr > 0 and bl <= eb) or (dr < 0 and bh + sp >= eb): ex = eb; break
                    if ex is None: ex = R.bar(nd2, 22)[0]
                    done = (dr * (ex - eb) - sp - 0.25) / Rd
            if done is None:
                pnl = dr * (px - eb) - sp
                if added: pnl += dr * (px - (eb + dr * Rd)) - sp
                done = pnl / Rd
        out[nd] = done
    return pd.Series(out)

def dd20(s):
    return s.rolling(20).sum().min()

k0 = run(SP, "k0"); report("K-0 baseline (this code)", k0, run(2 * SP, "k0"))
print(f"   K-0 worst 20-trade run {dd20(k0):+.2f}R")
for m, name in (("g1", "G-1 pyramid at +1R"), ("g2", "G-2 5R target"), ("g3", "G-3 hold winners overnight")):
    s = run(SP, m); report(name, s, run(2 * SP, m))
    j = k0.index.union(s.index); d = s.reindex(j).fillna(0) - k0.reindex(j).fillna(0)
    print(f"   vs K-0 paired {d.mean():+.4f}R/day t {d.mean()/(d.std()/len(d)**.5):.2f}; worst 20-trade run {dd20(s):+.2f}R")
