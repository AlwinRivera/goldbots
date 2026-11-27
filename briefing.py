"""
GoldBots morning briefing (weekdays 6:30 AM PHT) and Saturday checklist (9:00 AM PHT).
Lists today's high-impact US news in Philippine time and what the bots will do.
"""
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

import requests

TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT_ID = os.environ["TG_CHAT_ID"]
PHT = timezone(timedelta(hours=8))


def news_today(day_pht):
    """High-impact USD events from the Forex Factory weekly feed (times are UTC)."""
    try:
        r = requests.get("https://nfs.faireconomy.media/ff_calendar_thisweek.xml", timeout=15)
        r.raise_for_status()
        out = []
        for ev in ET.fromstring(r.content).findall("event"):
            if ev.findtext("country", "") != "USD" or ev.findtext("impact", "") != "High":
                continue
            d, t = ev.findtext("date", ""), ev.findtext("time", "")
            if not d or not t or t in ("All Day", "Tentative"):
                continue
            try:
                when = datetime.strptime(d + " " + t, "%m-%d-%Y %I:%M%p").replace(tzinfo=timezone.utc).astimezone(PHT)
            except ValueError:
                continue
            # the PHT trading day runs 06:00 today to 06:00 tomorrow
            start = day_pht.replace(hour=6, minute=0, second=0, microsecond=0)
            if start <= when < start + timedelta(days=1):
                out.append((when, ev.findtext("title", "")))
        return sorted(out), None
    except Exception as e:
        return [], str(e)


def send(text):
    requests.post("https://api.telegram.org/bot" + TG_TOKEN + "/sendMessage",
                  json={"chat_id": TG_CHAT_ID, "text": text}, timeout=15).raise_for_status()


def weekday_briefing(now):
    events, err = news_today(now)
    lines = ["☀️ GoldBots briefing, " + now.strftime("%a %d %b"),
             "",
             "Today's plan (PHT):",
             "7:05 AM  Asia bots buy (XM + FTMO)",
             "4:00 PM  Asia bots sell",
             "9:30-10:00 PM  breakout bots mark the range",
             "after 10:00 PM  breakout bots may trade, done by 1:00 AM",
             ""]
    if err:
        lines.append("News calendar unavailable today (" + err[:60] + ").")
    elif not events:
        lines.append("No high-impact US news today.")
    else:
        lines.append("High-impact US news:")
        for when, title in events:
            note = ""
            if when.hour == 21 and when.minute == 30:
                note = "  (sets up tonight's breakout range)"
            elif 21 <= when.hour or when.hour < 1:
                note = "  (during the breakout session: bigger moves likely)"
            lines.append(when.strftime("%I:%M %p").lstrip("0") + "  " + title + note)
    lines += ["", "Checklist: laptop on and plugged in, both MT4s open, smiling faces, AutoTrading green."]
    send("\n".join(lines))


def saturday_checklist(now):
    send("\U0001f9f9 GoldBots weekend checklist (" + now.strftime("%d %b") + ")\n\n"
         "1. Restart the laptop once and log in: both MT4s should reopen by themselves.\n"
         "2. Check each MT4: right charts, smiling faces, AutoTrading green.\n"
         "3. XM balance wiped out? Deposit $5 via Skrill before Monday 7 AM.\n"
         "4. XM balance near $100? Withdraw and buy the FTMO challenge.\n"
         "5. Send Claude a screenshot of Account History (XM and FTMO) for the weekly review.\n\n"
         "Markets reopen Monday 7:00 AM PHT.")


def main():
    now = datetime.now(PHT)
    mode = os.environ.get("MODE", "auto")
    if mode == "saturday" or (mode == "auto" and now.weekday() == 5):
        saturday_checklist(now)
    elif now.weekday() <= 4:
        weekday_briefing(now)
    else:
        print("Sunday: no briefing.")


if __name__ == "__main__":
    main()
