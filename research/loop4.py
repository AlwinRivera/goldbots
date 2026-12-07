"""Loop 4 BNF mean reversion (pre-registered 2026-12-07 21:45 PHT). Run once."""
import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
from loop1 import R, D, DAYS, report, swap, SP
h, l, c = D.h.values, D.l.values, D.c.values
tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
atr = pd.Series(np.r_[np.nan, tr]).rolling(20).mean().values
ma = pd.Series(c).rolling(25).mean().values

def mr(sp, signal):
    out = {}; i = 30
    while i < len(DAYS) - 2:
        dr = signal(i)
        if dr == 0 or np.isnan(atr[i]): i += 1; continue
        d1 = DAYS[i + 1]; b = R.bar(d1, 2)
        if not b: i += 1; continue
        eb = b[0]; Rd = 3 * atr[i]; stp = eb - dr * Rd; res = None; j = i + 1; exit_i = None
        while j < len(DAYS) - 1:
            dj = DAYS[j]; g = R.BYDAY.get(dj)
            if g is not None:
                g = g[g.index.hour >= 2] if j == i + 1 else g
                for bo, bh, bl in zip(g.o.values, g.h.values, g.l.values):
                    if dr > 0 and bl <= stp: res = (min(bo, stp) - eb - sp - swap(d1, dj, 1, eb)) / Rd; break
                    if dr < 0 and bh + sp >= stp: res = (eb - max(bo, stp - sp) - sp - swap(d1, dj, -1, eb)) / Rd; break
            if res is not None: exit_i = j; break
            back = (c[j] >= ma[j]) if dr > 0 else (c[j] <= ma[j])
            if back or j - i >= 10:
                nb = R.bar(DAYS[j + 1], 2)
                if nb: res = (dr * (nb[0] - eb) - sp - swap(d1, DAYS[j + 1], dr, eb)) / Rd; exit_i = j + 1
                break
            j += 1
        if res is not None: out[d1] = res; i = exit_i
        else: i += 1
    return pd.Series(out)

b1 = lambda i: 1 if c[i] < ma[i] - 2 * atr[i] else (-1 if c[i] > ma[i] + 2 * atr[i] else 0)
b2 = lambda i: 1 if c[i] <= 0.95 * ma[i] else 0
s1 = mr(SP, b1); report("B-1 MA25 +-2 ATR, both ways", s1, mr(2 * SP, b1))
s1l = s1[[b1(DAYS.index(d) - 1) > 0 for d in s1.index]]
print(f"   B-1 longs only {s1l.mean():+.3f}R (n {len(s1l)}), shorts {s1.drop(s1l.index).mean():+.3f}R")
report("B-2 5% below MA25, long only", mr(SP, b2), mr(2 * SP, b2))
k0 = L.df.R
mk = k0.groupby([k0.index.year, k0.index.month]).sum(); mb = s1.groupby([s1.index.year, s1.index.month]).sum()
jj = pd.concat([mk, mb], axis=1).fillna(0); jj.columns = ["k0", "b1"]
print(f"   monthly corr B-1 vs daily breakout {jj.k0.corr(jj.b1):.2f}")
