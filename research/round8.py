"""Round 8: NR4-not-NR7, inside-day-not-NR7, and every-day baseline, with the NR7 EA trade rules."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5
X = pd.read_pickle("/home/claude/work_fresh/xau_h1_raw.pkl"); X = X[X.index < "2009-03-16"]
GOLD_ALL = pd.concat([X, R5.GOLD_H]).sort_index(); GOLD_ALL = GOLD_ALL[~GOLD_ALL.index.duplicated()]

def ea_trades(spread, setup):
    D = R.D; rng = (D.h - D.l).values; hh, ll = D.h.values, D.l.values; out = []
    for i in range(7, len(R.DAYS) - 1):
        if not setup(i, rng, hh, ll): continue
        dh, dl = hh[i], ll[i]; nd = R.DAYS[i + 1]
        g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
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

nr7 = lambda i, r, h, l: r[i] < r[i-6:i].min()
nr4 = lambda i, r, h, l: r[i] < r[i-3:i].min()
inside = lambda i, r, h, l: h[i] < h[i-1] and l[i] > l[i-1]
SETUPS = {"K-1 NR4-not-NR7": lambda i, r, h, l: nr4(i, r, h, l) and not nr7(i, r, h, l),
          "K-2 Inside-day-not-NR7": lambda i, r, h, l: inside(i, r, h, l) and not nr7(i, r, h, l),
          "K-0 every day (diagnostic)": lambda i, r, h, l: True,
          "(ref) NR7": nr7}

def summarize(s):
    s = s.sort_index(); s.index = pd.to_datetime(s.index)
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    h1, h2 = s[s.index < "2015-01-01"].mean(), s[s.index >= "2015-01-01"].mean()
    n_y = s.groupby(s.index.year).size(); yr = s.groupby(s.index.year).sum()[n_y[n_y >= 5].index]
    pf = s[s > 0].sum() / -s[s < 0].sum()
    return s, t, h1, h2, yr, pf

if __name__ == "__main__":
    out = {}
    for name, setup in SETUPS.items():
        R5.use(GOLD_ALL); R5.costs(False)
        s, t, h1, h2, yr, pf = summarize(ea_trades(0.30, setup)); s2 = ea_trades(0.60, setup)
        R5.use(R5.SILVER_H)
        ss, ts, *_ = summarize(ea_trades(0.0, setup))
        months = (s.index.max() - s.index.min()).days / 30.4
        ok = (t >= 2.4 and h1 > 0 and h2 > 0 and (yr > 0).mean() >= 0.6 and s2.mean() > 0 and pf >= 1.10
              and ts >= 2.0 and np.sign(ss.mean()) == np.sign(s.mean()))
        v = "PASS" if ok else "FAIL"
        if "diagnostic" in name or "(ref)" in name: v = "(info)"
        out[name] = v
        print(f"\n{name}: GOLD net n={len(s)} ({len(s)/months:.1f}/month) mean {s.mean():+.3f}R t {t:.2f} PF {pf:.2f} "
              f"halves {h1:+.3f}/{h2:+.3f} yrs+ {(yr>0).sum()}/{len(yr)} 2x {s2.mean():+.3f}R | SILVER gross n={len(ss)} "
              f"mean {ss.mean():+.3f}R t {ts:.2f}  => {v}")
    print("\nSUMMARY:", out)
