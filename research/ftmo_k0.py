"""FTMO 2-Step $10k with the daily-breakout bot (every day, NR7 rules), sampling whole historical days
(gold 2004-26, net of $0.30) so trade frequency and NR7 mix are real. Edge assumptions:
A = none (outcomes re-centred to 0, then real spread cost charged), B = half the measured edge, C = measured."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5, round8 as R8, k0_check as K
rng = np.random.default_rng(17)
df = K.run(R8.GOLD_ALL, 0.30, lambda i, r, h, l: True)
df.to_csv("k0_gold_trades.csv")
R5.use(R8.GOLD_ALL); days = R.DAYS[8:]
rec = df.reindex(days)                                   # NaN = no trade that day
cost = (0.30 / rec.stop).fillna(0).values
Rn = rec.R.values; nr7 = rec.nr7.fillna(False).values.astype(bool); has = ~np.isnan(Rn)
mean_n, mean_o = np.nanmean(Rn[nr7 & has]), np.nanmean(Rn[~nr7 & has])
def dist(k):   # k=0 none, 0.5 half, 1 measured
    x = Rn.copy()
    x[nr7 & has] = x[nr7 & has] - mean_n * (1 - k) - cost[nr7 & has] * (1 - k)
    x[~nr7 & has] = x[~nr7 & has] - mean_o * (1 - k) - cost[~nr7 & has] * (1 - k)
    return np.nan_to_num(x)
def run(X, r_other, r_nr7, N=5000, fee=97.0):
    ev = []; funded = 0; anyp = 0; tdays = []
    risk = np.where(nr7, r_nr7, r_other)
    def day():
        i = rng.integers(len(X)); return X[i] * risk[i] * 10000.0
    for _ in range(N):
        days = 0; ok_all = True
        for target in (1000.0, 500.0):
            b = 10000.0; n = 0; ok = False
            for d in range(3000):
                x = day(); n += 1
                if x <= -500.0: break
                b += x
                if b <= 9000.0: break
                if b >= 10000.0 + target and n >= 4: ok = True; break
            days += n
            if not ok: ok_all = False; break
        if not ok_all: ev.append(-fee); continue
        funded += 1; tdays.append(days); b = 10000.0; paid = 0.0; got = False
        for d in range(250):
            x = day()
            if x <= -500.0: break
            b += x
            if b <= 9000.0: break
            if (d + 1) % 10 == 0 and b > 10000.0: paid += 0.8 * (b - 10000.0); got = True; b = 10000.0
        anyp += got; ev.append(paid + (fee if got else 0) - fee)
    return funded / N, anyp / N, np.mean(ev), (np.median(tdays) if tdays else np.nan)
print(f"trade days {has.mean():.0%} of days, NR7 share {nr7[has].mean():.0%}, measured: NR7 {mean_n:+.3f}R other {mean_o:+.3f}R")
for label, k in (("A no edge", 0.0), ("B half edge", 0.5), ("C measured edge", 1.0)):
    X = dist(k); print(f"\n{label}")
    for name, ro, rn in (("NR7 only 3% (current)", 0.0, 0.03), ("every day 1.5%", 0.015, 0.015), ("every day 2%", 0.02, 0.02),
                         ("every day 1.5%, NR7 days 3%", 0.015, 0.03)):
        f, a, ev, md = run(X, ro, rn)
        print(f"  {name:30s} funded {f:5.1%}  any payout {a:5.1%}  EV {ev:+5.0f} USD  median days to funded {md}")
