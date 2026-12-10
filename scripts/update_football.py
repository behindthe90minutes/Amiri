#!/usr/bin/env python3
"""دریافت برنامه‌ها و جدول‌های فوتبال بدون نمایش کلید دسترسی."""
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

TOKEN = os.environ.get("FOOTBALL_DATA_TOKEN")
if not TOKEN:
    raise SystemExit("Missing FOOTBALL_DATA_TOKEN repository secret")

BASE = "https://api.football-data.org/v4"
COMPETITIONS = [
    {"code": "PL", "name": "لیگ برتر انگلیس", "standings": True},
    {"code": "PD", "name": "لالیگا", "standings": True},
    {"code": "SA", "name": "سری آ", "standings": True},
    {"code": "BL1", "name": "بوندس‌لیگا", "standings": True},
    {"code": "FL1", "name": "لیگ یک فرانسه", "standings": True},
    {"code": "CL", "name": "لیگ قهرمانان اروپا", "standings": False},
]

now = datetime.now(timezone.utc)
date_from = (now - timedelta(days=7)).date().isoformat()
date_to = (now + timedelta(days=14)).date().isoformat()
last_request = 0.0


def get_json(path, unfold_details=False):
    global last_request
    wait = 6.5 - (time.monotonic() - last_request)
    if wait > 0:
        time.sleep(wait)
    headers = {"X-Auth-Token": TOKEN, "User-Agent": "BehindThe90Minutes/1.0"}
    if unfold_details:
        headers.update({
            "X-Unfold-Goals": "true",
            "X-Unfold-Bookings": "true",
        })
    req = Request(BASE + path, headers=headers)
    last_request = time.monotonic()
    try:
        with urlopen(req, timeout=25) as response:
            return json.loads(response.read().decode("utf-8")), None
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        return None, {"status": exc.code, "message": detail}
    except (URLError, TimeoutError, json.JSONDecodeError) as exc:
        return None, {"status": "network_error", "message": str(exc)[:400]}



result = {
    "source": "Football-Data.org",
    "sourceUrl": "https://www.football-data.org/",
    "updatedAt": now.isoformat(),
    "dateFrom": date_from,
    "dateTo": date_to,
    "competitions": [],
    "news": [],
}

for comp in COMPETITIONS:
    entry = {
        "code": comp["code"],
        "name": comp["name"],
        "matches": [],
        "matchesAvailable": False,
        "standings": [],
        "standingsAvailable": False,
        "errors": {},
    }
    query = f"?dateFrom={date_from}&dateTo={date_to}"
    payload, error = get_json(f"/competitions/{comp['code']}/matches{query}", unfold_details=True)
    if payload is not None:
        entry["matches"] = payload.get("matches", [])
        entry["matchesAvailable"] = True
    else:
        entry["errors"]["matches"] = error

    if comp["standings"]:
        payload, error = get_json(f"/competitions/{comp['code']}/standings")
        if payload is not None:
            entry["standings"] = payload.get("standings", [])
            entry["standingsAvailable"] = True
        else:
            entry["errors"]["standings"] = error

    result["competitions"].append(entry)


# Build the ten most important completed-match results for the Persian site.
important_teams = [
    "real madrid", "barcelona", "barça", "manchester city", "man city",
    "manchester united", "man united", "liverpool", "arsenal", "chelsea",
    "tottenham", "bayern", "dortmund", "juventus", "inter", "milan",
    "napoli", "paris saint-germain", "psg", "atletico", "ajax",
]

