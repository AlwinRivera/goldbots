import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
from loop1 import R, report, SP
H = R.H if hasattr(R, "H") else None
import round5 as R5, round8 as R8
Hx = R8.GOLD_ALL
o, h, l = Hx.o.values, Hx.h.values, Hx.l.values; idx = Hx.index
def run(sp):
    out = {}; i = 2
    while i < len(Hx) - 20:
        dr = 1 if (h[i-2] < l[i] and l[i] - h[i-2] >= 1) else (-1 if (l[i-2] > h[i] and l[i-2] - h[i] >= 1) else 0)
        if dr == 0: i += 1; continue
        top, bot = (l[i], h[i-2]) if dr > 0 else (h[i], l[i-2])   # entry, stop
        Rd = abs(top - bot); ent = None
        for k in range(i + 1, i + 7):
            if (dr > 0 and l[k] <= top) or (dr < 0 and h[k] + sp >= top): ent = k; break
        if ent is None: i += 1; continue
        eb = top; stp = bot; tgt = eb + dr * 2 * Rd; res = None
        if (dr > 0 and l[ent] <= stp) or (dr < 0 and h[ent] + sp >= stp): res = -1 - sp / Rd
        else:
            for k in range(ent + 1, ent + 12):
                if dr > 0:
                    if l[k] <= stp: res = (min(o[k], stp) - eb - sp) / Rd; break
                    if h[k] >= tgt: res = (2 * Rd - sp) / Rd; break
                else:
                    if h[k] + sp >= stp: res = (eb - max(o[k], stp - sp) - sp) / Rd; break
                    if l[k] + sp <= tgt: res = 2 - sp / Rd; break
            if res is None: res = (dr * (o[ent + 12] - eb) - sp) / Rd; k = ent + 12
        out[idx[ent]] = res; i = ent + 12
    s = pd.Series(out); s.index = pd.DatetimeIndex(s.index); return s
s = run(SP); report("F-1 FVG retest (H1)", s, run(2 * SP))
print(f"   win rate {(s>0).mean():.0%}")
