import numpy as np, pandas as pd
from bt import load_m1
import round4 as R
P = "/mnt/user-data/uploads/dev/GoldTurboScalper/data/"
m1 = pd.concat([load_m1(P + f) for f in ["GOLD_M1_2023_2024.csv", "GOLD_M1_2025.csv", "GOLD_M1.csv"]]).sort_index()
m1 = m1[~m1.index.duplicated()]; m1 = m1[m1.index.dayofweek < 5]
o = m1.o
# 1) hour-by-hour average return, H1, all 2009-2026 (gold) and silver
H = R.H.copy(); H["r"] = H.c / H.o - 1
print("1) GOLD avg return by server hour (bp):", {h: round(H.r[H.index.hour == h].mean() * 1e4, 2) for h in range(0, 11)})
import round5 as R5
S = R5.SILVER_H.copy(); S = S[S.index.dayofweek < 5]; S["r"] = S.c / S.o - 1
print("   SILVER avg return by server hour (bp):", {h: round(S.r[S.index.hour == h].mean() * 1e4, 2) for h in range(0, 11)})
# 2) gold M1 2023-2026: drift to 10:00 depending on the entry minute (gross, bid to bid)
days = sorted(set(m1.index.normalize()))
rows = []
for d in days:
    try:
        x10 = o.get(d + pd.Timedelta(hours=10))
        if x10 is None: continue
        rec = {"day": d}
        for mins in (0, 1, 2, 5, 7, 15, 30, 60):
            t = d + pd.Timedelta(hours=1, minutes=mins)
            px = o.get(t)
            rec[mins] = (x10 / px - 1) if px is not None else np.nan
        rows.append(rec)
    except Exception:
        pass
df = pd.DataFrame(rows).set_index("day")
print("\n2) GOLD M1 2023-2026, gross drift from entry to 10:00, by entry time:")
for c in df.columns:
    s = df[c].dropna()
    print(f"   entry 01:{c:02d}  days={len(s)}  mean={s.mean()*1e4:+.2f}bp  t={s.mean()/(s.std()/len(s)**.5):.2f}")
# 3) does the bid jump in the first minutes after the open? (spread artifact signature)
first = []
for d in days:
    a, b = o.get(d + pd.Timedelta(hours=1)), o.get(d + pd.Timedelta(hours=1, minutes=5))
    if a is not None and b is not None: first.append(b / a - 1)
first = pd.Series(first)
print(f"\n3) bid move 01:00 -> 01:05: mean {first.mean()*1e4:+.2f}bp, t {first.mean()/(first.std()/len(first)**.5):.2f}, n {len(first)}")
