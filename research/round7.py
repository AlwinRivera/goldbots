"""Round 7: confirm NR7 (EA rules), Asia drift from 02:00, and turn of month on FRESH gold 2004-06 -> 2009-03."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5
X = pd.read_pickle("/home/claude/work_fresh/xau_h1_raw.pkl")
X = X[X.index < "2009-03-16"]

def nr7_ea(spread):
    rng = R.D.h - R.D.l; out = []
    for i in range(6, len(R.DAYS) - 1):
        if not (rng.iloc[i] < rng.iloc[i - 6:i].min()): continue
        dh, dl = R.D.h.iloc[i], R.D.l.iloc[i]; nd = R.DAYS[i + 1]
        g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue    # broke out before 02:00
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]
        pos = None; res = None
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
        if res is not None: out.append((nd, res))
    return pd.Series(dict(out))

def asia2(spread):
    out = {}
    for d in R.DAYS:
        a, b = R.bar(d, 2), R.bar(d, 10)
        if not a or not b: continue
        p0 = a[0] + spread; g = R.BYDAY[d]; seg = g[(g.index.hour >= 2) & (g.index.hour < 10)]
        px, sl = b[0], p0 * 0.97; hit = seg[seg.l <= sl]
        if len(hit): px = min(sl, hit.o.iloc[0])
        out[d] = (px - p0) / p0
    return pd.Series(out)

def confirm(name, f, unit="%"):
    s = f(0.30).sort_index(); s.index = pd.to_datetime(s.index); g = f(0.0)
    k = 1 if unit == "R" else 100
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    yr = s.groupby(s.index.year).sum(); full = yr.loc[2005:2008]
    ok = s.mean() > 0 and t >= 2.0 and (full > 0).sum() >= 3
    print(f"\n{name}: n={len(s)} net mean={s.mean()*k:+.4f}{unit} t={t:.2f} | gross mean={g.mean()*k:+.4f}{unit} | "
          f"full years 2005-08 positive {(full>0).sum()}/4 => {'CONFIRMED' if ok else 'NOT CONFIRMED'}")
    print("   by year:", {int(y): round(v * k, 2) for y, v in yr.items()})
    return ok

if __name__ == "__main__":
    R5.use(X); R5.costs(True)
    print(f"FRESH data {R.H.index.min()} -> {R.H.index.max()}, {len(R.DAYS)} days, price {R.D.c.min():.0f}-{R.D.c.max():.0f}")
    v = {"F-1 NR7 (EA rules)": confirm("F-1 NR7 breakout (EA rules), R units", nr7_ea, "R"),
         "F-2 Asia drift from 02:00": confirm("F-2 Asia drift from 02:00", asia2),
         "F-3 turn of month": confirm("F-3 turn of month", R.h_e)}
    print("\nSUMMARY:", v)
