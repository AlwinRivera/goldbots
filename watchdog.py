"""
GoldBots offline alarm.

The MT4 bots on the laptop check in every 5 minutes by writing "hb <unix time> <ACCOUNT>"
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


def in_trading_hours(name, now_pht):
    """Bot hours in PHT.
    XM: weekdays 06:55-16:10 (Asia drift) and 21:20-01:10 (ORB).
    FTMO: daily breakout, weekdays 07:55 until 05:10 the next morning."""
    wd, hm = now_pht.weekday(), now_pht.hour * 60 + now_pht.minute
    if name == "FTMO":
        if wd <= 4 and hm >= 7 * 60 + 55:
            return True
        return 1 <= wd <= 5 and hm <= 5 * 60 + 10  # early morning belongs to the previous weekday
    if wd <= 4 and (6 * 60 + 55 <= hm <= 16 * 60 + 10 or hm >= 21 * 60 + 20):
        return True
    if 1 <= wd <= 5 and hm <= 70:  # 00:00-01:10 belongs to the previous weekday's night session
        return True
    return False


def tg(method, **kw):
    """Telegram call with 3 tries: a dropped connection should not crash the alarm."""
    for attempt in range(3):
        try:
            r = (requests.get if method.startswith("get") else requests.post)(
                "https://api.telegram.org/bot" + TG_TOKEN + "/" + method, timeout=15, **kw)
            r.raise_for_status()
            return r
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(5)


def last_checkin(lang):
    r = tg("getMyShortDescription", params={"language_code": lang})
    text = r.json().get("result", {}).get("short_description", "")
    parts = text.split()
    if len(parts) >= 2 and parts[0] == "hb" and parts[1].isdigit():
        return int(parts[1]), " ".join(parts[3:])  # extra: "b=<balance> e=<equity> o=<open trades>"
    return None, ""


def send(text):
    tg("sendMessage", json={"chat_id": TG_CHAT_ID, "text": text})


def main():
    now = time.time()
    now_pht = datetime.now(PHT)
    force = os.environ.get("FORCE") == "1"
    for name, lang in ACCOUNTS.items():
        if not force and not in_trading_hours(name, now_pht):
            print(name + ": outside bot hours (" + now_pht.strftime("%a %H:%M PHT") + "), skipping.")
            continue
        t, extra = last_checkin(lang)
        if t is None:
            print(name + ": no check-in recorded yet (bots not set up for alerts?), skipping.")
            continue
        mins = int((now - t) / 60)
        print(name + ": last check-in " + str(mins) + " min ago" + ("  " + extra if extra else ""))
        if mins < STALE_MIN:
            continue
        # Alert on first detection, then about once an hour while it stays down
        if mins < STALE_MIN + 15 or (mins % 60) < 15:
            send("⚠️ " + name + " MT4 has not checked in for " + str(mins) + " minutes (" +
                 now_pht.strftime("%a %I:%M %p") + " PHT).\n"
                 "Likely: laptop off/asleep, MT4 closed, internet or broker down, or AutoTrading switched off.\n"
                 "Open MT4 and check the smiling faces and the green AutoTrading button.")


if __name__ == "__main__":
    main()
