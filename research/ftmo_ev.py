"""Expected value of one FTMO 2-Step $10k attempt, per risk-per-trade, from real trade distributions.
Rules (2026): P1 +10%, P2 +5%, max daily loss 5% (one trade/day here, so only matters above ~3% risk),
max loss 10% of initial, min 4 trading days per phase, no time limit, fee EUR 89 (~$97) refunded with
the first reward, reward 80%, payout every 10 trading days (14 calendar days). Funded run = 1 year."""
import numpy as np, pandas as pd
rng = np.random.default_rng(11)
orbR = pd.read_csv("orb_all_years.csv").R.values            # 917 real ORB trades (2023-26), mean +0.03R
FEE = 97.0
def phase(R, risk, target, start=10000.0, maxdays=2000):
    """returns (passed, days) for one phase; one trade per trading day."""
    b = start; floor = 9000.0
    draws = R[rng.integers(len(R), size=maxdays)] * risk * 10000.0
    path = b + np.cumsum(draws)
    hit_t = np.argmax(path >= start + target) if (path >= start + target).any() else maxdays
    hit_f = np.argmax(path <= floor) if (path <= floor).any() else maxdays
    hit_t = max(hit_t, 3)                        # need >= 4 trading days
    if hit_t < hit_f and hit_t < maxdays and path[hit_t] >= start + target: return True, hit_t + 1
    if hit_t < hit_f and hit_t < maxdays:        # reached target before day 4 then kept trading: check later
        later = np.where((path >= start + target) & (np.arange(maxdays) >= 3))[0]
        if len(later) and later[0] < hit_f: return True, later[0] + 1
    return False, min(hit_f, maxdays)
def funded(R, risk, days=250):
    b = 10000.0; paid = 0.0; npay = 0
    for d in range(days):
        b += R[rng.integers(len(R))] * risk * 10000.0
        if b <= 9000.0: break
        if (d + 1) % 10 == 0 and b > 10000.0:
            paid += 0.8 * (b - 10000.0); npay += 1; b = 10000.0
    return paid, npay
def run(R, risk, N=6000):
    p1 = p2 = 0; pay = []; anypay = 0; tdays = []
    for _ in range(N):
        ok, d1 = phase(R, risk, 1000.0)
        if not ok: pay.append(0.0); continue
        p1 += 1
        ok, d2 = phase(R, risk, 500.0)
        if not ok: pay.append(0.0); continue
        p2 += 1; tdays.append(d1 + d2)
        paid, npay = funded(R, risk)
        if npay: anypay += 1; paid += FEE
        pay.append(paid)
    pay = np.array(pay)
    return p1 / N, p2 / N, anypay / N, pay.mean() - FEE, (np.median(tdays) if tdays else np.nan)
for label, R in (("ZERO edge (ORB trades, mean shifted to 0)", orbR - orbR.mean()),
                 ("Our ORB as backtested (+0.03R/trade)", orbR),
                 ("Slightly losing (-0.05R/trade, costs)", orbR - orbR.mean() - 0.05)):
    print(f"\n{label}")
    print("  risk/trade  P(pass P1)  P(funded)  P(any payout)  EV per attempt  median days to funded")
    for risk in (0.0025, 0.005, 0.0075, 0.01, 0.015, 0.02, 0.025, 0.03):
        a, b, c, ev, md = run(R, risk)
        print(f"    {risk*100:4.2f}%      {a:6.1%}     {b:6.1%}      {c:6.1%}        {ev:+7.0f} USD        {md}")
