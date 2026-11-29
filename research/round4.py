"""Round 4: six pre-registered hypotheses (see PASS_CRITERIA.md, written 2026-11-29 23:59 PHT).
Each rule is implemented exactly as written and run once. Prices are bid; longs pay the spread on entry."""
import sys
import numpy as np
import pandas as pd
from hyp import load_hourly, daily_from_hourly

SWAP_LONG, SWAP_SHORT = 0.0002, 0.00005
H = pd.concat([load_hourly(["GOLD_H1_2009_2014.csv"]), load_hourly(["GOLD_H1_2015_2022.csv"]),
               pd.read_pickle("h1_2023_2026.pkl")]).sort_index()
H = H[~H.index.duplicated()]
H = H[H.index.dayofweek < 5]
D = daily_from_hourly(H)                       # server-day bars, weekdays only
DAYS = list(D.index)
DPOS = {d: i for i, d in enumerate(DAYS)}
BAR = {(t.normalize(), t.hour): (o, h, l, c) for t, o, h, l, c in
       zip(H.index, H.o.values, H.h.values, H.l.values, H.c.values)}
BYDAY = {d: g for d, g in H.groupby(H.index.normalize())}


def bar(day, hour):
    return BAR.get((day, hour))


def swap_cost(entry_day, exit_day, direction):
    """Swap for every server midnight crossed (Wednesday night counts 3x)."""
    i0, i1 = DPOS[entry_day], DPOS[exit_day]
    nights = sum(3 if DAYS[i].dayofweek == 2 else 1 for i in range(i0, i1))
    return nights * (SWAP_LONG if direction > 0 else SWAP_SHORT)


def trade_ret(direction, entry_bid, exit_bid, spread, swap=0.0):
    return (direction * (exit_bid - entry_bid) - spread) / entry_bid - swap


# ---------------- H-E turn of month ----------------
def h_e(spread):
    out = []
    ym = pd.Series(DAYS, index=DAYS).groupby([pd.Index(DAYS).year, pd.Index(DAYS).month])
    months = [list(g.values) for _, g in ym]
    for m in range(len(months) - 1):
        last = [d for d in months[m] if bar(d, 1)]
        nxt = [d for d in months[m + 1] if bar(d, 1)]
        if not last or len(nxt) < 4:
            continue
        d0, d1 = last[-1], nxt[3]
        p0, p1 = bar(d0, 1)[0], bar(d1, 1)[0]
        out.append((d0, trade_ret(1, p0, p1, spread, swap_cost(d0, d1, 1))))
    return pd.Series(dict(out))


# ---------------- H-G US-data drift ----------------
def h_g(spread):
    rows = [(d, bar(d, 15)) for d in DAYS if bar(d, 15)]
    rng = pd.Series({d: b[1] - b[2] for d, b in rows})
    med = rng.rolling(20).median().shift(1)
    out = []
    for d, b in rows:
        if pd.isna(med[d]) or rng[d] < 2.0 * med[d]:
            continue
        direction = np.sign(b[3] - b[0])
        e, x = bar(d, 16), bar(d, 23)
        if direction == 0 or not e or not x:
            continue
        out.append((d, trade_ret(direction, e[0], x[0], spread)))
    return pd.Series(dict(out))


