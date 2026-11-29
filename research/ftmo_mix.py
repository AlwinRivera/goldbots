"""FTMO 2-Step $10k: risk split between ORB and NR7. Assumption A: no edge anywhere (costs only).
Assumption B: NR7 has a +0.10R/trade edge after costs (about its 2009-26 EA-rule result; fresh 2004-09 was +0.17R)."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5
rng = np.random.default_rng(9)
orb = pd.read_csv("orb_all_years.csv")
R5.use(R5.GOLD_H); R5.costs(False); nr7g = R.h_k(0.0).values
D_ORB = orb.R.values - orb.R.mean() - np.mean(0.30 / orb.stop.values)
def nr7_dist(edge): return nr7g - nr7g.mean() - 0.014 + (edge + 0.014 if edge else 0.0)
def run(r_orb, r_nr7, D_NR7, N=5000, fee=97.0):
    ev = []; funded = 0; anyp = 0; tdays = []
    def day():
        x = 0.0
        if r_orb and rng.random() < 0.92: x += D_ORB[rng.integers(len(D_ORB))] * r_orb
        if r_nr7 and rng.random() < 0.157: x += D_NR7[rng.integers(len(D_NR7))] * r_nr7
        return x * 10000.0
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
for label, edge in (("A: no edge anywhere", 0.0), ("B: NR7 +0.10R edge", 0.10)):
    print(f"\n{label}")
    for r_orb, r_nr7 in ((0.015, 0.015), (0.010, 0.020), (0.010, 0.030), (0.005, 0.030), (0.0, 0.030)):
        f, a, ev, md = run(r_orb, r_nr7, nr7_dist(edge))
        print(f"  ORB {r_orb*100:.1f}% + NR7 {r_nr7*100:.1f}%: funded {f:5.1%}  any payout {a:5.1%}  EV {ev:+5.0f} USD  median days to funded {md}")