persian_team_names = {
    "arsenal": "آرسنال", "real madrid": "رئال مادرید", "dortmund": "دورتموند",
    "inter": "اینتر", "barça": "بارسلونا", "barcelona": "بارسلونا",
    "man city": "منچسترسیتی", "manchester city": "منچسترسیتی",
    "tottenham": "تاتنهام", "chelsea": "چلسی", "liverpool": "لیورپول",
    "porto": "پورتو", "aston villa": "استون ویلا", "psg": "پاری‌سن‌ژرمن",
    "bayern": "بایرن مونیخ", "slavia praha": "اسلاویا پراگ",
    "napoli": "ناپولی", "club brugge": "کلوب بروژ",
    "man united": "منچستریونایتد", "manchester united": "منچستریونایتد",
    "rb leipzig": "لایپزیگ", "juventus": "یوونتوس", "milan": "میلان",
    "atletico madrid": "اتلتیکو مادرید", "atlético madrid": "اتلتیکو مادرید",
    "real sociedad": "رئال سوسیداد", "athletic": "اتلتیک بیلبائو",
    "sevilla": "سویا", "villarreal": "ویارئال", "valencia": "والنسیا",
    "bayer leverkusen": "بایر لورکوزن", "leipzig": "لایپزیگ",
    "frankfurt": "آینتراخت فرانکفورت", "monaco": "موناکو",
    "marseille": "مارسی", "lyon": "لیون", "lille": "لیل",
    "ajax": "آژاکس", "psv": "پی‌اس‌وی آیندهوون", "feyenoord": "فاینورد",
    "benfica": "بنفیکا", "sporting cp": "اسپورتینگ", "galatasaray": "گالاتاسرای",
    "celtic": "سلتیک", "newcastle": "نیوکاسل", "brighton": "برایتون",
    "west ham": "وستهم", "nottingham": "ناتینگهام فارست", "everton": "اورتون",
    "fulham": "فولام", "crystal palace": "کریستال پالاس", "bournemouth": "بورنموث",
    "brentford": "برنتفورد", "wolves": "ولورهمپتون", "sunderland": "ساندرلند",
    "bologna": "بولونیا", "roma": "رم", "lazio": "لاتزیو", "atalanta": "آتالانتا",
    "fiorentina": "فیورنتینا", "torino": "تورینو", "udinese": "اودینزه",
    "parma": "پارما", "genoa": "جنوا", "como 1907": "کومو",
    "toulouse": "تولوز", "nice": "نیس", "lens": "لانس", "rennes": "رن",
    "strasbourg": "استراسبورگ", "nantes": "نانت", "auxerre": "اوسر",
}
persian_digits = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
result_items = []
for competition in result["competitions"]:
    for match in competition.get("matches", []):
        if match.get("status") != "FINISHED":
            continue
        score = match.get("score") or {}
        full_time = score.get("fullTime") or score.get("regularTime") or {}
        home_score, away_score = full_time.get("home"), full_time.get("away")
        if home_score is None or away_score is None:
            continue
        home = match.get("homeTeam") or {}
        away = match.get("awayTeam") or {}
        home_raw = home.get("shortName") or home.get("name") or "تیم میزبان"
        away_raw = away.get("shortName") or away.get("name") or "تیم مهمان"
        home_name = persian_team_names.get(home_raw.lower(), home_raw)
        away_name = persian_team_names.get(away_raw.lower(), away_raw)
        teams_text = (home_raw + " " + away_raw).lower()
        importance = sum(2 for team in important_teams if team in teams_text)
        if competition["code"] == "CL":
            importance += 1
        goals_available = "goals" in match
        bookings_available = "bookings" in match
        goal_events = []
        for event in (match.get("goals") or []):
            scorer = event.get("scorer") or {}
            assist = event.get("assist") or {}
            event_team = event.get("team") or {}
            team_name = home_name if event_team.get("id") == home.get("id") else away_name
            minute = event.get("minute")
            injury = event.get("injuryTime")
            minute_text = str(minute) if minute is not None else "?"
            if injury is not None:
                minute_text += f"+{injury}"
            goal_events.append({
                "minute": minute_text.translate(persian_digits),
                "scorer": scorer.get("name") or "نامشخص",
                "team": team_name,
                "assist": assist.get("name") or None,
                "type": event.get("type") or "REGULAR",
            })

        booking_events = []
        for event in (match.get("bookings") or []):
            player = event.get("player") or {}
            event_team = event.get("team") or {}
            team_name = home_name if event_team.get("id") == home.get("id") else away_name
            minute = event.get("minute")
            injury = event.get("injuryTime")
            minute_text = str(minute) if minute is not None else "?"
            if injury is not None:
                minute_text += f"+{injury}"
            card_value = str(event.get("card") or "").upper()
            if card_value in ("YELLOW", "YELLOW_CARD"):
                card_type = "YELLOW"
            elif card_value in ("RED", "YELLOW_RED", "YELLOW_RED_CARD"):
                card_type = "RED" if card_value == "RED" else "YELLOW_RED"
            else:
                card_type = card_value
            booking_events.append({
                "minute": minute_text.translate(persian_digits),
                "player": player.get("name") or "نامشخص",
                "team": team_name,
                "card": card_type,
            })

        yellow_count = sum(1 for event in booking_events if event["card"] == "YELLOW")
        red_count = sum(1 for event in booking_events if event["card"] in ("RED", "YELLOW_RED"))
        summary = (
            f"این دیدار از رقابت‌های {competition['name']} با نتیجهٔ نهایی "
            f"{home_name} {str(home_score).translate(persian_digits)}–"
            f"{str(away_score).translate(persian_digits)} {away_name} به پایان رسید."
        )
        if goals_available:
            if goal_events:
                summary += f" در این مسابقه {str(len(goal_events)).translate(persian_digits)} گل ثبت شد."
            else:
                summary += " در این مسابقه گلی ثبت نشد."
        if bookings_available:
            summary += (
                f" داور {str(yellow_count).translate(persian_digits)} کارت زرد و "
                f"{str(red_count).translate(persian_digits)} کارت قرمز یا اخراج با کارت زرد دوم نشان داد."
            )

        result_items.append({
            "_importance": importance,
            "matchId": match.get("id"),
            "homeName": home_name,
            "awayName": away_name,
            "competitionName": competition["name"],
            "homeScore": home_score,
            "awayScore": away_score,
            "title": f"{home_name}  {str(home_score).translate(persian_digits)}–{str(away_score).translate(persian_digits)}  {away_name}",
            "summary": summary,
            "publishedAt": match.get("utcDate"),
            "goalsAvailable": goals_available,
            "bookingsAvailable": bookings_available,
            "goals": goal_events,
            "bookings": booking_events,
        })