# ---------------- H-H weekend gap fade ----------------
def h_h(spread):
    idx = H.index
    wk = idx.isocalendar()
    key = wk.year.values * 100 + wk.week.values
    starts = np.where(key[1:] != key[:-1])[0] + 1
    o, hi, lo, c = H.o.values, H.h.values, H.l.values, H.c.values
    out = []
    for s in starts:
        if s + 1 >= len(idx):
            continue
        prev_close = c[s - 1]
        gap = o[s] - prev_close
        if abs(gap) / prev_close < 0.003:
            continue
        direction = -np.sign(gap)
        day = idx[s + 1].normalize()
        if idx[s + 1].hour >= 10 or not bar(day, 10):
            continue
        entry = o[s + 1]
        if (direction > 0 and entry >= prev_close) or (direction < 0 and entry <= prev_close):
            continue                            # gap already filled before entry: no trade
        exit_px = None
        j = s + 1
        while j < len(idx) and idx[j].normalize() == day and idx[j].hour < 10:
            if direction > 0 and hi[j] >= prev_close:
                exit_px = prev_close            # sell at bid = target
                break
            if direction < 0 and lo[j] + spread <= prev_close:
                exit_px = prev_close - spread   # buy back at ask = target (expressed as bid)
                break
            j += 1
        if exit_px is None:
            exit_px = bar(day, 10)[0]
        out.append((idx[s + 1], trade_ret(direction, entry, exit_px, spread)))
    return pd.Series(dict(out))


# ---------------- H-J overreaction reversal ----------------
def h_j(spread):
    r = D.c.pct_change()
    sig = r.rolling(20).std().shift(1)
    out = []
    busy_until = None
    for i, d in enumerate(DAYS):
        if pd.isna(sig[d]) or i + 4 >= len(DAYS):
            continue
        if r[d] <= -2 * sig[d]:
            direction = 1
        elif r[d] >= 2 * sig[d]:
            direction = -1
        else:
            continue
        d_in, d_out = DAYS[i + 1], DAYS[i + 4]
        if busy_until is not None and d_in < busy_until:
            continue
        a, b = bar(d_in, 1), bar(d_out, 1)
        if not a or not b:
            continue
        out.append((d_in, trade_ret(direction, a[0], b[0], spread, swap_cost(d_in, d_out, direction))))
        busy_until = d_out
    return pd.Series(dict(out))


# ---------------- H-K NR7 breakout (returns R-multiples) ----------------
def h_k(spread):
    rng = D.h - D.l
    out = []
    for i in range(6, len(DAYS) - 1):
        d = DAYS[i]
        if not (rng.iloc[i] < rng.iloc[i - 6:i].min()):
            continue
        dh, dl = D.h.iloc[i], D.l.iloc[i]
        nd = DAYS[i + 1]
        g = BYDAY.get(nd)
        if g is None or not bar(nd, 23):
            continue
        g = g[(g.index.hour >= 1) & (g.index.hour < 23)]
        pos = None
        res = None
        for t, o, hi, lo in zip(g.index, g.o.values, g.h.values, g.l.values):
            if pos is None:
                up, dn = hi >= dh, lo <= dl            # long: bid breaks D high; short: bid breaks D low
                if up and dn:
                    break                              # ambiguous: skip the day
                if up:
                    eb = max(o, dh); R = eb - dl
                    pos = (1, eb, R)
                elif dn:
                    eb = min(o, dl); R = dh - eb
                    pos = (-1, eb, R)
                else:
                    continue
                if R <= 0:
                    pos = None; break
                continue                               # stop-in-entry-hour is covered by the skip rule
            direction, eb, R = pos
            if direction > 0:
                if lo <= dl:
                    res = (min(o, dl) - eb - spread) / R; break
                if hi >= eb + 2 * R:
                    res = (2 * R - spread) / R; break
            else:
                if hi + spread >= dh:
                    res = (eb - (max(o, dh - spread) + spread)) / R; break
                if lo + spread <= eb - 2 * R:
                    res = 2.0; break
        if pos is not None and res is None:
            direction, eb, R = pos
            x = bar(nd, 23)[0]
            res = (direction * (x - eb) - spread) / R
        if res is not None:
            out.append((nd, res))
    return pd.Series(dict(out))


