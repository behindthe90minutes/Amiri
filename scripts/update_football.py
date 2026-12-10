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


def get_json(path):
    global last_request
    wait = 6.5 - (time.monotonic() - last_request)
    if wait > 0:
        time.sleep(wait)
    req = Request(
        BASE + path,
        headers={"X-Auth-Token": TOKEN, "User-Agent": "BehindThe90Minutes/1.0"},
    )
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
    payload, error = get_json(f"/competitions/{comp['code']}/matches{query}")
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
        home_name = home.get("shortName") or home.get("name") or "تیم میزبان"
        away_name = away.get("shortName") or away.get("name") or "تیم مهمان"
        teams_text = (home_name + " " + away_name).lower()
        importance = sum(2 for team in important_teams if team in teams_text)
        if competition["code"] == "CL":
            importance += 1
        result_items.append({
            "_importance": importance,
            "title": f"{home_name}  {home_score} - {away_score}  {away_name}",
            "summary": f"نتیجهٔ نهایی مسابقه در {competition['name']}.",
            "publishedAt": match.get("utcDate"),
            "source": "فوتبال‌دیتا",
            "url": result["sourceUrl"],
        })
result_items.sort(
    key=lambda item: (item["_importance"], item.get("publishedAt") or ""),
    reverse=True,
)
result["news"] = [
    {key: value for key, value in item.items() if key != "_importance"}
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
