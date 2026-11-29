import numpy as np, pandas as pd
from bt import load_m1
import round5 as R5, round4 as R
rng = np.random.default_rng(7)
orb = pd.read_csv("orb_all_years.csv"); oR = orb.R.values; oS = orb.stop.values
PRICE = 3645.0; MIN = 0.10; STEP = 0.01; P_ORB = 0.92
def asia_from(spread, start_h):
    out = []
    for d in R.DAYS:
        a, b = R.bar(d, start_h), R.bar(d, 10)
        if not a or not b: continue
        p0 = a[0] + spread; g = R.BYDAY[d]; seg = g[(g.index.hour >= start_h) & (g.index.hour < 10)]
        px, sl = b[0], p0 * 0.97; hit = seg[seg.l <= sl]
        if len(hit): px = min(sl, hit.o.iloc[0])
        out.append((px - p0) / p0)
    return np.array(out)
R5.use(R5.GOLD_H)
ar_old = asia_from(0.30, 1); ar_17 = asia_from(0.30, 2)
P = "/mnt/user-data/uploads/dev/GoldTurboScalper/data/"
m1 = pd.concat([load_m1(P + f) for f in ["GOLD_M1_2023_2024.csv", "GOLD_M1_2025.csv", "GOLD_M1.csv"]]).sort_index()
m1 = m1[~m1.index.duplicated()]; o = m1.o
ar_m1 = []
for d in sorted(set(m1.index.normalize())):
    if d.dayofweek >= 5: continue
    a, b = o.get(d + pd.Timedelta(hours=1, minutes=5)), o.get(d + pd.Timedelta(hours=10))
    if a is None or b is None: continue
    ar_m1.append((b - (a + 0.30)) / (a + 0.30))
ar_m1 = np.array(ar_m1)
def sim(ar, N=20000, start=7.92, target=100):
    hit = 0; days = []
    for _ in range(N):
        e = start
        for d in range(1, 1301):
            oz = max(MIN, np.floor(e * 50 / PRICE / STEP) * STEP)
            if oz * PRICE / e <= 80: e += oz * PRICE * ar[rng.integers(len(ar))]
            if e < 0.5: break
            if rng.random() <= P_ORB:
                i = rng.integers(len(oR)); stop = oS[i]; z = np.floor(e * 0.30 / stop / STEP) * STEP
                if z < MIN:
                    z = MIN if MIN * stop / e <= 0.40 else 0
                e += z * stop * oR[i]
            if e < 0.5: break
            if e >= target: hit += 1; days.append(d); break
    return hit / N, (np.median(days) if days else None)
for label, ar in (("OLD estimate (reopen artifact, 2009-26)", ar_old),
                  ("Realistic, 7:05 entry, 2023-26 only (bull years)", ar_m1),
                  ("Conservative, skip reopen hour, 2009-26", ar_17)):
    p, m = sim(ar)
    print(f"{label:50s} Asia mean {ar.mean()*1e4:+.2f}bp/day -> P($7.92->$100) = {p:.1%}, median {m} trading days")
