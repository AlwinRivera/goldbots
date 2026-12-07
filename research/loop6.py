"""Loop 6 ICT setups (pre-registered 2026-12-07 22:03 PHT). Run once."""
import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
from loop1 import R, D, DAYS, report, SP

def manage(rest, dr, eb, stp, sp, exit_px):
    Rd = abs(eb - stp)
    if Rd <= 0: return None
    tgt = eb + dr * 2 * Rd
    for bo, bh, bl in zip(rest.o.values, rest.h.values, rest.l.values):
        if dr > 0:
            if bl <= stp: return (min(bo, stp) - eb - sp) / Rd
            if bh >= tgt: return (2 * Rd - sp) / Rd
        else:
            if bh + sp >= stp: return (eb - max(bo, stp - sp) - sp) / Rd
            if bl + sp <= tgt: return 2.0 - sp / Rd
    return (dr * (exit_px - eb) - sp) / Rd

def i1(sp):
    out = {}
    for d in DAYS:
        g = R.BYDAY.get(d)
        if g is None: continue
        b = {t.hour: (o, h, l) for t, o, h, l in zip(g.index, g.o.values, g.h.values, g.l.values)}
        if not all(k in b for k in (14, 15, 16, 17)) or not R.bar(d, 23): continue
        dr = 1 if b[14][1] < b[16][2] else (-1 if b[14][2] > b[16][1] else 0)
        if dr == 0: continue
        eb = b[17][0] + (sp if dr > 0 else 0) * 0   # spread charged in manage()
        stp = b[14][2] if dr > 0 else b[14][1]
        if (dr > 0 and stp >= eb) or (dr < 0 and stp <= eb): continue
        rest = g[(g.index.hour >= 17) & (g.index.hour < 23)]
        r = manage(rest, dr, eb, stp, sp, R.bar(d, 23)[0])
        if r is not None: out[d] = r
    return pd.Series(out)

def i2(sp):
    out = {}
    for d in DAYS:
        g = R.BYDAY.get(d)
        if g is None or not R.bar(d, 23) or not R.bar(d, 17): continue
        lon = g[(g.index.hour >= 9) & (g.index.hour < 14)]; ny = g[(g.index.hour >= 14) & (g.index.hour < 17)]
        if len(lon) < 4 or len(ny) < 3: continue
        lh, ll = lon.h.max(), lon.l.min(); c16 = ny.c.values[-1]
        up, dn = ny.h.max() > lh, ny.l.min() < ll
        if up and dn: continue
        if up and c16 < lh: dr, stp = -1, ny.h.max()
        elif dn and c16 > ll: dr, stp = 1, ny.l.min()
        else: continue
        eb = R.bar(d, 17)[0]
        if (dr > 0 and stp >= eb) or (dr < 0 and stp <= eb): continue
        rest = g[(g.index.hour >= 17) & (g.index.hour < 23)]
        r = manage(rest, dr, eb, stp, sp, R.bar(d, 23)[0])
        if r is not None: out[d] = r
    return pd.Series(out)

report("I-1 ICT Silver Bullet (H1)", i1(SP), i1(2 * SP))
report("I-2 ICT Judas swing", i2(SP), i2(2 * SP))