# ---------------- H-M Asia drift with trend filter (daily series incl. flat days) ----------------
def h_m(spread):
    sma = D.c.rolling(200).mean()
    out = {}
    for i in range(1, len(DAYS)):
        d, prev = DAYS[i], DAYS[i - 1]
        a, b = bar(d, 1), bar(d, 10)
        if not a or not b or pd.isna(sma[prev]):
            continue
        if D.c[prev] <= sma[prev]:
            out[d] = 0.0
            continue
        p0 = a[0] + spread
        g = BYDAY[d]
        seg = g[(g.index.hour >= 1) & (g.index.hour < 10)]
        px = b[0]
        sl = p0 * 0.97
        hit = seg[seg.l <= sl]
        if len(hit):
            px = min(sl, hit.o.iloc[0])
        out[d] = (px - p0) / p0
    return pd.Series(out)


def tstat(x):
    x = x.dropna()
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))


def evaluate(name, f, daily=False):
    s = f(0.30).sort_index(); s2 = f(0.60)
    s.index = pd.to_datetime(s.index)
    trades = s[s != 0] if daily else s
    h1 = s[s.index < "2018-01-01"]; h2 = s[s.index >= "2018-01-01"]
    yr_n = trades.groupby(trades.index.year).size()
    yr = s.groupby(s.index.year).sum()[yr_n[yr_n >= 5].index]
    t = tstat(s)
    gp, gl = trades[trades > 0].sum(), -trades[trades < 0].sum()
    pf = gp / gl if gl > 0 else np.inf
    sharpe = s.mean() / s.std() * np.sqrt(252) if daily else None
    res = {"R1 t>=2.7": t >= 2.7, "R2 both halves +": h1.mean() > 0 and h2.mean() > 0,
           "R3 >=60% yrs +": (yr > 0).mean() >= 0.6, "R4 2x spread +": s2.mean() > 0}
    res["R5 " + ("Sharpe>=0.5" if daily else "PF>=1.15")] = (sharpe >= 0.5) if daily else (pf >= 1.15)
    unit = "R" if name.startswith("H-K") else "%"
    mean = s.mean() if unit == "R" else 100 * s.mean()
    print(f"\n{name}: trades={len(trades)}  mean/trade={mean:.4f}{unit}  t={t:.2f}  PF={pf:.2f}"
          + (f"  Sharpe={sharpe:.2f}" if daily else "") + f"  win%={100*(trades>0).mean():.0f}")
    print(f"   halves mean: 2009-17={h1.mean()*(1 if unit=='R' else 100):.4f}  2018-26={h2.mean()*(1 if unit=='R' else 100):.4f}"
          f"   years +: {(yr>0).sum()}/{len(yr)}   2x-spread mean={s2.mean()*(1 if unit=='R' else 100):.4f}")
    print("   by year:", {int(k): round(v * (1 if unit == 'R' else 100), 2) for k, v in yr.items()})
    if daily:
        ex = s[s.index < "2015-01-01"]
        exy = ex.groupby(ex.index.year).sum()
        sh = ex.mean() / ex.std() * np.sqrt(252)
        res["R6 2009-14 Sharpe>=0.5 & 4/6 yrs"] = sh >= 0.5 and (exy > 0).sum() >= 4
        print(f"   2009-2014 only: Sharpe={sh:.2f}  years +={(exy>0).sum()}/{len(exy)}")
    verdict = "PASS" if all(res.values()) else "FAIL"
    print("   ", "  ".join(f"{k}:{'ok' if v else 'NO'}" for k, v in res.items()), "=>", verdict)
    return verdict


if __name__ == "__main__":
    print(f"Data: {H.index.min()} -> {H.index.max()}, {len(H)} H1 bars, {len(DAYS)} trading days")
    v = {}
    v["H-E"] = evaluate("H-E turn of month", h_e)
    v["H-G"] = evaluate("H-G US-data drift", h_g)
    v["H-H"] = evaluate("H-H weekend gap fade", h_h)
    v["H-J"] = evaluate("H-J overreaction reversal", h_j)
    v["H-K"] = evaluate("H-K NR7 breakout (R units)", h_k)
    v["H-M"] = evaluate("H-M Asia drift + 200d trend filter", h_m, daily=True)
    print("\nSUMMARY:", v)
