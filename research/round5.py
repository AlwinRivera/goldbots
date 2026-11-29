"""Round 5: confirm Round 4 leads on SILVER (gross returns), rules as pre-registered 2026-11-30 00:10 PHT."""
import numpy as np
import pandas as pd
import round4 as R
from hyp import load_hourly, daily_from_hourly

GOLD_H = R.H.copy()
SILVER_H = load_hourly(["SILVER_H1_2009_2026.csv"])


def use(Hx):
    Hx = Hx[~Hx.index.duplicated()]
    Hx = Hx[Hx.index.dayofweek < 5].sort_index()
    R.H = Hx
    R.D = daily_from_hourly(Hx)
    R.DAYS = list(R.D.index)
    R.DPOS = {d: i for i, d in enumerate(R.DAYS)}
    R.BAR = {(t.normalize(), t.hour): (o, h, l, c) for t, o, h, l, c in
             zip(Hx.index, Hx.o.values, Hx.h.values, Hx.l.values, Hx.c.values)}
    R.BYDAY = {d: g for d, g in Hx.groupby(Hx.index.normalize())}


def costs(on):
    R.SWAP_LONG, R.SWAP_SHORT = (0.0002, 0.00005) if on else (0.0, 0.0)


def h_cont(spread):
    """S-B: same rules as H-J but trading in the SAME direction as the big day."""
    r = R.D.c.pct_change()
    sig = r.rolling(20).std().shift(1)
    out, busy_until = [], None
    for i, d in enumerate(R.DAYS):
        if pd.isna(sig[d]) or i + 4 >= len(R.DAYS):
            continue
        if r[d] >= 2 * sig[d]:
            direction = 1
        elif r[d] <= -2 * sig[d]:
            direction = -1
        else:
            continue
        d_in, d_out = R.DAYS[i + 1], R.DAYS[i + 4]
        if busy_until is not None and d_in < busy_until:
            continue
        a, b = R.bar(d_in, 1), R.bar(d_out, 1)
        if not a or not b:
            continue
        out.append((d_in, R.trade_ret(direction, a[0], b[0], spread, R.swap_cost(d_in, d_out, direction))))
        busy_until = d_out
    return pd.Series(dict(out))


def h_asia(spread):
    """S-A: long 01:00 -> 10:00 every weekday with a 3% stop (daily series)."""
    out = {}
    for d in R.DAYS:
        a, b = R.bar(d, 1), R.bar(d, 10)
        if not a or not b:
            continue
        p0 = a[0] + spread
        g = R.BYDAY[d]
        seg = g[(g.index.hour >= 1) & (g.index.hour < 10)]
        px, sl = b[0], p0 * 0.97
        hit = seg[seg.l <= sl]
        if len(hit):
            px = min(sl, hit.o.iloc[0])
        out[d] = (px - p0) / p0
    return pd.Series(out)


def check(name, s, daily=False, unit="%"):
    s = s.sort_index(); s.index = pd.to_datetime(s.index)
    k = 1 if unit == "R" else 100
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    h1, h2 = s[s.index < "2018-01-01"], s[s.index >= "2018-01-01"]
    n_y = s.groupby(s.index.year).size(); yr = s.groupby(s.index.year).sum()[n_y[n_y >= 5].index]
    gp, gl = s[s > 0].sum(), -s[s < 0].sum(); pf = gp / gl
    sh = s.mean() / s.std() * np.sqrt(252)
    res = {"C1 t>=2.3": t >= 2.3, "C2 both halves +": h1.mean() > 0 and h2.mean() > 0,
           "C3 >=60% yrs +": (yr > 0).mean() >= 0.6,
           ("C4 Sharpe>=0.4" if daily else "C4 PF>=1.10"): (sh >= 0.4) if daily else (pf >= 1.10)}
    print(f"\n{name}: n={len(s)} mean={s.mean()*k:.4f}{unit} t={t:.2f} PF={pf:.2f}" + (f" Sharpe={sh:.2f}" if daily else "")
          + f" | halves {h1.mean()*k:.4f} / {h2.mean()*k:.4f} | years + {(yr>0).sum()}/{len(yr)}")
    print("   by year:", {int(y): round(v * k, 2) for y, v in yr.items()})
    v = "PASS" if all(res.values()) else "FAIL"
    print("   ", "  ".join(f"{a}:{'ok' if b else 'NO'}" for a, b in res.items()), "=>", v)
    return v


if __name__ == "__main__":
    use(SILVER_H)
    print(f"SILVER {R.H.index.min()} -> {R.H.index.max()}, {len(R.DAYS)} days")
    costs(False)
    v = {"S-A": check("S-A Asia drift (silver, gross)", h_asia(0.0), daily=True),
         "S-B": check("S-B big-day continuation (silver, gross)", h_cont(0.0)),
         "S-C": check("S-C turn of month (silver, gross)", R.h_e(0.0)),
         "S-D": check("S-D NR7 breakout (silver, gross, R)", R.h_k(0.0), unit="R")}
    costs(True)
    print("\n(info) silver NET at $0.03 spread: Asia mean %.2fbp/day | cont %.3f%% | TOM %.3f%% | NR7 %.3fR" % (
        h_asia(0.03).mean() * 1e4, h_cont(0.03).mean() * 100, R.h_e(0.03).mean() * 100, R.h_k(0.03).mean()))
    use(GOLD_H)
    g1, g2 = h_cont(0.30), h_cont(0.60)
    print(f"\nGOLD continuation with costs: mean {g1.mean()*100:.3f}% (t {g1.mean()/(g1.std()/len(g1)**.5):.2f}, n {len(g1)}), "
          f"at 2x spread {g2.mean()*100:.3f}%  -> {'positive' if g2.mean() > 0 else 'NOT positive'}")
    print("\nSUMMARY (silver confirmation):", v)
