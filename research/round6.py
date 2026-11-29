"""Round 6: G-1 intraday momentum, G-2 Friday weekend hedge, G-3 silver leads gold (pre-registered 00:35 PHT)."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5

def g1(spread):
    out = {}
    for d in R.DAYS:
        a, b, e, x = R.bar(d, 15), R.bar(d, 17), R.bar(d, 21), R.bar(d, 23)
        if not (a and b and e and x): continue
        s = np.sign(b[0] - a[0])
        if s == 0: continue
        out[d] = R.trade_ret(s, e[0], x[0], spread)
    return pd.Series(out)

def g2(spread):
    out = {}
    for d in R.DAYS:
        if d.dayofweek != 4: continue
        a, x = R.bar(d, 10), R.bar(d, 23)
        if not (a and x): continue
        out[d] = R.trade_ret(1, a[0], x[0], spread)
    return pd.Series(out)

def g3(spread):
    G, S = R5.GOLD_H, R5.SILVER_H
    G = G[~G.index.duplicated()]; S = S[~S.index.duplicated()]
    j = G.join(S, how="inner", lsuffix="_g", rsuffix="_s")
    j = j[j.index.dayofweek < 5]
    rs = (j.c_s / j.o_s - 1).values; rg = (j.c_g / j.o_g - 1).values
    t = j.index; og = G.o
    out = {}; busy = pd.Timestamp("1970-01-01")
    for i in range(len(j)):
        h = t[i].hour
        if h in (0, 1) or t[i] < busy: continue
        if rs[i] >= 0.005 and rg[i] < 0.5 * rs[i]: s = 1
        elif rs[i] <= -0.005 and rg[i] > 0.5 * rs[i]: s = -1
        else: continue
        te, tx = t[i] + pd.Timedelta(hours=1), t[i] + pd.Timedelta(hours=3)
        if te.hour in (0, 1) or tx.normalize() != t[i].normalize(): continue
        if te not in og.index or tx not in og.index: continue
        out[te] = R.trade_ret(s, og[te], og[tx], spread)
        busy = tx
    return pd.Series(out)

def stats(s):
    s = s.sort_index(); s.index = pd.to_datetime(s.index)
    t = s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))
    h1, h2 = s[s.index < "2018-01-01"].mean(), s[s.index >= "2018-01-01"].mean()
    n_y = s.groupby(s.index.year).size(); yr = s.groupby(s.index.year).sum()[n_y[n_y >= 5].index]
    pf = s[s > 0].sum() / -s[s < 0].sum()
    return s, t, h1, h2, yr, pf

def gold_check(name, f, tmin):
    R5.use(R5.GOLD_H); R5.costs(True)
    s, t, h1, h2, yr, pf = stats(f(0.30)); s2 = f(0.60)
    res = {"P1 t": t >= tmin, "P2 halves": h1 > 0 and h2 > 0, "P3 yrs": (yr > 0).mean() >= 0.6,
           "P4 2x spread": s2.mean() > 0, "P5 PF": pf >= 1.10}
    print(f"\n{name} GOLD net: n={len(s)} mean={s.mean()*100:.4f}% t={t:.2f} PF={pf:.2f} halves {h1*100:.4f}/{h2*100:.4f}"
          f" yrs+ {(yr>0).sum()}/{len(yr)} 2x={s2.mean()*100:.4f}%")
    print("   by year:", {int(y): round(v * 100, 2) for y, v in yr.items()})
    return res, np.sign(s.mean())

def silver_check(f, sign):
    R5.use(R5.SILVER_H); R5.costs(False)
    s, t, h1, h2, yr, pf = stats(f(0.0))
    ok = (t * sign >= 2.0) and (h1 * sign > 0) and (h2 * sign > 0)
    print(f"   SILVER gross: n={len(s)} mean={s.mean()*100:.4f}% t={t:.2f} halves {h1*100:.4f}/{h2*100:.4f} yrs+ {(yr>0).sum()}/{len(yr)}")
    return ok

if __name__ == "__main__":
    out = {}
    for name, f, tmin, use_silver in (("G-1 intraday momentum", g1, 2.4, True),
                                      ("G-2 Friday weekend hedge", g2, 2.4, True),
                                      ("G-3 silver leads gold", g3, 3.0, False)):
        res, sign = gold_check(name, f, tmin)
        if use_silver: res["P6 silver"] = silver_check(f, sign)
        v = "PASS" if all(res.values()) else "FAIL"
        print("   ", "  ".join(f"{k}:{'ok' if x else 'NO'}" for k, x in res.items()), "=>", v)
        out[name] = v
    print("\nSUMMARY:", out)
