import io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import loop1 as L
k0 = L.df.R
d = k0.index
nfp = (d.dayofweek == 4) & (d.day <= 7)
fri = (d.dayofweek == 4) & ~nfp
def wt(a, b): return (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
a, b = k0[nfp], k0[~nfp]
print(f"N-1 NFP Fridays: n {len(a)} mean {a.mean():+.3f}R | other days n {len(b)} {b.mean():+.3f}R | Welch t {wt(a,b):+.2f}")
print(f"    NFP 2004-14 {a[a.index.year<=2014].mean():+.3f}  2015-26 {a[a.index.year>=2015].mean():+.3f}")
c, e = k0[fri], k0[d.dayofweek != 4]
print(f"N-2 other Fridays: n {len(c)} {c.mean():+.3f}R vs Mon-Thu n {len(e)} {e.mean():+.3f}R, Welch t {wt(c,e):+.2f}")
