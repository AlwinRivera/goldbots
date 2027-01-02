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
Implementation notes (fixed 2026-11-30 00:0x PHT, still before the first run):
- H-H: if the gap has already been filled by the time of entry (price at entry is already past the previous
  week's close), there is no trade.
- H-K: breakouts are judged on bid prices; long entries pay the spread on entry, short exits pay it on exit.
Round 4 RESULTS (run once, 2026-11-30 ~00:10 PHT; full output in round4_results.txt):
- H-E turn of month:        t 2.43, PF 1.53, 11/18 yrs  -> FAIL (R1)
- H-G US-data drift:        t 1.02, PF 1.15             -> FAIL
- H-H weekend gap fade:     t -0.83                     -> FAIL
- H-J overreaction reversal: t -2.75 (big days CONTINUE, they don't reverse) -> FAIL
- H-K NR7 breakout:         t 1.80, PF 1.20, 15/18 yrs  -> FAIL (R1)
- H-M Asia drift + 200d trend filter: t 3.13, Sharpe 0.76, 11/18 yrs, 2009-14 Sharpe 0.66 5/6 yrs -> PASS (all R1-R6)
Round 4 VERIFICATION (2026-11-30 ~00:20 PHT, verify_hm.py / verify_hm2.py):
- Code: an independent re-implementation of H-M matches exactly (max diff 0.0). Data time zones line up
  in all three files (US-data hour spike at 15-17 server in every period).
- BUT the trend filter is not what works: gold rises in Asian hours in BOTH trends (+0.51 bp/hour in uptrends,
  +0.48 bp/hour in downtrends; rest of day ~0 / -0.26). Unfiltered Asia drift 2009-2026: Sharpe 0.84, t 3.54,
  12/18 years. Filter made 2015-2022 worse (-3.3% vs +15.1%). SMA length doesn't matter (100-250 all ~0.76).
- Conclusion: H-M's pass is the existing Asia drift (H-B1) with an unhelpful filter. Do NOT add the filter
  (it would also switch the bot off now: close 3679.59 < 200d avg 4372.66 on 2026-11-27).
- The Asia drift itself: real-looking over 17 years but thin (about +2.6 bp/day net at 1x), flat in 2015-2022
  (Sharpe 0.28), and nearly gone at double spread (t 0.89). It stays the bot's basis; it is not a strong edge.
- Leads for future forward tests (NOT passes): big-day continuation (H-J lost in 16/18 years -> the opposite
  direction may work; post-hoc, must be pre-registered), turn of month (t 2.43), NR7 breakout (t 1.80, 15/18 yrs).

# Round 5 (written 2026-11-30 00:10 PHT, BEFORE any of the tests below were coded or run)
Purpose: the gold data is now "used". Round 4's leads were picked AFTER seeing gold results, so they can only be
confirmed on data never used for them: SILVER H1 2009-05 -> 2026-11 (same server time zone, checked: US-data
spike at 15-17h in all periods). A real gold effect with an economic reason should also show up in silver.
Silver is tested on GROSS returns (before costs) because we would trade these on gold, where costs are tiny;
silver net results (spread $0.03) are printed for information only.

Hypotheses (rules identical to Round 4, applied to silver):
S-A Asia drift: long 01:00 -> 10:00 server every weekday, 3% stop.                (gold: positive)
S-B Big-day CONTINUATION: after a daily move beyond +-2 sigma (sigma = st.dev. of previous 20 daily returns),
    trade in the SAME direction from the next day's 01:00 open to the 01:00 open 3 trading days later;
    signals during an open trade are ignored.                                      (gold: reversal lost 16/18 yrs)
S-C Turn of month: long 01:00 of the last trading day -> 01:00 of the 4th trading day of the next month. (gold: t 2.43)
S-D NR7 breakout: exactly H-K's rules.                                             (gold: t 1.80)

Pass rules on silver (ALL required):
C1. t-statistic >= 2.3 (about a 5% false-alarm chance across these 4 tests; direction fixed in advance by gold).
C2. Mean positive in both halves: 2009-05 -> 2017-12 and 2018-01 -> 2026-11.
C3. Positive in at least 60% of calendar years (years with >= 5 trades).
C4. Profit factor >= 1.10 (S-A: annualised Sharpe >= 0.4).
Also required for a candidate: the GOLD version stays positive with the gold spread doubled ($0.60).
A candidate does NOT go to real money: next step is a no-money forward test on the FTMO demo.
Round 5 RESULTS (run once, 2026-11-30 ~00:15 PHT; round5_results.txt):
- S-A Asia drift (silver gross): t 5.76, 16/18 yrs -> PASS on paper
- S-B big-day continuation:      t 0.69, 8/18 yrs  -> FAIL
- S-C turn of month:             t 1.72            -> FAIL
- S-D NR7 breakout (silver gross): t 3.27, PF 1.39, 11/18 yrs -> PASS; gold NR7 positive at 2x spread -> CANDIDATE
VERIFICATION (artifact.py / artifact2.py) - IMPORTANT, affects all earlier Asia-drift results:
- The daily reopen (01:00 server) has wide spreads, so the BID price dips and jumps back in the first minutes
  (gold M1 2023-26: bid 01:00 -> 01:05 = +3.41 bp, t 8.0). Backtests that enter at the 01:00 open "buy the dip"
  that a real order can't get. Gold hour 1 averages +2.29 bp vs 0.2-0.6 for later hours; silver +6.67 bp.
- Skipping the reopen hour (entry 02:00): GOLD Asia drift net = +0.18 bp/day, t 0.26, 9/18 yrs (vs +2.60, t 3.54
  as backtested). 2015-22: -1.12 bp/day; 2023-26: +2.35 bp/day (t 1.14). SILVER from 02:00 gross: t 1.20.
  => S-A's pass and most of the Asia drift's 17-year evidence were the reopen artifact. FAIL on verification.
- Gold M1 2023-26 by entry minute (gross to 10:00): 01:00 +9.0bp, 01:05 +5.6 (t 2.5), 01:15 +5.1, 01:30 +4.1,
  02:00 +3.3 (t 1.5). The EA enters at 01:05/01:07, which avoids the worst of it; what's left is mostly 2023-26.
- NR7 is NOT driven by the artifact: trades triggered in the 01:00 hour lose (gold -0.10R); without them gold
  NR7 net = +0.097R/trade (t 2.37), silver gross +0.147R (t 3.47). NR7 stays the only candidate.
XM odds re-check (odds_fix.py): P($7.92 -> $100) with both bots = 10.4% on the old (artifact) Asia returns,
12.1% using real 01:05 entries from 2023-26 only (bull years), 7.5% if the Asia drift is ~0 (skip-reopen 2009-26).

# Round 6 (written 2026-11-30 00:35 PHT, BEFORE any of the tests below were coded or run)
Never tested before. No entries or signals in the 00:00-01:59 server window (reopen spread artifact).
Gold costs as before ($0.30 spread; swap if held over midnight). Silver checks use gross returns.
G-1 Intraday momentum (late-session traders follow the morning's information; Gao, Han, Li & Zhou 2018):
    signal = sign of gold's move from the open of the 15:00 bar to the open of the 17:00 bar (08:00-10:00 NY,
    US data + NY open). Trade that direction from the open of the 21:00 bar to the open of the 23:00 bar
    (14:00-16:00 NY). Every weekday.
G-2 Friday weekend hedge (safe-haven buying before weekend event risk that can't be traded):
    long every Friday from the open of the 10:00 bar to the open of the 23:00 bar.
G-3 Silver leads gold (information spreads with a lag between related markets): if silver's hourly return
    (close/open - 1) is beyond +-0.5% and gold's return in the same hour, in the same direction, is less than
    half of silver's, trade gold in silver's direction from the next hour's open for 2 hours (exit at the open
    two bars later). Signals ignored while a trade is open.
Pass rules (ALL required):
P1. Gold net: t >= 2.4 for G-1 and G-2 (3 tests at once); t >= 3.0 for G-3 (it cannot be checked on silver).
P2. Gold mean positive in both halves (2009-2017, 2018-2026).  P3. >= 60% of years positive (years with >= 5 trades).
P4. Gold still positive with the spread doubled.  P5. Profit factor >= 1.10.
P6. G-1 and G-2 only: the same rule on SILVER (gross) has t >= 2.0 with the same sign and is positive in both halves.
Round 6 RESULTS (run once, 2026-11-30 ~00:40 PHT; round6_results.txt, g1_check.py):
- G-1 intraday momentum: gold net t -3.78 -> FAIL. Gross it is ZERO (+0.22 bp, t 0.47): the negative net result
  is just the spread. Silver gross shows a small reversal (+1.7 bp, t 2.09) but silver costs ~12 bp -> nothing.
- G-2 Friday weekend hedge: t 0.01 -> FAIL.
- G-3 silver leads gold: net t -4.02, gross -0.39 bp (t -0.73) -> FAIL (no lead-lag at H1).
Running tally: about 20 pre-registered ideas tested on gold; only NR7 survives as a candidate (forward test).
STRUCTURAL (ftmo_ev.py / ftmo_ev2.py): FTMO 2-Step EV per attempt scales with account size; per euro of fee
$100k/$200k (EUR 540 / 1,080) are ~2x better than $10k and stay positive if the bots lose 0.05R/trade.
1-Step looked slightly better (+$217-229 vs +$177-187 at $10k, zero edge) ONLY if its trailing max-loss
high-water mark resets after each reward - not confirmed in FTMO's docs, so 2-Step stays the choice.
COST CHECK (2026-11-30 ~00:50 PHT; cost_per_r.py, orb_wide.py, ftmo_cost.py). Assumes ZERO true edge + real spread:
- Spread cost per trade: ORB (stop at range middle, median $6.32) 0.057R; wide-stop ORB (other side of range,
  median $10.85) 0.033R; NR7 (median $25.49) 0.014R. Wide-stop ORB backtest 2023-26: net -0.002R (t -0.05).
- FTMO 2-Step $10k EV/attempt at 1.5%: ORB+NR7 (current) +$32, ~38 trading days to funded; wide ORB+NR7 +$42
  (54 days); NR7 only +$46 but ~448 trading days. Wider stops barely help (trade outcomes shrink too).
  Decision: keep the current FTMO setup. Same setup at $100k ~ +$650/attempt (fee is a smaller share).

# Round 7 (written 2026-11-30 00:45 PHT, BEFORE any test below was coded or run) - FRESH GOLD DATA
Data: XAU/USD H1 2004-06-11 -> 2009-03-13 from the public dataset github.com/FeziweMelvin/xauusd-gold-price,
never used before. Same server time zone as our data (hourly returns correlate 0.99 at zero shift, winter and
summer, 2015-2020 overlap). Costs: $0.30 spread (gold was $380-1,000 then, so this is relatively costly).
Rules are exactly the ones we trade or tested; nothing is tuned on this data:
F-1 NR7 breakout, EA version: as H-K, but entries only from 02:00 and the day is skipped if price already
    broke yesterday's range before 02:00.
F-2 Asia drift without the reopen hour: long at the open of the 02:00 bar, exit at the open of 10:00, 3% stop.
F-3 Turn of month: exactly H-E.
Confirmation rule (each, net of costs): mean > 0 with t >= 2.0, AND positive in at least 3 of the 4 full years
2005-2008. Only ~4.75 years: a FAIL does not prove there is no edge, a PASS is real evidence.
Round 7 RESULTS (run once, 2026-11-30 ~00:50 PHT; round7_results.txt) on FRESH gold 2004-06 -> 2009-03:
- F-1 NR7 (EA rules): 116 trades, net +0.17R/trade, t 1.84, positive in 6/6 years (4/4 full) -> NOT CONFIRMED
  by the t >= 2.0 rule (narrow miss), but positive again: gold 2009-26, silver 2009-26 and fresh gold 2004-09.
- F-2 Asia drift from 02:00: net -0.027%/day, 0/4 full years -> NOT CONFIRMED (gross +2.4 bp < costs).
- F-3 Turn of month: net -0.38% (2008 -29.7%) -> NOT CONFIRMED.
FTMO MIX (ftmo_mix.py): NR7 ONLY at 3% beats ORB 1.5% + NR7 1.5% under both assumptions:
  no edge: EV +$123 vs +$29, funded 27.6% vs 20.4%; NR7 +0.10R: EV +$615 vs +$70, funded 53.8% vs 22.6%;
  cost: median ~125-137 trading days to funded instead of ~40. Decision: FTMO = NR7 only at 3%.

# Round 8 (written 2026-11-30 00:52 PHT, BEFORE any test below was coded or run) - more trades for the NR7 idea
Idea: if NR7 works because quiet days are followed by expansion, related "quiet day" setups should work too,
which would give the FTMO bot more trades. Only the EXTRA days (not already NR7 days) are tested.
Trade rules = the NR7 EA exactly (entries from 02:00, skip if broken before 02:00, buy above / sell below
yesterday's range, stop at the other side, 2R target, exit 23:00, conservative fills, $0.30 spread).
Data: gold 2004-06 -> 2026-11 (fresh 2004-09 file + our 2009-26 data), silver 2009-26 gross.
K-1 NR4-not-NR7: yesterday's range narrower than each of the 3 days before it, but not an NR7 day.
K-2 Inside-day-not-NR7: yesterday's high < the day before's high AND low > the day before's low, not NR7.
K-0 (diagnostic only, cannot pass): every day (no quiet-day filter) - shows whether the filter matters.
Pass (K-1, K-2): gold net t >= 2.4; mean positive in 2004-2014 and 2015-2026; >= 60% of years positive;
positive at 2x spread; PF >= 1.10; AND silver gross t >= 2.0 with the same sign.
Round 8 RESULTS (run once, 2026-11-30 ~00:55 PHT; round8_results.txt):
- K-1 NR4-not-NR7: gold t 0.43, 2nd half negative -> FAIL.  K-2 inside-day-not-NR7: gold t 2.09, silver t 0.68 -> FAIL.
- K-0 EVERY DAY (declared diagnostic-only, so by the rules it cannot "pass"): gold 2004-26 net +0.047R/trade,
  t 4.16, PF 1.20, 19/23 yrs, 2x spread +0.022R; silver gross +0.053R, t 4.19. ~14 trades/month.
- (ref) NR7 with EA rules on all gold 2004-26: +0.114R, t 3.02, 20/23 yrs; silver +0.146R, t 3.43.
VERIFICATION of K-0 (k0_check.py): longs +0.053R (t 3.53) AND shorts +0.040R (t 2.39) in gold; silver longs
+0.062R (t 3.49), shorts +0.043R (t 2.42); gold down years 2013 +17.4R, 2014 +16.5R, 2015 +11.6R (2018 -13.3R);
corr(yearly result, gold's yearly move) = -0.00 -> NOT a disguised bet on gold rising. Non-NR7 days alone:
+0.033R, t 2.97 (gold) / 2.69 (silver). Median stop $16.70 -> spread costs only 0.022R/trade.
=> K-0 ("daily breakout") promoted to the main CANDIDATE, with the caveat that it was found as a diagnostic.
FTMO (ftmo_k0.py, whole historical days sampled): every day 1.5% + NR7 days 3% gives EV +$310 (half edge) /
+$842 (measured edge) per $10k attempt, funded 38-60%, ~113 trading days median; best or near-best except in the
no-edge case (NR7-only 3% +$78 vs +$42). Decision: FTMO bot = daily breakout, 1.5% / 3% on NR7 days.

# Round 9 (written 2026-12-05 ~10:20 PHT, BEFORE any test below was coded or run) - exit rules for the daily breakout
Background: Dec 3 MAE study of K-0 trades: 11% stopped, 3% hit 2R, 86% exit at 23:00; price returned to entry after
a stop only 12% of the time (no stop hunting). So the exit TIME (and the rarely-hit 2R target) decide most results.
Baseline X-0 = current EA: entry from 02:00 server on a break of yesterday's high/low (skip if broken before 02:00),
stop at the other side, 2R target, exit 23:00. Same data, fills and $0.30 spread as Round 8.
Variants (each changes ONE thing):
X-1 exit 16:00 server.  X-2 exit 20:00 server.
X-3 no target (stop or 23:00 only).  X-4 3R target.
X-5 hold one more day: exit at 22:00 server the NEXT day (stop unchanged), minus $0.25/oz overnight swap.
Switch rule (a variant replaces X-0 only if ALL hold): paired per-trade difference vs X-0 in gold 2004-26
has t >= 2.5 (stricter than 2.0 because 5 variants are tried); the mean difference is positive in BOTH 2004-2014
and 2015-2026; and silver 2009-26 gross shows the same sign. If several pass, pick the largest gold t.
Otherwise the EA stays as it is. Run ONCE; results appended below unchanged.
Round 9 RESULTS (run once, 2026-12-05 ~10:30 PHT; round9_results.txt). X-0 reproduces Round 8 (+0.047R, t 4.16).
Paired difference vs X-0 in gold: X-1 16:00 t -0.87; X-2 20:00 t -0.65; X-3 no target t +1.15; X-4 3R t +0.27;
X-5 next-day hold t +0.71 (and negative in silver). NONE reaches t 2.5 -> no change. The EA keeps the 2R target and
23:00 exit. (Later exits/no target are not worse, and earlier exits are not better; the edge is in the entry.)

# Checks 2026-12-05 afternoon (not pre-registered; decision support only)
SPEED (speed.py, FTMO $10k 2-Step sim, whole gold days): median trading days to funded / pass rate (half edge, measured):
1.5%/3% 118d 39%/60%; 2%/4% 67d 35%/53%; 3%/3% 58d 37%/52%; 3%/5% 31d 19%/25%.
-> Challenge phase uses 2% (NR7 days 4%); funded account goes back to 1.5%/3%.
SILVER NET (silver_net.py): the silver breakout result was GROSS. Median silver stop is only $0.47, so a 2c spread costs
0.042R: net +0.003R (t 0.22) at 2c, -0.022R at 3c, and negative since 2015. Same-day correlation with gold 0.49
(85% same direction). -> Silver NOT added: the edge does not survive realistic costs.

# Round 10 / LOOP 1 (written 2026-12-07 00:25 PHT, BEFORE any test below was coded or run)
Context: ~30 gold ideas tested so far; only the daily breakout (K-0) holds up. More ideas = more chances of a fluke,
so the bar is RAISED for every loop round from here: gold 2004-26 net t >= 3.0, mean positive in BOTH 2004-14 and
2015-26, still positive at 2x costs, and >= 60% of years positive. Filters of K-0 must also beat K-0 per trade with a
paired t >= 2.5. Data, fills, $0.30 spread, conservative same-bar (stop first) as Round 8.
L1-A Weekly breakout: from Monday 02:00 server, buy a break of LAST WEEK's high / sell a break of last week's low
     (first break only), stop at the other side of last week's range, no target, exit Friday 22:00; swap charged.
L1-B Donchian 20: daily close above the prior 20-day high -> buy next day's 02:00 open (below 20-day low -> sell);
     stop 2x ATR(20); exit at the 02:00 open after a close through the 10-day opposite channel or after 20 days.
L1-C K-0 trend filter: take K-0 trades only in the direction of the 50-day moving average (close vs MA at yesterday).
L1-D Failed-breakout reversal: on a K-0 day whose trade is STOPPED before 20:00, open the opposite trade at the stop
     price, stop = the stop distance, target 2R, exit 23:00 (an extra trade, judged on its own).
Loop 1 RESULTS (run once, 2026-12-07 ~00:40 PHT; loop1_results.txt). K-0 reproduces (+0.048R, t 4.23).
- L1-A weekly breakout: +0.060R, t 2.52, both halves +, 70% yrs, 2x cost +0.051 -> FAIL (t < 3.0). NEAR MISS: same
  "break of the prior range" idea one timeframe up; watch it, do not trade it.
- L1-B Donchian 20: +0.077R, t 0.85, 228 trades -> FAIL.   L1-D failed-breakout reversal: t 2.36, 2015-26 +0.006 -> FAIL.
- L1-C 50d trend filter on K-0: kept +0.063R vs dropped +0.030R, Welch t 1.48 -> FAIL (no change to the EA).

# LOOP 2 (written 2026-12-07 00:42 PHT, BEFORE coding/running). Same raised bar as Loop 1.
L2-A London breakout of the Asian range: range = 02:00-06:59 server; from 07:00 buy a break above / sell below
     (first break only, skip if broken before 07:00... n/a), stop other side of the range, 2R target, exit 20:00.
L2-B K-0 with close confirmation: enter only at the OPEN of the hour after an H1 bar CLOSES beyond yesterday's
     high/low (instead of the touch); rest as K-0. Judged as a replacement: paired per-day t >= 2.5 vs K-0.
L2-C Monthly breakout: from the 2nd trading day 02:00, break of LAST MONTH's high/low, stop other side, no target,
     exit last trading day 22:00; swap charged.
L2-D K-0 + L1-A together (portfolio diagnostic, cannot pass): monthly sum correlation and combined t.
Loop 2 RESULTS (run once, 2026-12-07 ~00:50 PHT; loop2_results.txt):
- L2-A London break of Asian range: +0.005R, t 0.29 -> FAIL.   L2-C monthly breakout: t 0.15 -> FAIL.
- L2-B close confirmation: WORSE than K-0 by -0.035R/day (t -5.87) -> FAIL. Useful: entering on the touch matters.
- L2-D (diagnostic) K-0 + weekly breakout: monthly corr 0.10, combined t 5.02 vs K-0 alone 4.51.

# LOOP 3 (written 2026-12-07 00:52 PHT, BEFORE coding/running). Same raised bar.
L3-A K-0 with a tighter stop at the MIDDLE of yesterday's range (2R target, 23:00 exit). Replacement: paired t >= 2.5.
L3-B Two-day breakout: levels = high/low of the last TWO days; otherwise K-0 rules. Judged on its own.
L3-C K-0 only when ATR(20) is above its 250-day median (high-volatility regime). Filter: kept vs dropped Welch t >= 2.5.
Loop 3 RESULTS (run once, 2026-12-07 ~01:00 PHT; loop3_results.txt):
- L3-A mid-range stop: +0.069R (t 3.89) but paired vs K-0 only +0.022R/day, t 2.02 -> not a replacement (FAIL).
- L3-B two-day breakout: +0.032R, t 3.77, both halves + -> passes the bar on its own, BUT it is mostly the same trades
  as K-0 and weaker per trade, so it adds nothing to the bot. Not adopted.
- L3-C high-vol regime filter: kept +0.040R vs dropped +0.054R (t -0.64) -> FAIL.
SUMMARY after 3 loops (10 more ideas): nothing new beats or adds to the daily breakout. Every variant that works is the
same thing ("price breaks a recent range, enter on the touch"); confirmations, filters, other sessions, reversals and
longer channels all fail. Decision: keep the EA unchanged; collect live trades. Weekly breakout = only watch-list item.

# LOOP 4 - BNF mean reversion on gold (written 2026-12-07 21:45 PHT, BEFORE coding/running). Same raised bar
(gold 2004-26 net t >= 3.0, positive in 2004-14 AND 2015-26, >= 60% of years +, positive at 2x costs).
Idea from Takashi Kotegawa (BNF): buy what is stretched far below its 25-day average, sell the bounce.
B-1 (both directions, volatility-scaled): yesterday's close < MA25 - 2*ATR20 -> buy at today's 02:00 open
    (close > MA25 + 2*ATR20 -> sell). Stop 3*ATR20 from entry (R = 3*ATR20). Exit at the next 02:00 open after a daily
    close back through MA25, or after 10 trading days. One position at a time. Swap charged.
B-2 (BNF's own style, long only, percent): close <= 5% below MA25 -> buy at next 02:00 open; same stop/exits.
Diagnostic only: monthly correlation of B-1 with the daily breakout (K-0).
Loop 4 RESULTS (run once, 2026-12-07 ~21:50 PHT; loop4_results.txt):
- B-1 MA25 +-2 ATR both ways: -0.076R, t -1.79, negative in both halves -> FAIL. Shorts (fading rallies) -0.149R lose;
  longs +0.063R (n 108) is a post-hoc split and partly just gold's long-run rise -> not a finding.
- B-2 BNF-style 5% below MA25, long only: +0.071R, t 0.62, only 37 trades -> FAIL.
Mean reversion does not work on gold the way it did for BNF in Japanese stocks; gold rewards breakouts, not fades.

# LOOP 5 - fast-growth variants of the daily breakout (written 2026-12-07 21:52 PHT, BEFORE coding/running).
Goal asked for: faster account growth. Only variants of the one proven edge (K-0); same raised bar for the total.
G-1 Pyramid: K-0 trade; when it reaches +1R, add a second equal unit at that price and move BOTH stops to the
    original entry; 3R target for both from the original entry; 23:00 exit. Result per day in original-R units.
G-2 Big target: K-0 with a 5R target (instead of 2R).
G-3 Multi-day hold with breakeven: K-0; if at 23:00 the trade is above +1R, keep it with stop at entry until 22:00
    the next day (swap $0.25/oz); otherwise exit at 23:00 as usual.
A variant counts as FASTER only if its paired per-day difference vs K-0 has t >= 2.5 AND its worst 20-trade
drawdown (in R) is no more than 1.5x K-0's.
Loop 5 RESULTS (run once, 2026-12-07 ~22:00 PHT; loop5_results.txt). K-0 in this code: +0.045R, t 4.00.
- G-1 pyramid at +1R: +0.057R/trade; paired vs K-0 +0.011R/day, t 1.82 -> not proven faster (closest; watch list).
- G-2 5R target: paired t 1.26 -> no.   G-3 hold winners overnight: paired t 0.67 -> no.
All three are as profitable as K-0 but none is provably faster. EA unchanged.

# LOOP 6 - ICT setups on gold (written 2026-12-07 22:03 PHT, BEFORE coding/running). Same raised bar.
Server time ~ New York + 7h (both observe DST; a few weeks a year are off by 1h - accepted). H1 data only.
I-1 Silver Bullet (H1 version): at the 17:00 server bar (10:00 NY), if the last three closed H1 bars (14:00-16:00)
    form a bullish fair value gap (high of the 14:00 bar < low of the 16:00 bar) buy at the 17:00 open; bearish gap
    (low of 14:00 > high of 16:00) -> sell. Stop beyond the 14:00 bar's low (buy) / high (sell). 2R target, exit 23:00.
I-2 Judas swing: London range = 09:00-13:59 server. If between 14:00-16:59 price trades ABOVE the London high and
    the 16:00 bar closes back below it -> sell at the 17:00 open, stop at the highest high since 14:00, 2R target,
    exit 23:00. Mirror for a sweep of the London low -> buy. If both sides were swept, skip the day.
Loop 6 RESULTS (run once, 2026-12-07 ~22:08 PHT; loop6_results.txt):
- I-1 Silver Bullet (H1 FVG at 10:00 NY): -0.013R, t -0.61, negative in both halves -> FAIL.
- I-2 Judas swing (NY sweep of the London range, then reverse): -0.020R, t -0.69, negative in both halves -> FAIL.
Caveat: ICT setups are usually traded on M1-M5 charts with discretion; this is the closest rule-based H1 version.

# LOOP 7 - a breakout XM can afford (written 2026-12-07 22:10 PHT, BEFORE coding/running). Same raised bar.
Problem: XM min lot 0.10 oz; a full-range stop (~$110-140) costs $11-14, more than the $9 account.
T-1 Daily breakout entry (K-0 rules) with a TIGHT stop = 10% of yesterday's range from entry, no target, exit 23:00.
T-2 Same with stop = 20% of yesterday's range.
Results in units of the tight stop. Also report the median stop in $ over 2025-26 (XM loss at 0.10 lot = stop/10).
Loop 7 RESULTS (run once, 2026-12-07 ~22:13 PHT; loop7_results.txt):
- T-1 stop 10% of range: stopped 96%, -1.02R/trade -> FAIL.  T-2 stop 20%: stopped 83%, -0.53R/trade -> FAIL.
Caveat: H1 bars make a stop hit inside the entry bar look certain (pessimistic for tight stops), but the gap is far
too large to be that alone. The breakout needs room (the full range) to work, so it cannot be shrunk to fit XM's $9.

# LOOP 8 - fair value gap retest (written 2026-12-07 22:14 PHT, BEFORE coding/running). Same raised bar.
F-1 Any hour. Bullish FVG on H1 = high of bar t-2 < low of bar t (gap between them). Wait up to 6 bars for price to
    come back into the gap; buy (limit) at the gap top (= low of bar t); stop at the gap bottom (= high of bar t-2);
    2R target; exit at the open 12 bars after entry. Mirror for bearish gaps. Only gaps >= $1 wide; one trade at a time.
    Same-bar fill and stop -> counted as a loss (conservative). Results in R.
Loop 8 RESULTS (run once, 2026-12-07 ~22:17 PHT): F-1 FVG retest: 4,749 trades, -0.153R, t -7.99, 35% wins,
positive in only 4% of years -> clear FAIL (H1 same-bar rule is pessimistic, but not by this much).

# LOOP 9 - US jobs report (NFP) days and the daily breakout (written 2026-12-07 22:32 PHT, BEFORE running).
NFP day = the first Friday of each month (approximation: a few months used the 2nd Friday; accepted noise).
N-1 K-0 trades on NFP Fridays vs all other K-0 trades: Welch t on the difference. If NFP days are WORSE with t <= -2.5
    -> skip NFP days in the EA. If BETTER with t >= 2.5 -> keep (and note it). Otherwise no change.
N-2 (diagnostic) the day AFTER... n/a (Monday). Instead: other Fridays vs non-Fridays, to separate an NFP effect
    from a plain Friday effect.
Loop 9 RESULTS (run once, 2026-12-07 ~22:35 PHT): NFP Fridays +0.031R (n 152) vs other days +0.049R, t -0.26
(halves -0.029 / +0.062) -> no effect, no change. Other Fridays vs Mon-Thu t +0.45 -> no day-of-week effect.

## Scalping check (Dec 17 2026, M1 2023-01 to 2026-11, cost $0.35/trade)
- Session-open breakouts (10:00 / 15:30 / 16:30 server; 5/15/30-min range; 1-3R; 60/180-min hold; stop at range middle): 54 variants, 53 negative, best t 0.39. Includes the XM GoldORB setup (15:30, 30m) -> negative.
- Fades of the same breakouts: 108 variants, all negative (best t -0.46).
- M5 EMA20/50 pullback: 36 variants, all negative (best t -4.3).
- Verdict: no scalp passes; spread/slippage dominates on M1-M5. Nothing deployed.

## Moonshot / pyramid sweep (Dec 17 2026, user request "pyramid to thousands"), XM 1:1000, spread $0.30, start $6.58
- Tonight-style NY ORB pyramid (trail 1 stop, close 01:00 PHT): bust 71%, >=$100 0.2%, never $1000 (best $113).
- + stop-and-reverse: bust 77%, best $146, never $1000.
- 162-variant sweep (entry NY/London/daily breakout x step x trail x add size x hold 0/1/5 days):
  best P(>=$1000) ~0.2-0.27% per attempt (about 1 in 400), best single outcome $4,119.
  Top: daily breakout, add every 1 stop, trail 1.5 stops, full adds, hold <=5 days: P>=$1000 0.27%, P>=$100 1.6%, avg end $7.35 (start 6.58).
  Caveat: picked from 162 variants, each top hit rests on 1 lucky trend; theoretical cap for ~zero edge = 6.58/1000 = 0.66%.
- Sweep 2 (entries daily/London/NY/weekly x trend filter MA20/50 x trail x add size 0.5/0.25 x hold 2/5/10d), scored on min over halves of P(>=$100):
  best: WEEKLY breakout pyramid, with 50d trend filter, trail 1.5, half adds, hold 5d: P>=$100 ~2% in both halves, bust 19%, avg end $12.25 from $6.58 (n=99 - small; weekly breakout was a t 2.52 near-miss).
  NY ORB + 20d filter: P>=$100 1.38% (vs 1.08% unfiltered), bust 39%. No variant beats ~0.2% for $1000.

## Ichimoku check (Dec 17 2026; gold H1 2009-2026 -> H4/D1; 9/26/52; stop = Kijun at entry; cost $0.50)
- H4 Kumo breakout: +0.05R t 0.58 / -0.01R. H4 TK cross (above/below cloud + Chikou): +0.16..0.21R, t 1.3.
- D1 Kumo breakout: +0.21..0.24R t 0.8, first half negative.
- D1 TK cross + cloud + Chikou: n 61-65 (~3.5/yr), +1.13..1.16R, t 2.0-2.1, both halves positive, 50-61% years +, holds at 2x cost.
  NEAR MISS (t<3). Fits pyramiding (big trend trades) but rare. Not deployed.

## Weekly "fun money" sim (Dec 17 2026): fresh $5 each Monday, result at Friday close, 191 weeks 2023-26
- Nightly NY pyramid re-entering after each stop-out (= current GoldORBPyramid behaviour): bust 84%, avg $0.44, best $19. BAD - chaining all-in shots compounds the bust rate.
- ONE NY pyramid shot per week, held to Friday: bust 39%, >=$20 3.1%, >=$100 0.5%, avg $4.21.
- Weekly-breakout pyramid (no trend filter, trail 1.5, half adds): bust 13%, >=$20 3.1%, >=$50 0.5%, >=$100 0.5%, avg $6.56 (+31%), best $177. BEST.
- Same with 50d filter: bust 5%, avg $5.82, >=$20 2.1%.

## FTMO 1-Step vs 2-Step (Dec 17 2026; simplified sim on K-0 gold trades 2004-26, rolling starts; ignores double fills/best-day/spread)
- 1-Step (10% target, 3% daily, 10% trailing EOD max loss, 90% split; $10k EUR79): 1.5%/2.5% NR7 -> pass 64%, ~38 trades (~2.7 mo); 2.0/2.8 -> 60%, ~2.0 mo; 1.0/2.0 -> 72%, ~4.7 mo.
- 2-Step ($10k EUR89, 80% split): 2/4 -> 55%, ~3.2 mo; 1.5/3 -> 61%, ~4.8 mo.
- Note: pending double-fill must stay under 3% daily on 1-Step -> cap each side ~1.4% or use market orders.

## Round 10 (pre-registered Dec 20 2026, BEFORE running): filters on the K-0 daily breakout
Data: K-0 gold trades (research/k0_gold_trades.csv, 2004-26) joined to daily OHLC built from H1 2009-2026 (filters need history -> 2009+ only).
Each filter keeps a subset of trades; tested on its own, no combining, no parameter search beyond the values listed:
 F1 Ichimoku agrees: breakout direction same side as D1 cloud (close vs cloud top/bottom, 9/26/52)
 F2 Ichimoku TK agrees: Tenkan>Kijun for longs / < for shorts
 F3 Inside day yesterday (yesterday's high<prior high and low>prior low)
 F4 NR4 (yesterday narrowest of last 4)
 F5 Low volatility regime: 20d ATR below its 100d median
 F6 High volatility regime: 20d ATR above its 100d median
 F7 Breakout with 5-day momentum (close vs close 5 days ago agrees)
 F8 Breakout against 5-day momentum
 F9 Monday/Tuesday only;  F10 Thursday/Friday only
PASS (same bar as Loops): filtered set t >= 3.0 AND avgR >= 1.5x unfiltered avgR on the same dates, both halves positive, >= 60% of years positive, positive at 2x cost (-0.03R). 10 filters tested -> expect ~0-1 false passes; a pass is forward-tested on the FTMO trial before money.
Round 10 RESULTS (2010-26, base n=2913 avgR +0.039 t 3.10): NO filter passes (bar 1.5x = +0.059).
 Closest: F5 low vol +0.057 t3.27; F7 with 5d momentum +0.055 t3.30; F1 cloud agrees +0.057 t3.02 (all ~1.45x, both halves +).
 Weak side: F6 high vol +0.015 t0.85; F8 against momentum +0.019 t0.96. Others (inside day, NR4, weekdays) below.
 Reading: consistent tilt (calm regimes + momentum help) but not strong enough to skip days. Not deployed as a filter.

## Round 11 (pre-registered Dec 20 2026, BEFORE running): RISK TILT instead of filter
 Rule T: risk x1.5 when (low vol AND with 5d momentum), x0.5 when (high vol AND against momentum), x1 otherwise (NR7 multiplier kept).
 Judge on what we care about, vs the same sims without tilt, 2010-26 rolling starts:
  (a) FTMO 1-Step pass rate & median time at 1.5%/2.5% base (daily cap 3% respected: tilted risk capped at 2.8%)
  (b) per-trade R-weighted return (sum risk*R) / sum risk, t-stat
 ADOPT only if (a) pass rate not lower AND time-to-pass shorter, in BOTH halves (2010-17, 2018-26).
Round 11 RESULTS: FTMO 1-Step sim pass/median trades — 2010-17 plain 63%/40 vs TILT 71%/36; 2018-26 plain 60%/52 vs TILT 56%/48; ALL 61%/45 vs 64%/40.
 Risk-weighted R per unit risk: plain 0.0448 (t 3.14) vs tilt 0.0503 (t 3.49).
 Verdict: FAILS the pre-registered rule (pass rate LOWER in 2018-26). Not adopted.

## Round 12 (pre-registered Dec 20 2026, BEFORE running): time-series momentum (TSMOM, as used by CTAs / Moskowitz-Ooi-Pedersen, Hurst-Ooi-Pedersen)
 A) Direction filter on K-0 breakout (2010-26): keep trades whose direction agrees with sign of gold's past return over L = 1m (21d), 3m (63d), 12m (252d). 3 tests.
    PASS: same bar as Round 10 (t>=3, >=1.5x unfiltered avgR, both halves +, >=60% yrs +, + at 2x cost).
 B) Standalone TSMOM on gold daily 2010-26: position = sign(L-day return), rebalanced monthly, sized to constant risk (ATR20); cost $0.50 per change.
    Report Sharpe and t for L = 1m/3m/12m. PASS: t>=3 both halves positive. (Not FTMO-friendly by itself - long holds - so informational.)
Round 12 RESULTS:
 A) 12-month momentum filter PASSES: n=1531, avgR +0.060 (1.54x), t 3.35, halves +0.060/+0.059, 82% yrs +. Counter-trend side +0.016 (t 0.89).
    3m: +0.053 t2.97 (miss); 1m: +0.040 (no). Caveat: ~16 filters tried across R10-12.
 B) Standalone monthly TSMOM: 12m Sharpe 0.39 t1.61; 3m 0.24; 1m 0.14 -> fails.
 FTMO 1-Step sim (2.0/2.8%): filter keeps pass rate (60% vs 59%) but needs ~half the trades -> SLOWER (~3.4 vs 2.3 months median).
 Decision: real but trades speed for quality. Forward-test as a SHADOW signal (log only) on the next FTMO trial; not switched on yet.

## Round 13 (pre-registered Dec 21 2026, BEFORE running): K-0 daily breakout on other FTMO markets
 Data: FTMO's own H4 history (EURUSD, GBPUSD, USDJPY, USDCHF; ~2014-2026), server time. Indices not available yet.
 Method (H4 approximation of K-0): yesterday's high/low; skip day if the 00-04 bar already breaks either side; from 04:00 the first H4 bar touching a side = entry at that level; stop = other side; target 2R; exit at day's last bar close; a bar touching stop and target = stop (conservative). Cost 1.0 pip round trip.
 Sanity check first: same H4 code on gold (H4 built from our H1/M1 data) must show a positive edge similar in sign to K-0.
 Market counts as ADD-ON if: t >= 2.0, both halves positive, positive at 2x cost. Portfolio check: gold+add-ons equal-risk, combined t and trades/year.
Round 13 RESULTS (H4 approximation; sanity: gold H4-approx +0.017R t1.04 vs true K-0 +0.039R -> method UNDER-states edge ~2x):
 EURUSD +0.005 t0.32 (no) | GBPUSD +0.010 t0.64 (no) | USDCHF -0.010 (no)
 USDJPY n1373 2009-26 +0.043R t2.50, halves +0.012/+0.074, 67% yrs +, +0.028 at 2x cost -> ADD-ON (meets pre-registered bar).
 Portfolio gold(K-0)+USDJPY: same-day corr 0.08; per-day t 3.89 vs gold-only 3.10; trades/yr 173+81.
 FTMO 1-Step sim (3% daily cap): gold 2% alone pass 63%/56% (2010-17/2018-26), ~1.8/2.5 mo; +JPY at 1.4% each 61%/68% but slower (2.2/3.7 mo); at 1.5% each pass drops (54%/44%, double-loss days hit 3%).
 Decision: USDJPY = genuine diversifier (quality up), NOT a 1-Step speed-up. Forward-test on the current 2-STEP trial (5% daily) as a second chart, separate magic.

## XM USDJPY bold (Dec 22 2026): GoldBoldBreakout attached to XM USDJPY Daily, magic 660034 (heartbeat/summary off).
 XM specs logged: ContractSize 100000, MinLot 0.01, LotStep 0.10 -> only 0.01 lot (~$0.062/pip) until ~0.1 lot affordable (~$60+ equity); so between $5-60 it trades fixed 0.01 (~$4-8 risk), less bold than the sim (sim: P($100) 15%/39%/64% by wk 8/12/17 with exact sizing - live will be lower).
 First day: skip (price broke range before 02:00).

## Round 14 (pre-registered Dec 22 2026, BEFORE running): K-0 breakout on more pairs (MetaQuotes history via XM History Center, H4)
 Pairs: AUDUSD, EURJPY (+ USDCAD, NZDUSD, GBPJPY if downloaded). Same H4 method and ADD-ON bar as Round 13 (t>=2.0, both halves +, + at 2x cost); restrict to 2009-2026 to match Round 13.
Round 14 partial: AUDUSD -0.003R t-0.20 (no). EURJPY n2159 +0.042R t3.34 halves +0.033/+0.051 72% yrs+, +0.032 at 2x cost -> PASS (full bar).
Round 14b (pre-registered now, BEFORE testing): hypothesis "JPY crosses carry the breakout edge": test AUDJPY, CADJPY, CHFJPY with the same method/bar. Report all, including failures.
Round 14/14b RESULTS (2009-26, H4 method): AUDUSD -0.003 (no) | EURJPY +0.042 t3.34 PASS | GBPJPY +0.026 t2.04 add-on | AUDJPY +0.022 t1.67 (no) | CADJPY +0.019 t1.51 (no) | CHFJPY +0.009 t0.72 (no).
 With USDJPY (+0.043 t2.50): yen majors/crosses with EUR/GBP/USD carry it; commodity-yen crosses weaker. 9 pairs tested -> GBPJPY borderline.
 DEPLOYED on XM (Ultra Low Micro, m# symbols: contract 1000, min 0.10 lot, step 0.01, lev 1:1000, swap 0): GoldBoldBreakout on USDJPYm# (660034), EURJPYm# (660035), GBPJPYm# (660036), heartbeat/summary off. One trade at a time across XM bots (OtherBotTradeOpen guard).
 Plain USDJPY chart removed (standard symbol, contract 100000, wrong for this account).

## XM sizing change (Dec 22 2026, user: "no more all-in, fastest but right way")
 grow.py (yen trades 2010-26, one at a time, $5/wk, min-lot floor): P($100) by wk 12/17/20 -> 2%: 0/8/83%; 5%: 0/26/71%; 10%: 6/38/65%; 20%: 19/46/61%. Deposits alone: $100 at wk 19.
 Chosen 5%. Chart inputs on all 4 GoldBoldBreakout charts (GOLDm# 660033, USDJPYm# 660034, EURJPYm# 660035, GBPJPYm# 660036): BoldUntil=2026.01.01 (bold off), SteadyRiskPct=5, MaxRiskPercent=20 (min-lot floor allowed up to 20%). Weekly pyramid removed. Tonight's all-in GBPJPY pendings cancelled by hand.
 NOTE: code defaults are still bold -> after any recompile that changes inputs, re-set these chart inputs.

## Round 15 (pre-registered Dec 22 2026, BEFORE running): BNF / Kotegawa deviation-rate bounce on our 4 markets
 Daily bars 2010-2026 (gold from our H1/M1; USDJPY/EURJPY/GBPJPY from FTMO/MetaQuotes H4). Deviation = (close - SMA25)/SMA25, z-scored by its own 250-day stdev.
 Long when z <= -2 (panic below average), short when z >= +2 (mirror). Enter next day's open; exit when close crosses back to SMA25 or after 5 days; stop 2 x ATR20. R = pnl / (2 x ATR20). Cost: gold $0.50, FX 1 pip.
 Variants: long-only and both sides (2 variants x 4 markets). PASS: t>=3 (pooled across markets) AND both halves positive AND positive at 2x cost.
Round 15 RESULTS: FAIL. Pooled both sides n323 -0.036R t-0.78; pooled long-only n144 +0.073R t1.08 (halves +0.091/+0.056). Per market: gold long-only +0.177 t1.33 (n30), others ~0 or negative. Not deployed.

## Round 16 — FX scalping on M5 (Dec 22 2026, written BEFORE running)
User asked to try scalping on other pairs. Data: XM M5 history 2012-01-01..2026-12-21,
EURJPY GBPJPY AUDUSD AUDJPY CADJPY CHFJPY (server time, GMT+2/+3).
Costs (XM Ultra Low round-trip spread, pips): EURJPY 1.8, GBPJPY 2.6, AUDUSD 1.2, AUDJPY 1.6, CADJPY 2.0, CHFJPY 2.6.
Families (22 variants per pair, 132 total):
 A. Opening-range breakout: session open 02:00 (Tokyo), 10:00 (London), 16:30 (NY) server;
    range 15/30 min; stop at range middle; target 1R/2R; max hold 120 min.            (12)
 B. Opening-range fade: same sessions/ranges; enter against the first break; stop 1x range; target 1R; hold 120. (6)
 C. M5 EMA20/50 trend pullback (as scalp/ema.py): tp 1R/2R, hold 60/180 min, 10:00-22:00 server, swing 3. (4)
PASS (per variant): avg R after cost > 0 with t >= 3; both halves (2012-18, 2019-26) positive; positive at 2x cost.
With 132 tests, t>=3 expects ~0.2 false passes. Anything that passes gets a separate forward check before money.
Round 16 RESULT: FAIL. 0 of 132 variants positive after XM spreads (best GBPJPY London ORB 30m 2R: +0.130R before cost, -0.092R after, t -4.2).
57/132 positive before costs; spread on M5-sized stops costs 0.1-0.5R per trade. Scalping FX on M5 is closed.

## Round 17 — ICT Silver Bullet on M1/M5 (Dec 23 2026, written BEFORE running)
Follow-up to Loop 6 (H1 version failed); ICT is traded on M1-M5, so test it there.
Data: gold M1 2023-01..2026-11 (scalp/m1.npz, cost $0.35); XM M5 2012..2026 for EURJPY GBPJPY AUDUSD AUDJPY CADJPY CHFJPY (Round 16 costs).
Server time = New York + 7h. Silver Bullet window 17:00-18:00 server (10-11 NY).
Rules: first fair value gap whose 3 bars all lie inside the window (bullish: low[i] > high[i-2]; bearish: high[i] < low[i-2]).
 Entry = limit order at the gap: TOP (edge nearest price: low[i] for bull) or MID; must fill before 18:00 server.
 Stop = beyond bars i-2..i-1 extreme (min low for bull / max high for bear). Skip if stop distance < spread.
 Target 2R or 3R; exit 19:00 server (noon NY) otherwise. Same-bar stop-first; on the fill bar only the stop is checked.
 BIAS variant: London range = 10:00-16:29 server; if 16:30..FVG bar swept ONLY the London high -> bear gaps only;
 ONLY the low -> bull gaps only; else no trade. NONE variant: take any gap.
Variants: entry {top,mid} x target {2R,3R} x bias {none,sweep} = 8 per market, 56 total.
PASS: same as Round 16 (t>=3 after cost, both halves +, + at 2x cost). Halves: gold 2023-24 / 2025-26; FX 2012-18 / 2019-26.
Round 17 RESULT: FAIL. 0/56 positive after cost (all t <= -2.67). Before cost: gold negative in every variant (-0.05 to -0.18R);
FX ~0 without bias, small + with the sweep bias on JPY crosses (best CHFJPY +0.125R zero-cost) but -0.14 to -0.46R after spread.
Together with Loop 6 (H1 Silver Bullet, Judas swing) and the sweep tests: ICT setups show no edge on our markets.

## Round 18 — ICT ideas on the DAILY chart, gold 2004-2026 (Dec 23 2026, written BEFORE running)
Why: Rounds 17/Loop 6 failed intraday mostly on spread; daily moves dwarf the $0.30 spread. Daily OHLC only, $0.30 cost + $0.30 slippage per trade
(entries at next day's open, so no intrabar guessing except stop-first if stop and target hit the same day). Swap ignored (noted).
 D-1 Turtle soup (daily liquidity sweep): day i makes a new 20-day high but closes back below the prior 20-day high -> sell at day i+1 open,
     stop = day i high, target 2R, max hold 5 days (exit at close). Mirror for lows -> buy.
 D-2 Daily FVG retrace: bullish FVG (low[i] > high[i-2]) -> buy limit at low[i] valid days i+1..i+5; stop = low[i-2]; target 2R; max hold 10 days.
     Mirror bearish (high[i] < low[i-2]): sell limit at high[i], stop high[i-2].
 D-3 Premium/discount filter on our K-0 breakout (k0_gold_trades.csv): keep longs only if yesterday's close is in the lower half
     (discount) of the prior 20-day range, shorts only in the upper half (premium).
PASS: D-1/D-2 full bar (t>=3, both halves 2004-14/2015-26 +, >=60% years +, + at 2x cost). D-3 filter bar: >=1.5x unfiltered avg R, t>=3, both halves +.
Round 18 RESULTS (a sign bug in D-1's risk dropped all sells on the first run (n=5); fixed, rules unchanged):
 D-1 turtle soup n397 -0.063R t-0.94 -> FAIL.
 D-2 daily FVG retrace n785 +0.065R t1.46, halves +0.035/+0.095, 65% yrs+, +0.032 at 2x -> FAIL (t short of 3). Watch-list only.
 D-3 premium/discount filter on K-0: kept n1657 +0.020 vs base +0.047 -> FAIL (excluded trades did better, +0.069: post-hoc, not usable without a fresh test).

## Round 19 — out-of-sample check of D-2 (daily FVG retrace) on 10 FX pairs (Dec 23 2026, written BEFORE running)
Rules EXACTLY as Round 18 D-2 (limit at the gap edge for 5 days, stop beyond bar i-2, 2R, max hold 10 days, fill-bar stop-only).
Daily bars built from H4 history (server days, Sunday stubs merged into Monday): XM EURJPY GBPJPY AUDUSD AUDJPY CADJPY CHFJPY (2009-26),
FTMO EURUSD GBPUSD USDCHF USDJPY. Cost per trade = 2x Round 16 spread (spread + slippage); FTMO pairs: EURUSD 1.0, GBPUSD 1.4, USDCHF 1.4, USDJPY 1.2 pips.
PASS (D-2 is real): pooled avg R > 0 with t >= 3, both halves (2009-17 / 2018-26) positive, positive in >= 6 of 10 pairs.
If it passes, it becomes a candidate for a demo/shadow run (not real money) next to the K-0 bots.
Round 19 RESULT: FAIL (near miss). Pooled n5134 +0.048R t2.75, halves +0.085/+0.016, 9/10 pairs positive.
Consistent small positive sign out of sample, but below t>=3 and the recent half is weak; JPY crosses are correlated (pooled t overstated).
Status: CANDIDATE for live paper trading only (no real money) until it earns more evidence.

## Round 20 — order-flow proxy (tick-volume confirmation) on the K-0 breakout, 6 XM pairs (Dec 25 2026, written BEFORE running)
True order flow (book/delta) does not exist for spot FX/CFD gold; MT4 tick volume is the available proxy.
Data: XM M5 2012-2026 EURJPY GBPJPY AUDUSD AUDJPY CADJPY CHFJPY (tick volume = field v). Cost = Round 16 spread.
K-0 on M5: from 02:00 server, buy stop at prior day high / sell stop at prior day low (skip if price already beyond at 02:00);
 stop at the other side, 2R target, exit 23:00 server; first touch wins; same-bar stop-first.
Volume ratio = tick volume of the 12 M5 bars ending with the breakout bar / median of the same clock window over the prior 20 days.
 O-HI: keep trades with ratio >= 1.5 (surge-confirmed breakouts). O-LO: ratio < 1.0 (quiet breakouts), reported for contrast.
PASS (filter bar): pooled kept avg R >= 1.5x pooled unfiltered avg R, t >= 3, both halves (2012-18 / 2019-26) positive.
Sanity: unfiltered pooled K-0 should be ~+0.02..0.05R (Rounds 13/14).
Round 20 RESULT: FAIL. Unfiltered M5 K-0 pooled n17760 -0.002R (sanity lower than H4 method; EURJPY +0.026, GBPJPY +0.009, AUDUSD/CADJPY/CHFJPY negative as before).
 O-HI (volume surge >=1.5x) n2546 -0.002R t-0.18 -> FAIL. O-LO (quiet) -0.015R t-2.13; middle +0.012R t1.69. Tick-volume confirmation adds nothing usable.

## Round 21 — "set and forget" K-0 (laptop on only ~08:00 PHT) (Dec 29 2026, written BEFORE running)
User wants the laptop off most of the day. Orders placed at 02:00 server live on XM's server; without MT4 we lose OCO and the 23:00 exit.
Data: XM M5 2012-2026 EURJPY GBPJPY AUDJPY; cost = Round 16 spread per filled trade.
 A (current): buy/sell stops at prior day high/low from 02:00 (skip if price already beyond), first fill cancels the other, stop other side, 2R, exit 23:00.
 B (set & forget): both stops live until 23:00 (no OCO; a stopped-out long can trigger the short), each trade exits only at its stop or 2R target
   (cap 10 days, then close).
DEPLOY B only if pooled B avg R >= 0 per filled trade with t >= 1.5 AND B total R per day >= 0.8x A's (i.e. not much worse than current).
Round 21 RESULT: B PASSES the deploy rule. A n8800 +0.016R t2.40, +0.0135R/day. B n9780 +0.046R t3.36, +0.0421R/day (3.1x A); better on all 3 pairs.
Letting trades run to stop/target (no 23:00 exit) helps; the extra reversal fills are fine. XM m# FX swap = 0, so overnight holds cost nothing there.
Caveats: gold not tested (GOLDm# min-lot risk is above the cap at current balance anyway); concurrent exposure is higher (multi-day holds, no OCO, no
one-at-a-time guard while the laptop is off) -> cap open trades at placement time.

## Round 21b — "whenever the laptop is on": late placement (Dec 29 2026, written BEFORE running)
Same as Round 21 B, but orders are first placed at a later hour (laptop switched on late): 02:00, 06:00, 10:00, 14:00 server
(= 08, 12, 16, 20 PHT). Skip the day if price already left yesterday's range by then. Report trades, avg R, R per day for each start.
USE any-time placement if starts up to 10:00 server keep avg R > 0 with t >= 1.5.
Round 21b RESULT: PASS. Late placement keeps (and raises) the edge: 08 PHT +0.050R t3.33 (n8147) | 12 PHT +0.075 t3.74 (n4512) |
16 PHT +0.106 t4.28 (n2952) | 20 PHT +0.153 t4.32 (n1431). Days still inside yesterday's range late are compressed days (NR7-like).
=> "trade whenever the laptop is on" works: place when MT4 starts if price is still inside the range; trades run to stop/target on the server.

## Round 22 — repeated intraday breakout ("scalp all day" version of K-0) (Dec 29 2026, written BEFORE running)
Rule: at the open of each H4 (or H1) bar, place a buy stop at the previous bar's high and a sell stop at its low (skip if the new bar opens outside).
Each fill: stop at the other side of that range, 2R target, exits only at stop/target (cap 5 days), no OCO. Every bar is a new setup.
Data: XM M5 2012-2026 EURJPY GBPJPY AUDJPY; cost = Round 16 spread per filled trade. Variants: H4, H1 (2 variants x 3 pairs).
PASS: pooled avg R after cost > 0 with t >= 3, both halves (2012-18/2019-26) positive, positive at 2x cost.
Round 22 RESULT: FAIL. H4 repeated breakout: EURJPY -0.049R t-5.1, GBPJPY -0.051 t-5.3, AUDJPY -0.061 t-6.4 (~21k trades each).
H1: -0.15 to -0.16R, t about -32 (~85k trades each). Negative in both halves. The breakout edge exists only at the daily scale.

## Round 23 (pending data) — ICT scalping on US indices
XM has US100Cash#/US500Cash#/US30Cash# (spread ~1-2 pts on 20-60 pt Silver Bullet moves, ~5% of the move vs 20-40% on FX).
Data blocked: XM serves only 2048 bars per timeframe (US100 M5 from 2026-12-16), MetaQuotes History Center has no index data,
histdata.com / Yahoo are not on this session's network allowlist. Waiting for the user to allow a data host or supply M1 CSVs.
Planned rules: Round 17 rules unchanged (window 10-11 NY, gap entry top/mid, 2R/3R, sweep bias), cost = 2x XM spread.
Round 23 PARTIAL (2019 only, Nasdaq 100 M1 from histdata; other years' downloads stalled at save dialogs):
 none-bias n~235: zero-cost +0.03..+0.15R, after cost -0.10..-0.00R (best mid 3R: +0.154 zero-cost, -0.004 after, t-0.04).
 sweep-bias n~64: mostly negative. Median stop only 3-5 Nasdaq points (M1 gaps are tiny), so even a 0.4-pt spread costs ~0.1R.
 Not a pass on one year; more years needed before any verdict.

## Round 24 — K-0 daily breakout on the Nasdaq 100 (diversifier) (Dec 29 2026, written BEFORE running)
Data: histdata NSXUSD M1 2015-2019 (EST no-DST -> server time = New York + 7h; server day = 17:00 NY to 17:00 NY).
 A: buy/sell stop at prior server-day high/low from 02:00 server (skip if broken before), stop other side, 2R, OCO, exit 23:00 server.
 B: same entries, no OCO, exits only at stop/target (cap 10 days), minus 0.015R financing per night held (XM index CFD swap estimate).
Cost per trade: 2 x 0.0054% of price (XM US100 spread now ~1.5 pt at 27,800, scaled), i.e. spread + slippage; 2x test doubles it.
PASS (add-on bar, like Rounds 13/14): avg R > 0 with t >= 2, both halves (2015-16 / 2017-19) positive, positive at 2x cost.
Also finish Round 23 (ICT Silver Bullet) on all 5 years with its pre-registered rules.
Round 23 FINAL (Nasdaq 2015-19, ICT Silver Bullet): FAIL. All 8 variants negative after cost (-0.03 to -0.26R); no-bias variants ~0 before cost;
 sweep-bias +0.07..+0.14R before cost but -0.03..-0.07 after (n~300, t > -1). Median stop 2-3 pts: spread dominates.
Round 24 RESULT (K-0 on Nasdaq 2015-19): FAIL. A n735 +0.015R t0.57 (halves -0.001/+0.026); B n838 +0.016R t0.34 (halves -0.093/+0.095).
 The daily breakout edge does not show up on the Nasdaq in this sample.

## Round 25 — K-0 daily breakout on S&P 500 and DAX (Dec 29 2026, written BEFORE running)
Exactly Round 24's A and B rules and bar, on histdata SPXUSD and GRXEUR M1 2015-2019.
Costs (2x spread, proportional): SPX 2 x 0.0074% (XM US500 ~0.5 pt at 6,800), DAX 2 x 0.0054% (XM GER40 ~1.2 pt at 23,000).
DAX is quoted in EUR; R units make that irrelevant. Server day as Round 24 (New York + 7h) for both.
Round 25 RESULT: FAIL (both). SPX A n734 +0.029R t1.15 (halves +0.019/+0.036, 2x +0.009); B -0.064 t-1.36.
 DAX A n771 +0.030R t1.29 (halves +0.060/+0.009, 2x +0.020); B -0.056 t-1.18.
 Note (post-hoc, not a pass): A is mildly positive on all three indices (NQ +0.015, SPX +0.029, DAX +0.030); holding overnight (B) hurts on indices.
 Watch-list only; 5 years of index data is too short to separate a +0.03R edge from luck.

## Round 26 — session-range breakouts (2 extra setups/day) (Dec 29 2026, written BEFORE running)
User wants an opportunity every session. Server time (NY+7). Data: XM M5 2012-2026 EURJPY GBPJPY AUDJPY; Round 16 spreads.
 S-ASIA: range = 02:00-09:59 server (Tokyo session, 08:00-16:00 PHT). From 10:00 to 16:29 (London) place buy stop at range high /
   sell stop at range low (skip if price outside at 10:00); stop other side, 2R target, no OCO, exits only at stop/target (cap 5 days).
 S-LON: range = 10:00-16:29 server; orders live 16:30-22:59 (New York); same rules.
PASS (each, add-on bar): avg R > 0 after cost, t >= 3, both halves (2012-18/2019-26) positive, positive at 2x cost.
Round 26 RESULT: FAIL (both). S-ASIA n11891 +0.056R before cost, +0.012 after (t0.96, halves +0.030/-0.003, 2x -0.032).
 S-LON n9913 +0.061 before, +0.022 after (t1.62, halves +0.004/+0.038, 2x -0.016). Real but small edge before costs; spread leaves ~0.

## Round 27 — user-supplied "M5 EMA pullback" strategy (Dec 29 2026, written BEFORE running)
Source: text pasted by the user. Recommended pair EURUSD: no M5 history available (histdata blocked from here), so AUDUSD is the USD-major proxy;
EURUSD remains UNTESTED. Data: XM M5 2012-2026 AUDUSD EURJPY GBPJPY AUDJPY; gold M1->M5 2023-2026.
Window 20:00-24:00 PHT = 12:00-16:00 UTC. Source files are in server time (NY+7), so UTC is derived per bar from the US DST calendar.
Rules: bias from the last CLOSED M15 bar: close>EMA20>EMA50 and EMA20 above its value 4 M15 bars ago and M15 swing (max high last 8 > max high prior 8,
 min low last 8 > min low prior 8) = buys; mirror = sells. M5: low touches EMA20 (<= EMA20) and close > EMA50 (zone held);
 trigger bar = bullish engulfing OR pin bar (lower wick >= 2x body, close in top third), closing above EMA20. Entry next M5 open.
 Stop = swing low of last 6 M5 bars. Take only stops <= 10 pips on AUDUSD; <=20 pips on JPY pairs, <= $10 gold (scaled). Skip stop < 2x spread.
 Target 2R. Break-even: stop to entry once +1R touched (active from the next bar). Max hold 24h. One position at a time.
 Day rule: stop after 2 consecutive losses or one full 2R win.
Variants: {full rules, no break-even} x {full trigger, any close back above EMA20 (looser)} = 4 per market, 20 total. No news filter (no calendar data).
Costs: round-trip spread as Rounds 16/17 (AUDUSD 1.2, EURJPY 1.8, GBPJPY 2.6, AUDJPY 1.6 pips; gold $0.35). Also report at 0.3x cost (raw-spread broker).
PASS: avg R after cost > 0, t >= 3, both halves positive, positive at 2x cost.
Round 27 RESULT: FAIL, 0/20. Full rules after XM cost: AUDUSD -0.278R, EURJPY -0.296, GBPJPY -0.312, AUDJPY -0.286, gold -0.150 (t -2.7 to -12.2).
 Before cost -0.02..-0.06R (all five markets); full 2R wins 23-26% with break-even, 31-34% without (random = 33%). At 0.3x cost still negative everywhere.
 EURUSD itself and the news filter were not tested (no M5 data / no calendar).

## Round 28 — exhaustive scalp map with a holdout (Dec 29 2026, written BEFORE running)
Question: is there ANY simple short-term state on XM markets whose average move beats XM's spread?
Data: M5 AUDUSD EURJPY GBPJPY AUDJPY 2012-2026, train 2012-18, holdout 2019-26; gold M5 train 2023-24, holdout 2025-26.
State = server hour of entry (01..22; 23 and 00 excluded: rollover spreads widen and bid-only data fakes reversals)
 x lookback move (1,3,12,48 bars) as z-score vs trailing 1-day vol of such moves, 7 buckets (cuts -3,-2,-1,1,2,3)
 x hold (3,6,12,24,48 bars = 15 min..4 h). Entry next bar open, exit at close, no crossing of weekends/gaps (elapsed time must match).
 22*4*7*5 = 3080 states per market, 15,400 total. Direction = sign of the train mean. t-stats on daily means (clustered by day).
SELECT on train only: net of XM spread > 0, t(net) >= 3, at least 100 days.
PASS: the selected states, pooled equally in the HOLDOUT, have net mean > 0 with t >= 3. Also report how many selected states stay net positive.
Round 28 first output: PASS on its written bar (35 selected, holdout +1.06 bp net, t +5.76). NOT accepted yet. Artifact checks, fixed before running them:
 K1 drop states whose hold overlaps 23:00-01:00 server (rollover spread; exits were not excluded in the prereg - my oversight).
 K2 enter one bar (5 min) later (kills fake bounces from momentary bid dips). K3 subtract the same-hour, same-hold unconditional move (trend drift).
 K4 2x spread. Survives only if K1+K2 net > 0 with t >= 3 AND K1+K2+K3 net > 0 with t >= 2 AND K1+K2 at 2x cost > 0.
Round 28 FINAL: REJECTED by artifact checks. 20 of 35 states held through rollover. The clean 15: enter 5 min later +0.48 bp t1.97 (<3);
 minus same-hour drift -0.09 bp t-0.38; 2x spread -1.08 bp. Weighted per trade, K1+K2 is negative in 7 of 8 holdout years.
 Gross move is real (+2.0 bp, t 8.4) but about equal to the spread. AUDUSD subset +1.27 bp t2.98 is post-hoc; watch-list only, not tradable evidence.

## Round 29 — wider-stop M15 pullback (user-supplied advice) (Dec 29 2026, written BEFORE running)
Round 27 rules one timeframe up: H1 bias, M15 entry, 07:00-16:00 UTC (15:00-24:00 PHT), stop 15-25 pips only, 2R target, same variants (BE/no BE, strict/loose),
AUDUSD EURJPY GBPJPY AUDJPY 2012-26, Round 16 costs. PASS: t>=3 after cost, both halves +, + at 2x cost.
## Round 21c — stress of the LIVE set-and-forget mode: rollover spread spike
Sells stop out on the ask. For bars 23:30-00:59 server, add 10 pips (and 15) to the ask when checking a sell's stop; same Round 21 B data and rules.
Keep the live mode only if avg R stays > 0 with t >= 2 at 10 pips; otherwise fix or revert.
Round 29 RESULT: FAIL 0/16. Best EURJPY strict no-BE n690 +0.046R t0.8 (halves -0.004/+0.097, 2x -0.050); AUDUSD ~-0.02; GBPJPY -0.17; AUDJPY ~-0.1.
Round 21c RESULT: live mode survives the rollover stress: +0.046 -> +0.043 (10 pips, t3.18) -> +0.039 (15 pips, t2.86). Keep.
GAP FOUND: Round 21/21b tested EURJPY GBPJPY AUDJPY only, but LaptopLight was also deployed on USDJPYm# and GOLDm#, untested in that mode. Turn it off there until tested.

## Round 30 — leftover scalp leads + live mode on UNSEEN 2000-2011 data (Dec 29 2026, written BEFORE running)
XM M5 files 2000-01-01..2011-12-31 (never used at M5; K-0 on JPY crosses was seen on H4 from 2009). Rules frozen, today's XM spreads.
 L1 the 6 clean AUDUSD states of Round 28 (hours 1,2,2,3,6,6: buy dips), 5-min later entry, net of 1.2 pips, daily-clustered.
 L2 EURJPY M15 pullback, strict, no break-even (Round 29 best).
 L3 session-range breakouts S-ASIA and S-LON (Round 26), JPY crosses pooled.
 L4 (validation, not a scalp) live set-and-forget K-0 (Round 21 B) on EURJPY GBPJPY AUDJPY.
PASS each: net > 0 with t >= 2 on this fresh sample, both halves (2000-05/2006-11) positive. 4 leads (5 tests): a lone t~2 is weak evidence.
Round 30 RESULT: L1 AUDUSD dips PASS (+2.92 bp net, t6.39, both halves). L2 FAIL (-0.215R). L3 FAIL both.
 L4 VALIDATION OF THE LIVE MODE FAILS: B +0.016R t1.01 on 2000-11 (EURJPY -0.012, GBPJPY +0.044, AUDJPY +0.013); A -0.001R. The 2012-26 figure (+0.046) is likely flattering.
Round 30b (stress of L1 as ONE tradable rule, defined before running): AUDUSD, enter at most one position at a time when any of the 6 states fires, 5 min later,
 exit after its hold. By period, by year, at 1.2/1.6/2.0/2.5 pips; 15-min-late entry; minus same-year same-hour drift; with a 40-pip stop.
 Usable only if 2019-26 trade-level net > 0 with t >= 2 at 1.2 pips, > 0 at 1.6, and > 0 after drift.
Round 30b RESULT: REJECTED. As a one-position rule AUDUSD dips lose 2019-26 (-0.70p/trade t-2.2 at 1.2p; gross only +0.50p) and 2000-11 (-0.89p).
 METHOD LESSON: Round 28/30 averaged per day first. Days with many signals are the days price keeps falling, so equal-day weights hide the losers.
 Always judge on trade-level results of an executable rule.
Sizing check (r31_size.py): see r31_size.txt. Bets far above Kelly shrink the median account even with a positive edge.

## Round 31 — ICT "lottery" odds (Dec 29 2026). NOT an edge test: the user knowingly wants to gamble the XM balance with ICT entries.
Goal: which Silver Bullet version (Round 17 rules; exit 23:00 server) gives the best chance of $5.35 -> $95 / $20 / $10.70, resampling 2012-26 trades (gold 2023-26).
Grid: market x bias x target 2/3/5R x min stop = 5x spread x bet 20/35/50/100%. Best-of-grid odds are optimistic; a fair coin gives start/target.
Round 31 OUTPUT: best odds = gold, sweep bias, 3R/5R, 20% stake (~1.2 trades/week). +0.13R at 3R on n=232, best of 30 cells -> treat as luck. EA GoldICTLottery built, LiveTrading=false by default; the user turns it on himself.

## Round 32 — best "flip" vehicle for $5.35 (Dec 29 2026). Odds comparison, not an edge claim. User knowingly gambles.
Vehicles: daily breakout (Round 21 B rules) EURJPY/GBPJPY/AUDJPY with 2/3/5/10R targets (cap 20 days) vs ICT gold (Round 31). Data 2000-2026.
Staking: (a) two fixed $2.65 shots; (b) 50% of equity per shot until target or under $0.70, max 60 shots. Report also with the edge removed (mean set to 0 before cost).
Round 32 OUTPUT: best flip vehicle = daily breakout (cost only 0.02R) at 3R, 50% of equity per shot. Reach $20: 27% (24% with no edge; fair game 27%). Reach $95: 6.3% (4.7%; fair 5.6%).
 Two fixed shots 3R: ahead 46%, >=$20 5%, <$1 47%. State: all XM bots removed Dec 29 05:28 PHT at user's request; ICT EA installed, NOT attached; XM heartbeat off.

## Round 34 — how many markets for FTMO 1-Step, and at what risk (Dec 30 2026, written BEFORE running)
Live FTMO rules (Round 21 A: prior-day breakout from 02:00 server, OCO, 2R, exit 23:00). Overlap 2012-01..2026-11.
Baskets fixed in advance by earlier results: B2 gold+USDJPY (live), B3 +EURJPY (passed R14), B4 +GBPJPY (add-on bar R14), B5 +AUDJPY (failed R14, shown for contrast).
Report trades/month, avg R, correlations, monthly return distribution, 1-Step pass rate (10% target, 3% daily, 10% EOD trailing capped at start, best day <=50% of positive days)
at 0.5/0.75/1.0/1.5/2.0% per trade. Rolling starts on real day order. DECISION: use the basket+risk with the best pass rate among B2-B4; floating intraday loss is not modelled, so prefer the smaller risk within 3 points.
Round 34 RESULT: DECISION B3 (gold+USDJPY+EURJPY) at 0.75% per trade: 1-Step pass 70%, median 5.6 months, avg +0.9%/month, 42% losing months. B2 same odds but 8.9 months.
 GBPJPY/AUDJPY lower the pass rate (weak edge, correlated with EURJPY). Risk >=1.5% drops pass to 35-46%. 5%/month minimum is not reachable: >=5% in only 10% of months.
 In-sample caveat (markets chosen on overlapping data); USDJPY on H4 only; unresolved runs excluded. Supersedes the 2.0/2.8% 1-Step plan.

## Round 35 — FTMO "10 minutes each morning" mode (Dec 30 2026, written BEFORE running)
Basket gold+USDJPY+EURJPY (Round 34 data/costs). C: both stops placed 02:00 server (08:00 PHT), live to 23:00 on the server, NO OCO (second side can also fill),
stop other side, 2R; whatever is still open is closed when the laptop comes on next morning 02:00 (Fri trades: Mon 02:00). Swap charge per held night: gold $0.50, JPY pairs 1.0 pip (estimate).
Also: A with 40% of days missed at random (this week's reality). 1-Step pass at 0.5/0.75/1.0%; daily P/L booked on entry day.
USE C if pass rate >= A's minus 3 points and avg R > 0 with t >= 2.
Round 35 RESULT: C (morning-only) REJECTED: avg -0.014R/day, pass 26% vs 70% at 0.75% (gold -0.005R; USDJPY figure inflated by swap on tiny holiday ranges, but verdict does not depend on it).
 Uptime matters: A missing 40% of days takes 8.9 months instead of 5.4 (pass odds similar). Keep mode A, laptop on 08:00-05:00 PHT weekdays, or a VPS.

## Round 36 — odds of the $5.35 multi-pair daily breakout at real lot sizes (not an edge test)
EURJPY+GBPJPY: $95 in 6 months 8.6% (2.8% without edge); median after 1 month $2.87, 6 months ~$1; first month >=+5% only 32%. A third pair (AUDJPY) barely changes $95 odds (9.3/3.2%) and drains faster.
Smallest trade risks ~$0.62-0.69 = 12-13% of $5.35. Set up at the user's request with two pairs; LiveTrading=false by default, user switches it.

## Round 37 — "whenever the laptop is on": rolling 24-hour range breakout (Dec 31 2026, written BEFORE running)
XM M5 EURJPY GBPJPY AUDJPY, Round 16 spreads. At switch-on time S (server 04,08,10,14,18,20 = 10,14,16,20,00,02 PHT), range = high/low of the previous 288 M5 bars (24 trading hours).
Buy stop at high, sell stop at low, live 24 trading hours, no OCO, stop other side, 2R, exit only at stop/target (cap 10 days). One switch-on per weekday, all S reported.
Samples: 2012-2026 and, as validation, 2000-2011. Also the subset that matters: days when yesterday's range is ALREADY broken at S (the current bot skips these).
PASS (add to the bot): pooled over S 10,14,18 the already-broken subset has net > 0 with t >= 2 in 2012-26, both halves positive, and net > 0 in 2000-11. t uses daily means (S overlap).
Round 37 RESULT: PASSES its written bar, but thin. Already-broken days: 2012-26 +0.038R (day-t 3.9; halves +0.066/+0.013), 2000-11 +0.007R (day-t 1.2). Day-t is flattering (overlapping multi-day trades).
 Any switch-on hour is positive 2012-26 (+0.040..+0.051R). Decision: FlipBreakout uses the last-24h range when yesterday's range is already broken, instead of skipping the day.

## Round 38 — more pairs for FlipBreakout (Dec 31 2026, written BEFORE running)
User asked for more pairs. Candidates with M5 history in XM: CADJPY, CHFJPY, AUDUSD (nothing else is downloaded). Exact Round 37 rule (last-24h range, any switch-on hour, 2R).
Costs: AUDUSD 1.2 pips, CADJPY 2.8 pips, CHFJPY 3.0 pips (guesses, deliberately high; check live spreads before use). Pooled S 10,14,18, ALL days.
ADD a pair if 2012-26 net > 0 with day-t >= 2, both halves (2012-18, 2019-26) > 0, and 2000-11 net > 0. Three candidates: one lone t~2 is weak.
Then odds from $5.35 (max 3 pairs at once, real lot sizes) current 3 pairs vs enlarged set. Max 3 busy pairs stays either way.
Round 38 RESULT: 0/3 ADDED. CADJPY +0.010R (2019-26 -0.004, 2000-11 -0.001), CHFJPY -0.014R, AUDUSD -0.055R. Every enlarged set LOWERS the odds of $20 and $95 versus the current three pairs.
 Use the odds only as a comparison: absolute levels are inflated (overlapping trades settled same day, losses clipped at zero). Round 36 (~9% history / ~3% no edge) stays the quoted figure.
 Side note: EURJPY and AUDJPY are ~0 or negative on 2000-11 for the all-days sample; GBPJPY is the only pair positive in every period.

## Round 39 — swap check on the live yen pairs (Dec 31 2026)
symbols.raw lists non-zero swaps (e.g. GBPJPYm# short -40.5 pts/night), which would turn +0.043R into -0.011R. But MT4's contract specification for this account shows swap 0/0 on AUDJPYm#, GAUUSDm#, SILVERm#
 (earlier check: 0 on the other yen micros). symbols.raw holds the default group's values. STILL TO DO: confirm on the first trade held overnight (swap column).

## Round 40 — full XM catalogue screen + crypto breakout (Dec 31 2026, written BEFORE running)
185 symbols. Smallest trade on a one-day range: GOLDm# ~$5, GAUUSDm# ~$17, SILVERm# ~$7, US500Cash# ~$6 -> do not fit $5.35. Crypto min 0.01 lot fits (ETH, XRP, SOL).
Test ETHUSD, XRPUSD, SOLUSD, BTCUSD (BTC reported only), FMP daily bars, all history from 2017 or listing. Rule = the live one on daily bars: buy stop at yesterday's high, sell stop at yesterday's low,
 stop other side, 2R, no OCO, exit at stop/target, cap 10 days. A day touching both stop and target counts as a STOP; if both sides are touched the same day each filled side counts as stopped.
Costs per trade: spread ETH 1.5, BTC 10, XRP 0.6%, SOL 0.3% of price (last two guesses); swap per night from XM spec (points): ETH long .65/short .43, BTC 19.6/13.1, XRP .00066, SOL .0503, scaled by price to its current ratio, 7 nights a week.
ADD a coin if net > 0 with t >= 2 (daily-clustered) and both halves > 0 after costs. 3 candidates.
Round 40 RESULT: 0/3 (and BTC) ADDED. After spread and swap, all history / 2nd half: ETH -0.013/-0.089R, XRP -0.159/-0.233R, SOL -0.073/-0.108R, BTC -0.060/-0.120R. Trade-level means; day-t values are flattered by day averaging, ignore them.
 Caveat: daily bars count ambiguous days as stops (pessimistic). No instrument added. Still untested: remaining forex micros (no history downloaded).

## Round 41 — last four forex candidates (Dec 31 2026, written BEFORE running or seeing the data)
NZDJPY, EURUSD, GBPUSD, USDCAD, MetaQuotes M5 via XM History Center. Exact Round 38 rule and pass bar (2012-26 net > 0 with day-t >= 2, both halves > 0, 2000-11 > 0).
Costs: NZDJPY 2.4 pips, EURUSD 1.1, GBPUSD 1.6, USDCAD 1.8 (guesses, on the high side of tonight's plain-symbol quotes ~2.0-2.5 pips being the standard account; ULm is tighter). Also report at 1.5x cost.
A pass is NOT deployed until the balance can carry a fourth slot (~$15).
Round 41 RESULT: 0/4. 2012-26 / 2019-26 net: NZDJPY +0.008/-0.029R, EURUSD -0.025/+0.001R, GBPUSD -0.000/-0.016R, USDCAD -0.045/-0.041R. No pair added.
 Rounds 38, 40, 41: 0 of 10 new forex/crypto candidates passed (BTC reported only). The search for more XM instruments is CLOSED; do not retest with tweaked rules.

## Round 42 — clone of the public "night scalper" idea (Dec 31 2026, written BEFORE running)
Commercial scalpers with multi-year live records (Night Hunter Pro, Evening Scalper Pro, Robotron) describe: M5 mean reversion in quiet late-US/Asian hours, small targets, hard stop, no grid. Own implementation of the public idea, nothing decompiled.
Data: M5 bid, 10 pairs on hand (EURUSD GBPUSD USDCAD AUDUSD EURJPY GBPJPY AUDJPY CADJPY CHFJPY NZDJPY). AUDNZD/EURCHF/EURGBP crosses not on hand.
Rule: M5 close beyond SMA(N) -/+ k*SD(N) -> enter next bar open toward the mean; target = SMA at signal; stop = s x target distance; one position at a time; stop first if both in a bar; time exit.
Windows (server): A entries 19:00-22:29, out by 23:29; B entries 01:00-03:59, out by 05:59. Rollover 23:30-00:59 excluded (bid-only data fakes reversals there).
Grid: N 24/48, k 2/2.5/3, s 1/2, min target 0/6 pips, window A/B = 48 cells per pair. Choose the best cell per pair on 2012-18 (n>=200), judge ONLY that cell on 2019-26.
Costs: XM Ultra Low guesses (EURUSD 1.1 GBPUSD 1.6 USDCAD 1.8 AUDUSD 1.2 EURJPY 1.8 GBPJPY 2.6 AUDJPY 1.6 CADJPY 2.8 CHFJPY 3.0 NZDJPY 2.4 pips); also a raw-spread account at 0.8 pips all-in.
PASS per pair: holdout net > 0 with trade t >= 2.8 at XM cost (10 pairs). Report gross pips per trade. A pass goes to DEMO first, never straight to live.
Round 42 RESULT: FAIL 0/10 at XM cost. Every pair's chosen cell loses in 2019-26 (net -0.3 to -2.7 pips/trade); 6 of 480 cells beat XM spread in holdout (chance level or below).
 The effect itself looks real but small: gross about +0.1..+1.9 pips/trade on average, win rate 49-64%. At an assumed 0.8-pip all-in cost: CHFJPY +1.28p t2.7 (holdout, below the 2.8 bar and 0.8p is probably too cheap for CHFJPY), GBPJPY +1.09p t1.5.
 LEAD (needs real cost data, not more tuning): measure FTMO's true evening spread + commission on CHFJPY/GBPJPY, 19:00-22:29 server (01:00-04:30 PHT), then re-judge the SAME cells.
 XM live spreads seen Dec 31 01:19-02:22 PHT (server 19:19-20:23, inside window A): EURJPYm# 2.2-2.8, GBPJPYm# 2.4-2.9, AUDJPYm# 2.4-2.5 pips, i.e. at or ABOVE the Round 42 guesses. Break-even all-in cost is ~2.1 (CHFJPY) and ~1.9 (GBPJPY).

## Round 43 — pasted "M15 liquidity sweep + M5 FVG limit entry" (Dec 31 2026, written BEFORE running)
Exact mechanisation. Window 14:00-17:29 server (20:00-23:30 PHT). Levels: (L) London high/low 10:00-13:59, or (F) latest confirmed M15 swing high/low (3 bars each side, within 48 bars).
 Sweep: an M5 bar trades beyond the level and a close is back inside within 3 bars. Then within 12 M5 bars a 3-candle FVG in the reversal direction; limit at its 50% midpoint, cancelled after 4 bars.
 Stop = sweep extreme + 1.5 x spread. Target 2.5R, 3R, or the opposing level (skip if < 1R). Max 2 trades a night. Leftovers closed 23:00 server. News skip not modelled.
 Bid/ask modelled: buy limits fill on ask, shorts exit on ask, stop first if both in a bar. EURUSD spread 1.0 pip (their figure). Gold spread $0.20 on 2023-26 data if usable.
 6 cells. PASS (EURUSD): 2012-26 net > 0 with t >= 2.5, both halves > 0, and 2000-11 > 0. Also shown at zero spread, to see whether the entry has any edge at all.
Round 43 RESULT: FAIL 0/6 EURUSD, 0/6 gold. EURUSD 2012-26 with spread -0.07 to -0.17R per trade (t -1.9 to -4.7); even at ZERO spread -0.06 to +0.05R (t <= 1.3). Gold 2023-26 -0.14 to -0.20R, negative at zero spread too.
 So the entry has no reliable edge; limit orders do not avoid the spread (buy limits fill on the ask, shorts exit on the ask).

## Round 44 — H1/H4 trend pullback (Dec 31 2026, written BEFORE running)
EURUSD, EURJPY, GBPJPY, AUDJPY, M5 data resampled to H1/H4 (server time). Trend up = EMA50 > EMA200 and close > EMA200 (mirror for down).
 Trigger P: bar touches EMA20 and closes back on the trend side of it, closing in the trend direction. Trigger Q: RSI14 was below 40 on the previous bar and closes back above 40 (mirror 60).
 Enter next bar open, stop 1.5 x ATR14, target 2R or 3R, cap 10 days, one position per pair, no entries 23:00-00:59 server. Exits walked on M5 bars, stop first.
 Costs: EURUSD 1.1, EURJPY 2.5, GBPJPY 2.7, AUDJPY 2.4 pips (yen = seen live tonight). Swap 0 per MT4 spec.
 8 cells (TF x trigger x target), pooled over the 4 pairs. PASS: 2012-26 net > 0 with weekly-clustered t >= 3, both halves > 0, 2000-11 > 0, at least 3 of 4 pairs > 0. A pass goes to DEMO first.
Round 44 RESULT: FAIL 0/8. H1 cells -0.058 to -0.098R (t -2.7 to -5.4), gross ~0. H4 EMA20 touch about break-even (-0.008/-0.006R; gross +0.03R t 1.0/0.8), H4 RSI dip -0.084/-0.097R.
 Slower TF halves cost (0.075R on H1 -> 0.036R on H4) but the pullback entry has no detectable edge. EURUSD H4 +0.02..+0.04R is one of 32 pair-cells: not a finding. The Saturday item for this test is DONE.

## Round 45 — "fireworks" scalper choice (Dec 31 2026). NOT an edge test: the user knowingly wants to burn or multiply the $5.35.
Vehicle = the least bad intraday rule found: Round 26 session breakouts (S-ASIA + S-LON, yen crosses, 2R, OCO off), re-costed at the spreads seen live tonight (2.5/2.7/2.4 pips).
Report odds of $20 and $95 and of falling under $1.20, at 5/10/15/20% per trade, real lot sizes, versus no edge. Pick the smallest risk within 2 points of the best $95 odds, capped at 15%.
Round 45 OUTPUT: at tonight's spreads S-ASIA +0.000R, S-LON +0.010R (t 0.7): a coin flip, no edge claimed. ~5.6 trades/day, median hold ~20h. Odds from $5.35 in 6 months: $20 14-22%, $95 1-5%, under $1.20 91-97%.
 By the written rule: 5% per trade (min lot ~ $0.35 = 6.5%), hard cap 15%. EA mt4/xm/SessionFireworks.mq4, magic 660051/52, LiveTrading=false; the user switches it.

## Round 46 — "unlimited" fireworks (Dec 31 2026, written BEFORE running). NOT an edge test, user gamble.
Per pair: when flat with no orders, buy stop at the high / sell stop at the low of the last N M5 bars, stop other side, target rr. Other side cancelled once one fills (OCO). When the trade closes, re-arm at once. Orders re-drawn every hour if unfilled.
Server 02:00-22:00 only for new orders, weekdays. N 12/24/48/96, rr 2/3. Spread 2.5/2.7/2.4 pips. Choose the best net R per trade among cells with >= 6 trades a day over 3 pairs (2012-26).
Round 46 OUTPUT: one-at-a-time re-arming gives only 1.5-5.6 trades/day (no cell met >=6/day), net -0.09R (1h) to +0.06R (8h/3R, t 1.6). DEVIATION (post-hoc): stacked version, new setup per pair every hour while others run:
 8h range 2R ~19 trades/day, net +0.007R (2019-26 +0.003); 4h -0.027R; 2h -0.086R. Chosen: 8h stacked. From $5.35: 1 week median $2.53 (10-90% 0.87-12.79), $20 17%, $95 4%, median life 8 trading days. Coin flip, no edge claimed.

## Round 47 — more pairs + "always in a trade" for the New Year gamble (Dec 31 2026, written BEFORE running). NOT an edge test.
(a) Fireworks rule (8h range, hourly, stacked, 2R) on the 7 other pairs on hand. Add pairs whose 2012-26 net is >= -0.03R (i.e. they burn no faster than ~the spread noise), at most 3.
(b) "Always in": when flat, enter at market. Direction M = toward the nearer 8h extreme (momentum) or X = away from it; stop at the 8h extreme behind the trade (min 40% of the range), target 2R. Pick the less bad.
Costs: EURUSD 1.1 GBPUSD 1.6 USDCAD 1.8 AUDUSD 1.2 EURJPY 2.7 GBPJPY 3.0 AUDJPY 2.5 CADJPY 2.8 CHFJPY 3.0 NZDJPY 2.6 pips.
Round 47 OUTPUT: add GBPUSD (-0.011R), EURUSD (-0.021R), CADJPY (-0.022R); all negative, i.e. extra pairs buy action, not odds. Always-in: momentum, about -0.05R per trade (GBPJPY least bad -0.031R); reversal -0.08 to -0.20R.
 SessionFireworks 3.00: 6 pairs, always-in (magic 660052), no new trades after 2026.12.31 18:00 server (New Year in Cebu), cancels unfilled FlipBreakout orders (660041) once live, heartbeat added. User-requested gamble.

## Round 48 — bet size for a one-day "super lucky" run (Dec 31 2026, written BEFORE running). NOT an edge test.
Replay every past weekday 2012-26: start $5.35, 6 pairs, 8h-range hourly stacked 2R entries 02:00-18:00 server, compounding at real event order, min lot 0.10, max 100 lots, trades left at 18:00 run to stop/target.
Risk per trade 5/10/20/30/50%, total open-risk cap 60/90%. Report median, chance of >= $10/$20/$95/$1000 and the best day ever. Choose the size with the best chance of >= $95, ties to the smaller.
Round 48 OUTPUT: 3,889 past days. $95 in one day: never, at any size (best day ever $22 at 5%, $79 at 50%). By the written rule (tie -> smaller) keep 5%. >= $10: 9% at 5%/60% cap, 23% at 50%, but median end falls $4.47 -> $2.62.
 User's Scribd "$5 to $100k in 100 days" sheet: needs ~11%/day for 100 days with no losing day; not followed as written.
 SessionFireworks 3.01: total risk cap now counts waiting orders and trims them after a fill (needed before the user's 50% per trade setting: six pairs x 50% could otherwise all fill).
 User chose 50% per trade / 60% cap (Round 48: >= $10 in a day 23%, median $2.62).

## Round 49 — one-day trend pyramid: could ANY past day turn $5.35 into $100k? (Dec 31 2026, written BEFORE running). NOT an edge test.
10 pairs, 2000/2007-2026. From 02:00 server, enter on the first break of the previous 8h range (N=96) or 1h range (N=12); trail a stop d pips behind the best price; every time price gains half of d, resize so that a stop-out would lose f of equity.
 d 5/10/20/40 pips, f 50/80%, position at most 800x equity, at most 6000 micro lots, spread paid on every added unit. Adverse extreme first within an M5 bar. After a stop, re-enter on the next break. Flat at 18:00 server.
Report per cell: median, best ever, counts >= $95, $1,000, $100,000. Also what share of pair-days ends under $1.
Round 49 OUTPUT (strict version: one add per bar, on the close; 66,126 pair-days, 7,018 days): $100k reached in 7 cell-days, ALL on 2016-06-24 (Brexit) or 2008-10-24. Real spreads/gaps those days would likely have prevented it.
 Chosen "different coin" if the user confirms: GBPJPY, trail 20 pips, 50% of equity at the stop, 1h-range entry: median $1.52, under $1 41%, >=$10 7.0%, >=$95 1 in ~1,200, >=$1000 1 in ~33,000, $100k once (1 in 66,126). Uses close to full margin (up to 800x): needs the user's explicit yes.
 Dec 31 days only (all cells): best $467. NOT built yet.
 User confirmed Dec 31 04:02 PHT. EA mt4/xm/BrexitPyramid.mq4 1.00 (magic 660061), log-only by default; waits for a flat account; closes everything at 2026.12.31 18:00 server.

## Round 50 — New Year moves (Dec 31 2026, descriptive)
Dec 31 08:00-24:00 PHT, 10 pairs since 2000: biggest run without a 20-pip pullback = GBPUSD -260 (2008). Largest around New Year: AUDJPY -624, GBPJPY -612 pips on 2-3 Jan 2019 (outside the window).
 CORRECTION: the Round 49 odds given to the user (41% under $1, 7% >=$10) were pooled over 10 pairs. GBPJPY itself is worse: 70% under $1, 4.4% >=$10 (2012+: 55% / 6.7%), because of its 3-pip spread. GBPUSD 2012+: 32% under $1, 10.3% >=$10, >=$95 1 in 433. Only GBPJPY ever reached $100k (Brexit).
 User agreed (04:16 PHT) to move the pyramid from GBPJPY to GBPUSD: BrexitPyramid 1.10.
 04:22 PHT: user chose the most $100k-capable GBPUSD cell: trail 5 pips, 8h range, bet 50% (58% under $1, 5.4% >= $10, >= $95 1 in 280, $100k once in 7,015 days = Brexit). Live by the user's own switch.
 04:28 PHT: end time moved to 11:45 server (5:45 PM PHT) because the user may leave with the laptop off at 6 PM. Replay to 11:45: median $1.57, 37% under $1, 5.6% >= $10, >= $95 13/7015.

## Round 51 — Dec 31 seasonality (Dec 31 2026, POST-HOC, descriptive)
GBPUSD Dec 31 08:00-18:00 PHT rose in 16 of 18 years (avg +22 bp), the most lopsided of 362 calendar dates; about 0.5 dates this lopsided are expected by luck alone per pair, and 6 pairs were looked at. EURUSD 9/18, so it is not a general dollar move. Last year (2025) it FELL 22 bp.
 Pyramid (5p, 8h, to 17:45 PHT) on those days: both ways median $1.85, 0/18 >= $10; buy-only $2.91, 2/18 >= $10. Weak evidence. Buy-only would remove sell-side shocks (Brexit was a sell).

## Round 52 — "only gamble $5 when the market is already wild" (Dec 31 2026, written BEFORE running)
Pyramid 5p / 8h / bet 50%, 08:00-24:00 PHT, 10 pairs. Filter known before the day starts: average daily range of the previous 5 trading days, as % of price, in fixed buckets <0.6, 0.6-0.9, 0.9-1.2, 1.2-1.6, 1.6-2.0, >2.0.
Report per bucket: days, average and trimmed average (best 3 days removed), P(>=$10/$95/$1000/$100k), under $1. Split 2000-2011 / 2012-2026. Also at 2x spread, because spreads widen in wild markets.
USABLE if the top bucket(s) average > $5.35 after trimming at 2x spread in BOTH halves. Report today's reading per pair.
Round 52 RESULT: NOT USABLE by the written bar. Trimmed averages at 2x spread stay under the $5.35 stake in every bucket (>2.0%: $2.58 in 2000-11, $1.09 in 2012-26). But volatility does raise the lottery odds: GBPUSD with 5-day range >1.6%: >=$95 1 in 29 (1 in 47 at 2x spread) vs 1 in ~280 overall.
 Reading on Dec 30 2026: GBPUSD 0.56% = the calmest bucket. As a gamble only: $5 tickets on wild days beat $5 tickets on quiet days; no stake size makes it profitable.

## Round 53 — pyramid on scheduled news (Dec 31 2026, written BEFORE running)
US jobs report = first Friday (approximation), 08:30 New York = 15:30 server all year. Start 15:30, flat 23:00 server. Trail 5p and 20p, entry on the 8h or 1h range, bet 50%. GBPUSD EURUSD GBPJPY EURJPY. Compared with all other days, same hours. Spread x1 and x3 (news).
USABLE if average > $5.35 with the best 3 days removed at x3 spread, in both 2000-11 and 2012-26.
Round 53 RESULT: FAIL 0/4. US jobs days started at the release: averages $0.56-$4.74 from $5.35 in every cell; trimmed never above stake. >=$10 roughly doubles for 5p/8h (7.9% vs 4.4%; GBPUSD 11.2%), but >=$95 is no more likely (1 in 1,245). At x3 spread everything drops further. Scheduled news other than jobs day (Fed, BoE, CPI) NOT tested.

## Round 54 — pure coin flip, full margin, double or nothing (Dec 31 2026, user request). NOT an edge test.
GBPUSD. Random direction, position = 95% of equity as margin at 1:1000 (max 6000 lots), take profit = +100% of equity, stop = -80% of equity (just before XM's stop-out). Next flip right after. Entries 02:00-22:00 server, Mon-Fri. Spread 1.1 pips, stop first inside an M5 bar.
Leverage 1:1000 to $40k, 1:500 to $80k, 1:200 above. Report balance distribution at 17:45 PHT the same day and the chance of ever reaching $95/$1,000/$100k from $5.23. 200 random runs per start day.
Round 54 OUTPUT (1.55M runs, 2012-26): win rate 39.8%, ~1.5h per flip, ~5 flips by 17:45 PHT. Ever (letting it run): >=$10 42%, >=$95 1 in 56, >=$1,000 1 in 777, $100k ~1 in 300,000 (5 hits). At 17:45 the same day: average $2.69, 84% under $1, >=$95 1 in 326, $100k never.
 EA mt4/xm/CoinFlip.mq4 (magic 660071), log-only by default, stop and target on XM's server.
 04:56 PHT: user wants flips to start now; new flips allowed 01:00-23:40 server.

## Round 55 — "smart" coin flip: does any simple direction rule beat random? (Dec 31 2026, written BEFORE running)
GBPUSD, full-margin flip sizes 100/80 (12.7/10.2 pips) and 30/25 (3.8/3.2 pips), spread 1.1. One flip at a time, 01:00-23:40 server. Rules: random; momentum and reversal of the last 5 min, 1h, 8h; range breakout direction (1h); fade a 20-bar 2.5 SD stretch; ICT sweep = last bar took out the previous 24-bar high/low and closed back inside -> trade the reversal.
Need win rate above 44.4% (100/80) or 45.5% (30/25) to stop losing on average. Split 2012-18 / 2019-26. 20 rule-size cells: demand t >= 3 above break-even in both halves.
Round 55 RESULT: 0/20 reach break-even. Best: fade a 2.5 SD stretch (41.0% / 31.9%, few signals) and fade last 5 min (40.9% / 30.9%) vs random 39.4% / 29.1%; ICT sweep reversal 40.2% / 30.2%. Needed 44.4% / 45.5%. Average cost per flip still -6% to -8%.
 CoinFlip 1.10 uses "fade last 5-minute candle" instead of random: same action, slightly slower burn.

## Direction change (Dec 31 2026 05:19 PHT): user wants long-term passive income from his own account (no FTMO for now), with a % of income deposited. CoinFlip set to log-only. New rule: no full-margin bots on an account that receives deposits.
 YenBreakout.mq4 1.00 (magic 660081): long-term XM bot. Real orders only on GBPJPY > EURJPY > AUDJPY, one pair at a time below $50, two below $80, then three; 1% risk with the minimum-lot floor (max 25%); starts Mon Jan 4 2027 02:00 server; log-only until the user switches it. USDJPY CADJPY NZDJPY GBPUSD CHFJPY EURUSD USDCAD AUDUSD: SETUP,WATCH lines only.

## Round 56 — yen breakout without waiting orders, for The5ers High Stakes (Jan 2 2027, written BEFORE running)
GBPJPY, EURJPY, AUDJPY, M5, XM history. Levels fixed at 02:00 server: yesterday's high/low if unbroken today, else last 288 M5 bars. Valid to 23:00 server. Stop other side, target 2R, max hold 2880 bars. Cost = XM spread per Round 38.
 A (today's bot): both stop orders wait, both may fill. B: first break only, one trade per pair per day, no slippage. C: B plus 0.5 pip worse entry, and no entry from 10 min before to 10 min after the usual big-news times (09:00, 15:30, 17:00, 21:00 server; a proxy, we have no news calendar); a level crossed inside a window ends that pair's day. D: C with 1.0 pip.
 PASS for The5ers: C basket net >= +0.03R 2012-26 AND > 0 in 2019-26 AND D > 0 in 2019-26.
 Then, reported not tested: odds to reach +10% then +5% before -10% total / -5% a day, risk 0.5% / 0.75% / 1% per trade, resampling real 20-day blocks, against the same rules with the edge removed.
Round 56 RESULT: PASS. First-break-only (B) +0.053R vs today's two-order bot (A) +0.043R; with 0.5 pip slip and news windows (C) +0.045R (2019-26 +0.039R, t 1.6); 1 pip slip (D) +0.040R. But the edge is thin and the odds of passing both High Stakes steps are in r56_results.txt / r56b_results.txt (lower-risk rows were added after seeing the first run, exploratory).
 D-type live version: watch price, market order on first break, one trade per pair per day, laptop must stay on.
