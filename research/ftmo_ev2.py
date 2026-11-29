"""2-Step vs 1-Step (zero-edge and slightly-losing trade streams), $10k scale; sizes scale linearly.
1-Step: target 10%, daily loss 3%, max loss = max(highest EOD balance, initial) - 10% of initial (trailing),
Best Day <= 50% of positive days' profit to pass AND for each reward; 90% reward; fee EUR 79 (~$86) not refunded.
Optimistic assumption: after a reward the trailing high-water mark resets to the initial balance."""
import numpy as np, pandas as pd
rng = np.random.default_rng(5)
orbR = pd.read_csv("orb_all_years.csv").R.values
def bestday_ok(day_pnls):
    pos = [p for p in day_pnls if p > 0]
    return len(pos) > 0 and max(pos) <= 0.5 * sum(pos)
def one_step(R, risk, N=6000, fee=86.0, days_funded=250):
    out = []; funded = 0; anyp = 0
    for _ in range(N):
        b = 10000.0; hwm = 10000.0; pnl = []; ok = False
        for d in range(3000):
            x = R[rng.integers(len(R))] * risk * 10000.0
            if x <= -300.0: break                         # 3% daily loss
            b += x; pnl.append(x)
            if b <= max(hwm, 10000.0) - 1000.0: break     # trailing max loss
            hwm = max(hwm, b)                             # EOD high-water mark
            if b >= 11000.0 and d >= 3 and bestday_ok(pnl): ok = True; break
        if not ok: out.append(-fee); continue
        funded += 1
        b = 10000.0; hwm = 10000.0; per = []; paid = 0.0; got = False
        for d in range(days_funded):
            x = R[rng.integers(len(R))] * risk * 10000.0
            if x <= -300.0: break
            b += x; per.append(x)
            if b <= max(hwm, 10000.0) - 1000.0: break
            hwm = max(hwm, b)
            if (d + 1) % 10 == 0 and b > 10000.0 and bestday_ok(per):
                paid += 0.9 * (b - 10000.0); got = True; b = 10000.0; hwm = 10000.0; per = []
        anyp += got
        out.append(paid - fee)
    out = np.array(out)
    return funded / N, anyp / N, out.mean()
def two_step(R, risk, N=6000, fee=97.0, days_funded=250):
    out = []; funded = 0; anyp = 0; payouts_only = []
    for _ in range(N):
        def phase(target):
            b = 10000.0
            for d in range(3000):
                b += R[rng.integers(len(R))] * risk * 10000.0
                if b <= 9000.0: return False
                if b >= 10000.0 + target and d >= 3: return True
            return False
        if not (phase(1000.0) and phase(500.0)): out.append(-fee); payouts_only.append(0.0); continue
        funded += 1
        b = 10000.0; paid = 0.0; got = False
        for d in range(days_funded):
            b += R[rng.integers(len(R))] * risk * 10000.0
            if b <= 9000.0: break
            if (d + 1) % 10 == 0 and b > 10000.0:
                paid += 0.8 * (b - 10000.0); got = True; b = 10000.0
        anyp += got; payouts_only.append(paid)
        out.append(paid + (fee if got else 0.0) - fee)
    return funded / N, anyp / N, np.mean(out), np.mean(payouts_only)
for label, R in (("ZERO edge", orbR - orbR.mean()), ("Slightly losing -0.05R", orbR - orbR.mean() - 0.05)):
    print(f"\n{label}  ($10k)")
    for risk in (0.01, 0.015):
        f, a, ev, po = two_step(R, risk)
        print(f"  2-Step {risk*100:.1f}%: funded {f:.1%}  any payout {a:.1%}  EV {ev:+.0f} USD   (payouts only, per attempt: {po:.0f})")
    for risk in (0.005, 0.01, 0.015):
        f, a, ev = one_step(R, risk)
        print(f"  1-Step {risk*100:.1f}%: funded {f:.1%}  any payout {a:.1%}  EV {ev:+.0f} USD")
