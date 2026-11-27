# gold-signal-bot → GoldBots monitor 🥇

Trading is now done automatically by MT4 Expert Advisors running on the laptop.
This repo keeps their source code and runs the **monitoring** side on GitHub Actions,
with everything arriving in the same Telegram chat as before.

## What you get on Telegram

| Message | From | When |
|---|---|---|
| 🟢/🔴 Trade opened (size, entry, SL/TP, risk) | the MT4 bots | as it happens |
| ✅/❌ Trade closed (result, new balance) | the MT4 bots | as it happens |
| 📊 Nightly summary (today's P/L, balance, progress to goal) | GoldAsiaDrift on each account | 1:05 AM PHT, Mon–Fri; Friday adds the week |
| 🛑 FTMO safety guard triggered | FTMO bots | if equity hits −4% day / −8.5% total |
| ⚠️ MT4 offline alarm | `watchdog.py` (Actions, every 15 min) | if an account hasn't checked in for 20 min during bot hours |
| ☀️ Morning briefing (plan + high-impact US news in PHT) | `briefing.py` (Actions) | Mon–Fri 6:30 AM PHT |
| 🧹 Weekend checklist | `briefing.py` (Actions) | Saturday 9:00 AM PHT |

## The bots (`mt4/`)

| File | Account | What it does |
|---|---|---|
| `mt4/xm/GoldAsiaDrift.mq4` | XM (GOLDm#, H1 chart) | Buys 7:05 AM PHT, sells 4:00 PM, 3% safety stop |
| `mt4/xm/GoldORB.mq4` | XM (GOLDm#, M5 chart) | Breakout of the 9:30–10:00 PM range, one trade a night, done by 1:00 AM |
| `mt4/ftmo/GoldAsiaDrift_FTMO.mq4` | FTMO (XAUUSD, H1) | Same as above + FTMO guard (−4%/day, −8.5% total) and news buffer |
| `mt4/ftmo/GoldORB_FTMO.mq4` | FTMO (XAUUSD, M5) | Same as above + FTMO guard, 0.5% risk |

Research behind them, including what failed, is in `C:\dev\GoldORB\research\PASS_CRITERIA.md`
on the laptop. None of these passed every pre-registered test; treat results as unproven.

## Setup

1. **GitHub secrets** (already there from the old bot): `TG_TOKEN`, `TG_CHAT_ID`.
2. **Laptop, once:** right-click `windows/setup_telegram.ps1` → *Run with PowerShell*, enter the same
   token and chat ID. It writes `%APPDATA%\MetaQuotes\Terminal\Common\Files\goldbots_notify.ini`,
   which every MT4 on the PC reads, and sends a test message.
3. **Each MT4:** Tools → Options → Expert Advisors → tick *Allow WebRequest for listed URL* and add
   `https://api.telegram.org`. Then re-attach / recompile the bots.
4. `windows/open_mt4_at_login.ps1` reopens both MT4s after any restart.

### How the offline alarm works
MT4 can only send GET/POST requests, so each account writes `hb <unix time> <ACCOUNT>` into the
Telegram bot's short description every 5 minutes (language code `aa` = XM, `ab` = FTMO), but only
while MT4 is connected and AutoTrading is on. `watchdog.py` reads it back with `getMyShortDescription`.
No extra accounts or tokens are needed.

## Old manual signal bot
`signal.py` (EMA pullback signals for manual trading) is retired: it did not pass the
pre-registered tests in `RESEARCH.md`. Its workflow can still be run by hand from the Actions tab,
but it no longer runs every hour.
