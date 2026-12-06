"""Loop 1 (pre-registered 2026-12-07 00:25 PHT). Run once."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5, round8 as R8, k0_check as K
SP = 0.30
R5.use(R8.GOLD_ALL); R5.costs(False)
D = R.D; DAYS = R.DAYS; c, h, l, o = D.c.values, D.h.values, D.l.values, D.o.values

def report(name, s, s2=None):
    s = s.dropna(); t = s.mean() / (s.std() / len(s) ** .5)
    a, b = s[s.index.year <= 2014].mean(), s[s.index.year >= 2015].mean()
    yrs = (s.groupby(s.index.year).sum() > 0).mean()
    x2 = "" if s2 is None else f" | 2x cost {s2.dropna().mean():+.3f}"
    ok = t >= 3.0 and a > 0 and b > 0 and yrs >= 0.6 and (s2 is None or s2.mean() > 0)
    print(f"{name:34s} n {len(s):5d} mean {s.mean():+.3f}R t {t:5.2f} | 04-14 {a:+.3f} 15-26 {b:+.3f} | yrs+ {yrs:.0%}{x2} -> {'PASS' if ok else 'FAIL'}")

def swap(d0, d1, dr, px): return R.swap_cost(d0, d1, dr) * px

# ---- L1-A weekly breakout
def l1a(sp):
    out = {}; wk = pd.Series(DAYS, index=DAYS); keys = [(d.isocalendar()[0], d.isocalendar()[1]) for d in DAYS]
    weeks = {}
    for d, k in zip(DAYS, keys): weeks.setdefault(k, []).append(d)
    wl = list(weeks.values())
    for w in range(1, len(wl)):
        prev, cur = wl[w - 1], wl[w]
        if len(prev) < 4 or len(cur) < 4: continue
        wh = max(D.h[d] for d in prev); wlo = min(D.l[d] for d in prev)
        bars = pd.concat([R.BYDAY[d] for d in cur if d in R.BYDAY])
        early = bars[(bars.index.normalize() == cur[0]) & (bars.index.hour < 2)]
        if len(early) and (early.h.max() >= wh or early.l.min() <= wlo): continue
        bars = bars[~((bars.index.normalize() == cur[0]) & (bars.index.hour < 2))]
        last = cur[-1]; bars = bars[~((bars.index.normalize() == last) & (bars.index.hour >= 22))]
        ex = R.bar(last, 22)
        if not ex: continue
        pos = None; res = None
        for t, bo, bh, bl in zip(bars.index, bars.o.values, bars.h.values, bars.l.values):
            if pos is None:
                up, dn = bh >= wh, bl <= wlo
                if up and dn: break
                if up: eb = max(bo, wh); pos = (1, eb, eb - wlo, t.normalize())
                elif dn: eb = min(bo, wlo); pos = (-1, eb, wh - eb, t.normalize())
                else: continue
                if pos[2] <= 0: pos = None; break
                continue
            dr, eb, Rd, d0 = pos
            if dr > 0 and bl <= wlo: res = (min(bo, wlo) - eb - sp - swap(d0, t.normalize(), 1, eb)) / Rd; break
            if dr < 0 and bh + sp >= wh: res = (eb - max(bo, wh - sp) - sp - swap(d0, t.normalize(), -1, eb)) / Rd; break
        if pos is not None and res is None:
            dr, eb, Rd, d0 = pos; res = (dr * (ex[0] - eb) - sp - swap(d0, last, dr, eb)) / Rd
        if res is not None: out[cur[0]] = res
    return pd.Series(out)

# ---- L1-B Donchian 20 / ATR stop / 10-day exit / 20-day max
def l1b(sp):
    tr = np.maximum(h[1:] - l[1:], np.maximum(abs(h[1:] - c[:-1]), abs(l[1:] - c[:-1])))
    atr = pd.Series(np.r_[np.nan, tr]).rolling(20).mean().values
    out = {}; i = 21
    while i < len(DAYS) - 2:
        hi20, lo20 = h[i - 20:i].max(), l[i - 20:i].min()
        dr = 1 if c[i] > hi20 else (-1 if c[i] < lo20 else 0)
        if dr == 0 or np.isnan(atr[i]): i += 1; continue
        d1 = DAYS[i + 1]; b = R.bar(d1, 2)
        if not b: i += 1; continue
        eb = b[0]; Rd = 2 * atr[i]; stp = eb - dr * Rd; res = None; j = i + 1; exit_i = None
        while j < len(DAYS) - 1 and res is None:
            dj = DAYS[j]; g = R.BYDAY.get(dj)
            if g is not None:
                g = g[g.index.hour >= 2] if j == i + 1 else g
                for bo, bh, bl in zip(g.o.values, g.h.values, g.l.values):
                    if dr > 0 and bl <= stp: res = (min(bo, stp) - eb - sp - swap(d1, dj, 1, eb)) / Rd; break
                    if dr < 0 and bh + sp >= stp: res = (eb - max(bo, stp - sp) - sp - swap(d1, dj, -1, eb)) / Rd; break
            if res is not None: exit_i = j; break
            ch = (c[j] < l[j - 10:j].min()) if dr > 0 else (c[j] > h[j - 10:j].max())
            if ch or j - i >= 20:
                nb = R.bar(DAYS[j + 1], 2)
                if nb: res = (dr * (nb[0] - eb) - sp - swap(d1, DAYS[j + 1], dr, eb)) / Rd; exit_i = j + 1
                break
            j += 1
        if res is not None: out[d1] = res; i = exit_i
        else: i += 1
    return pd.Series(out)

# ---- K-0 with stop time (for C and D)
def k0_detail(sp):
    rows = []
    for i in range(50, len(DAYS) - 1):
        dh, dl = h[i], l[i]; nd = DAYS[i + 1]; g = R.BYDAY.get(nd)
        if g is None or not R.bar(nd, 23): continue
        early = g[g.index.hour < 2]
        if len(early) and (early.h.max() >= dh or early.l.min() <= dl): continue
        g = g[(g.index.hour >= 2) & (g.index.hour < 23)]; pos = None; res = None; sh = None; rest = None
        for k, (t, bo, bh, bl) in enumerate(zip(g.index, g.o.values, g.h.values, g.l.values)):
            if pos is None:
                up, dn = bh >= dh, bl <= dl
                if up and dn: break
                if up: eb = max(bo, dh); pos = (1, eb, eb - dl)
                elif dn: eb = min(bo, dl); pos = (-1, eb, dh - eb)
                else: continue
                if pos[2] <= 0: pos = None; break
                continue
            dr, eb, Rd = pos
            if dr > 0:
                if bl <= dl: res = (min(bo, dl) - eb - sp) / Rd; sh = t.hour; rest = g.iloc[k + 1:]; break
                if bh >= eb + 2 * Rd: res = (2 * Rd - sp) / Rd; break
            else:
                if bh + sp >= dh: res = (eb - (max(bo, dh - sp) + sp)) / Rd; sh = t.hour; rest = g.iloc[k + 1:]; break
                if bl + sp <= eb - 2 * Rd: res = 2.0; break
        if pos is not None and res is None:
            dr, eb, Rd = pos; res = (dr * (R.bar(nd, 23)[0] - eb) - sp) / Rd
        if pos is not None:
            rows.append(dict(day=nd, i=i, dir=pos[0], R=res, Rd=pos[2], sh=sh, rest=rest, dh=dh, dl=dl))
    return pd.DataFrame(rows).set_index("day")

def l1d(df, sp):
    out = {}
    for d, r in df.iterrows():
        if r.sh is None or pd.isna(r.sh) or r.sh >= 20: continue
        dr = -r.dir; Rd = r.Rd; eb = r.dl if r.dir > 0 else r.dh   # reverse at the stop price
        stp = eb - dr * Rd; tgt = eb + dr * 2 * Rd; res = None
        for bo, bh, bl in zip(r.rest.o.values, r.rest.h.values, r.rest.l.values):
            if dr > 0:
                if bl <= stp: res = (min(bo, stp) - eb - sp) / Rd; break
                if bh >= tgt: res = (2 * Rd - sp) / Rd; break
            else:
                if bh + sp >= stp: res = (eb - max(bo, stp - sp) - sp) / Rd; break
                if bl + sp <= tgt: res = 2.0 - sp / Rd; break
        if res is None: res = (dr * (R.bar(d, 23)[0] - eb) - sp) / Rd
        out[d] = res
    return pd.Series(out)

report("L1-A weekly breakout", l1a(SP), l1a(2 * SP))
report("L1-B Donchian 20", l1b(SP), l1b(2 * SP))
df = k0_detail(SP); df2 = k0_detail(2 * SP)
ma = D.c.rolling(50).mean().values
trend = np.sign(c[df.i.values] - ma[df.i.values])
keep = df.dir.values == trend
report("K-0 baseline (check)", df.R, df2.R)
report("L1-C K-0 with 50d trend", df.R[keep], df2.R[df2.dir.values == np.sign(c[df2.i.values] - ma[df2.i.values])])
a, b = df.R[keep], df.R[~keep]
print(f"   L1-C filter: kept {a.mean():+.3f}R vs dropped {b.mean():+.3f}R, Welch t {(a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b)):.2f} (needs >= 2.5)")
report("L1-D failed-breakout reversal", l1d(df, SP), l1d(df2, 2 * SP))
