# Round 4 (written 2026-11-29 23:59 PHT, BEFORE any of the tests below were coded or run)
Data: gold H1, XM-style server time (New York + 7h), 2009-03-16 -> 2026-11-27 (all three H1 files joined).
Costs: $0.30 spread per round trip; swap long -0.02%/day, short -0.005%/day of notional, x3 on Wednesday,
for any position held over server midnight. Each rule is frozen exactly as written and run ONCE. No tuning.

Pass rules (ALL required). Six hypotheses are tested at once, so the bar is higher than before:
R1. Full 2009-2026: t-statistic of the mean per-trade return (H-M: per-day return) >= 2.7
    (about a 5% false-alarm chance across all six tests together).
R2. Mean return positive in BOTH halves: 2009-03 -> 2017-12 and 2018-01 -> 2026-11.
R3. Positive in at least 60% of calendar years (counting years with >= 5 trades).
R4. Still positive with the spread doubled to $0.60.
R5. Trade-based rules: profit factor >= 1.15. H-M: annualised Sharpe >= 0.5.
R6. H-M only (the idea came from looking at 2015-2026 yearly results): it must ALSO pass on
    2009-03 -> 2014-12 alone: Sharpe >= 0.5 and at least 4 of the 6 years positive.
A pass means "survived an honest test", not "will make money". Next step after a pass: forward test on FTMO demo.

H-E Turn of month (month-end / month-start fund flows and rebalancing).
    Long at the open of the 01:00 bar of the last trading day of each month; exit at the open of the
    01:00 bar of the 4th trading day of the next month (holds the last day + first 3 days).
H-G US-data drift (big 08:30 New York data surprises take hours to be fully priced).
    Signal bar = the 15:00 server bar (08:00-09:00 New York). Trigger: its range >= 2.0 x the median range of
    the 15:00 bars of the previous 20 weekdays. Direction = sign(close - open) of the signal bar.
    Enter at the open of the 16:00 bar in that direction, exit at the open of the 23:00 bar the same day.
H-H Weekend gap fade (weekend news is priced in thin Monday-open liquidity and overshoots).
    Gap = open of the first bar of the week - close of the last bar of the previous week.
    If |gap| >= 0.30% of price: enter against the gap at the open of the 2nd bar of the week; take profit
    when price touches the previous week's close; otherwise exit at the open of the 10:00 server bar (London open).
H-J Overreaction reversal (forced or emotional selling/buying overshoots for a few days).
    Daily bars = server days. If today's close-to-close return <= -2 sigma (sigma = st.dev. of the previous
    20 daily returns) go long; if >= +2 sigma go short. Enter at the open of the next trading day's 01:00 bar,
    exit at the open of the 01:00 bar 3 trading days later. Signals during an open trade are ignored.
H-K NR7 breakout (volatility compression is followed by expansion).
    If day D's range is narrower than each of the previous 6 days, on day D+1 (from 01:00) buy a break above
    D's high or sell a break below D's low (first one hit; if both in the same hour, skip the day).
    Stop at the other side of D's range, target 2R, otherwise exit at the open of the 23:00 bar.
    Conservative fills: a stop hit inside the entry hour counts; a stop and target in the same hour = stop.
H-M Asia drift with trend filter (Asian physical buying shows up mostly in bull markets).
    Each weekday, only if yesterday's close > 200-day average of daily closes: long at the open of the 01:00
    bar, exit at the open of the 10:00 bar, 3% safety stop (same as the GoldAsiaDrift EA). Otherwise flat.
