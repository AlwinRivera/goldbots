"""
GoldBots offline alarm.

The MT4 bots check in every 5 minutes by writing "hb <unix time> <ACCOUNT> bal=.. eq=.. open=.."
into the Telegram bot's short description (language code "aa" = XM, "ab" = FTMO).
MT4 can only send GET/POST requests, so this is the simplest place both sides can reach
with the bot token alone.

This script runs every 15 minutes from GitHub Actions. If an account has not checked in
for STALE_MIN minutes during trading hours, it sends a Telegram warning.
"""
import os
import time
from datetime import datetime, timedelta, timezone

import requests

TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT_ID = os.environ["TG_CHAT_ID"]
STALE_MIN = int(os.environ.get("STALE_MIN", "20"))
ACCOUNTS = {"XM": "aa", "FTMO": "ab"}
PHT = timezone(timedelta(hours=8))


def in_trading_hours(now_pht, name):
    """Bot hours in PHT.
    XM:   weekdays 06:55-16:10 (GoldAsiaDrift) and 21:20-01:10 (GoldORB).
    FTMO: GoldBreakout_FTMO, weekdays 07:55 until 05:10 the next morning."""
    wd, hm = now_pht.weekday(), now_pht.hour * 60 + now_pht.minute
    if name == "FTMO":
        return (wd <= 4 and hm >= 7 * 60 + 55) or (1 <= wd <= 5 and hm <= 5 * 60 + 10)
    if wd <= 4 and (6 * 60 + 55 <= hm <= 16 * 60 + 10 or hm >= 21 * 60 + 20):
        return True
    if 1 <= wd <= 5 and hm <= 70:  # 00:00-01:10 belongs to the previous weekday's night session
        return True
    return False


def last_checkin(lang):
    """Returns (unix time, {"bal": .., "eq": .., "open": ..}) or (None, {})."""
    r = requests.get("https://api.telegram.org/bot" + TG_TOKEN + "/getMyShortDescription",
                     params={"language_code": lang}, timeout=15)
    r.raise_for_status()
    text = r.json().get("result", {}).get("short_description", "")
    parts = text.split()
    if len(parts) >= 2 and parts[0] == "hb" and parts[1].isdigit():
        extra = dict(p.split("=", 1) for p in parts[3:] if "=" in p)
        return int(parts[1]), extra
    return None, {}


def fmt_extra(extra):
    if not extra:
        return ""
    return " (balance $" + extra.get("bal", "?") + ", equity $" + extra.get("eq", "?") + \
           ", open trades " + extra.get("open", "?") + ")"


def send(text):
    requests.post("https://api.telegram.org/bot" + TG_TOKEN + "/sendMessage",
                  json={"chat_id": TG_CHAT_ID, "text": text}, timeout=15).raise_for_status()


def main():
    now = time.time()
    now_pht = datetime.now(PHT)
    force = os.environ.get("FORCE") == "1"
    for name, lang in ACCOUNTS.items():
        if not force and not in_trading_hours(now_pht, name):
            print(name + ": outside bot hours (" + now_pht.strftime("%a %H:%M PHT") + "), not checked.")
            continue
        t, extra = last_checkin(lang)
        if t is None:
            print(name + ": no check-in recorded yet (bots not set up for alerts?), skipping.")
            continue
        mins = int((now - t) / 60)
        print(name + ": last check-in " + str(mins) + " min ago" + fmt_extra(extra))
        if mins < STALE_MIN:
            continue
        # Alert on first detection, then about once an hour while it stays down
        if mins < STALE_MIN + 15 or (mins % 60) < 15:
            send("⚠️ " + name + " MT4 has not checked in for " + str(mins) + " minutes (" +
                 now_pht.strftime("%a %I:%M %p") + " PHT).\n"
                 "Last known" + (fmt_extra(extra) or ": no details") + ".\n"
                 "Likely: PC off/asleep, MT4 closed, internet or broker down, or AutoTrading switched off.\n"
                 "Open MT4 and check the smiling faces and the green AutoTrading button.")


if __name__ == "__main__":
    main()