result_items.sort(
    key=lambda item: (item["_importance"], item.get("publishedAt") or ""),
    reverse=True,
)

# Fetch the full Match resource for each selected result. The list resource
# may omit event details even when unfold headers are accepted.
detail_successes = 0
for item in result_items[:10]:
    if item.get("goalsAvailable") and item.get("bookingsAvailable"):
        detail_successes += 1
        continue
    detail_match, detail_error = get_json(
        f"/matches/{item['matchId']}", unfold_details=True
    )
    if detail_match is None:
        continue

    home_detail = detail_match.get("homeTeam") or {}
    away_detail = detail_match.get("awayTeam") or {}
    home_id = home_detail.get("id")
    away_id = away_detail.get("id")

    if "goals" in detail_match:
        item["goalsAvailable"] = True
        item["goals"] = []
        for event in (detail_match.get("goals") or []):
            scorer = event.get("scorer") or {}
            assist = event.get("assist") or {}
            event_team = event.get("team") or {}
            if event_team.get("id") == home_id:
                event_team_name = item["homeName"]
            elif event_team.get("id") == away_id:
                event_team_name = item["awayName"]
            else:
                event_team_name = event_team.get("name") or "تیم نامشخص"
            minute = event.get("minute")
            injury = event.get("injuryTime")
            minute_text = str(minute) if minute is not None else "?"
            if injury is not None:
                minute_text += f"+{injury}"
            item["goals"].append({
                "minute": minute_text.translate(persian_digits),
                "scorer": scorer.get("name") or "نامشخص",
                "team": event_team_name,
                "assist": assist.get("name") or None,
                "type": event.get("type") or "REGULAR",
            })

    if "bookings" in detail_match:
        item["bookingsAvailable"] = True
        item["bookings"] = []
        for event in (detail_match.get("bookings") or []):
            player = event.get("player") or {}
            event_team = event.get("team") or {}
            if event_team.get("id") == home_id:
                event_team_name = item["homeName"]
            elif event_team.get("id") == away_id:
                event_team_name = item["awayName"]
            else:
                event_team_name = event_team.get("name") or "تیم نامشخص"
            minute = event.get("minute")
            injury = event.get("injuryTime")
            minute_text = str(minute) if minute is not None else "?"
            if injury is not None:
                minute_text += f"+{injury}"
            card_value = str(event.get("card") or "").upper()
            if card_value in ("YELLOW", "YELLOW_CARD"):
                card_type = "YELLOW"
            elif card_value in ("RED", "YELLOW_RED", "YELLOW_RED_CARD"):
                card_type = "RED" if card_value == "RED" else "YELLOW_RED"
            else:
                card_type = card_value
            item["bookings"].append({
                "minute": minute_text.translate(persian_digits),
                "player": player.get("name") or "نامشخص",
                "team": event_team_name,
                "card": card_type,
            })

    summary = (
        f"این دیدار از رقابت‌های {item['competitionName']} با نتیجهٔ نهایی "
        f"{item['homeName']} {str(item['homeScore']).translate(persian_digits)}–"
        f"{str(item['awayScore']).translate(persian_digits)} {item['awayName']} به پایان رسید."
    )
    if item.get("goalsAvailable"):
        count = len(item.get("goals") or [])
        summary += (
            f" در این مسابقه {str(count).translate(persian_digits)} گل ثبت شد."
            if count else " در این مسابقه گلی ثبت نشد."
        )
    if item.get("bookingsAvailable"):
        yellow_count = sum(1 for event in item.get("bookings", []) if event["card"] == "YELLOW")
        red_count = sum(1 for event in item.get("bookings", []) if event["card"] in ("RED", "YELLOW_RED"))
        summary += (
            f" داور {str(yellow_count).translate(persian_digits)} کارت زرد و "
            f"{str(red_count).translate(persian_digits)} کارت قرمز یا اخراج با کارت زرد دوم نشان داد."
        )
    item["summary"] = summary
    if item.get("goalsAvailable") or item.get("bookingsAvailable"):
        detail_successes += 1

print(f"Full match details available for {detail_successes}/{min(10, len(result_items))} selected results.")
result["news"] = [
    {
        key: value for key, value in item.items()
        if key not in (
            "_importance", "homeName", "awayName", "competitionName",
            "homeScore", "awayScore",
        )
    }
    for item in result_items[:10]
]

os.makedirs("data", exist_ok=True)
with open("data/football.json", "w", encoding="utf-8") as file:
    json.dump(result, file, ensure_ascii=False, separators=(",", ":"))

available = sum(1 for c in result["competitions"] if c["matchesAvailable"])
print(f"Saved data/football.json; fixtures available for {available}/{len(COMPETITIONS)} competitions.")
if available == 0:
    print("No competition fixtures could be retrieved; بررسی دسترسی سرویس دریافت داده‌ها.", file=sys.stderr)
    raise SystemExit(1)

# Run daily and on script changes; generated match cards remain Persian.
