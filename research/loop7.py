import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
from loop1 import R, D, DAYS, report, SP
h, l = D.h.values, D.l.values
def run(sp, frac):
    out = {}; stops = {}
    for i in range(50, len(DAYS) - 1):
        dh, dl = h[i], l[i]; nd = DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]; pos = None; res = None
        for bo, bh, bl in zip(g.o.values, g.h.values, g.l.values):
            if pos is None:
                up, dn = bh >= dh, bl <= dl
                if up and dn: break
                if up: eb = max(bo, dh); dr = 1
                elif dn: eb = min(bo, dl); dr = -1
                else: continue
                Rd = frac * (dh - dl); stp = eb - dr * Rd; pos = (dr, eb, Rd, stp)
                # same-bar stop check (conservative)
                if (dr > 0 and bl <= stp) or (dr < 0 and bh + sp >= stp): res = -1 - sp / Rd; break
                continue
            dr, eb, Rd, stp = pos
            if dr > 0 and bl <= stp: res = (min(bo, stp) - eb - sp) / Rd; break
            if dr < 0 and bh + sp >= stp: res = (eb - max(bo, stp - sp) - sp) / Rd; break
        if pos is None: continue
        if res is None: dr, eb, Rd, stp = pos; res = (dr * (R.bar(nd, 23)[0] - eb) - sp) / Rd
        out[nd] = res; stops[nd] = pos[2]
    return pd.Series(out), pd.Series(stops)
for f, name in ((0.10, "T-1 stop 10% of range"), (0.20, "T-2 stop 20% of range")):
    s, st = run(SP, f); s2, _ = run(2 * SP, f)
    report(name, s, s2)
    rec = st[st.index.year >= 2025]
    print(f"   stopped out {(s <= -0.99).mean():.0%} of trades; median stop 2025-26 ${rec.median():.2f} -> XM loss at 0.10 lot ${rec.median()/10:.2f}")
