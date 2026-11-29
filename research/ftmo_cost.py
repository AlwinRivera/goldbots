"""FTMO 2-Step $10k EV per setup, assuming ZERO true edge: each bot's trade outcomes are re-centred to
zero and then charged its real spread cost per trade (in R). 1.5% risk per trade, payouts every 10 days."""
import numpy as np, pandas as pd
import round4 as R, round5 as R5
rng = np.random.default_rng(3)
orb = pd.read_csv("orb_all_years.csv"); wide = pd.read_csv("orb_wide_trades.csv")
R5.use(R5.GOLD_H); R5.costs(False); nr7g = R.h_k(0.0).values
D_ORB  = orb.R.values - orb.R.mean() - np.mean(0.30 / orb.stop.values)
D_WIDE = wide.R.values - wide.R.mean() - np.mean(0.30 / wide.stop.values)
D_NR7  = nr7g - nr7g.mean() - 0.014
P_ORB, P_NR7 = 0.92, 0.157
def day_pnl(cfg, risk):
    x = 0.0
    if "orb" in cfg and rng.random() < P_ORB: x += D_ORB[rng.integers(len(D_ORB))]
    if "wide" in cfg and rng.random() < P_ORB: x += D_WIDE[rng.integers(len(D_WIDE))]
    if "nr7" in cfg and rng.random() < P_NR7: x += D_NR7[rng.integers(len(D_NR7))]
    return x * risk * 10000.0
def run(cfg, risk=0.015, N=6000, fee=97.0):
    ev = []; funded = 0; anyp = 0; tdays = []
    for _ in range(N):
        ok_all = True; days = 0
        for target in (1000.0, 500.0):
            b = 10000.0; n = 0; ok = False
            for d in range(4000):
                x = day_pnl(cfg, risk); n += 1
                if x <= -500.0: break
                b += x
                if b <= 9000.0: break
                if b >= 10000.0 + target and n >= 4: ok = True; break
            days += n
            if not ok: ok_all = False; break
        if not ok_all: ev.append(-fee); continue
        funded += 1; tdays.append(days)
        b = 10000.0; paid = 0.0; got = False
        for d in range(250):
            x = day_pnl(cfg, risk)
            if x <= -500.0: break
            b += x
            if b <= 9000.0: break
            if (d + 1) % 10 == 0 and b > 10000.0: paid += 0.8 * (b - 10000.0); got = True; b = 10000.0
        anyp += got; ev.append(paid + (fee if got else 0) - fee)
    return funded / N, anyp / N, np.mean(ev), (np.median(tdays) if tdays else np.nan)
print(f"cost/trade: ORB {np.mean(0.30/orb.stop):.3f}R | wide ORB {np.mean(0.30/wide.stop):.3f}R | NR7 0.014R")
for name, cfg in (("ORB (middle stop) - current", ("orb",)), ("ORB (middle stop) + NR7 - current FTMO", ("orb", "nr7")),
                  ("Wide-stop ORB", ("wide",)), ("Wide-stop ORB + NR7", ("wide", "nr7")), ("NR7 only", ("nr7",))):
    f, a, ev, md = run(cfg)
    print(f"{name:40s} funded {f:5.1%}  any payout {a:5.1%}  EV {ev:+5.0f} USD/attempt  median trading days to funded {md}")
