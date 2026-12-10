#!/usr/bin/env python3
"""Fetch fixtures and standings from football-data.org without exposing the API token."""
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
    {"code": "PL", "name": "Premier League", "standings": True},
    {"code": "PD", "name": "La Liga", "standings": True},
    {"code": "SA", "name": "Serie A", "standings": True},
    {"code": "BL1", "name": "Bundesliga", "standings": True},
    {"code": "FL1", "name": "Ligue 1", "standings": True},
    {"code": "CL", "name": "UEFA Champions League", "standings": False},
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


def fetch_news():
    """Fetch up to ten Persian football headlines from public RSS feeds."""
    feeds = [
        ("سرپوش", "https://www.sarpoosh.com/rss/football.xml"),
        ("سرپوش", "https://www.sarpoosh.com/rss/football-world.xml"),
    ]
    items, seen = [], set()
    for source, url in feeds:
        try:
            req = Request(url, headers={"User-Agent": "BehindThe90Minutes/1.0"})
            with urlopen(req, timeout=20) as response:
                root = ET.fromstring(response.read())
            for node in root.findall(".//item"):
                title = (node.findtext("title") or "").strip()
                link = (node.findtext("link") or "").strip()
                description = (node.findtext("description") or "").strip()
                pub_date = (node.findtext("pubDate") or "").strip()
                if not title or not link or link in seen:
                    continue
                seen.add(link)
                summary = re.sub(r"<[^>]+>", " ", description)
                summary = re.sub(r"\s+", " ", summary).strip()
                try:
                    published = parsedate_to_datetime(pub_date).isoformat() if pub_date else None
                except (TypeError, ValueError):
                    published = None
                items.append({"title": title, "summary": summary[:360], "url": link,
                              "publishedAt": published, "source": source})
        except Exception as exc:
            print(f"News feed unavailable ({url}): {exc}", file=sys.stderr)
    items.sort(key=lambda item: item.get("publishedAt") or "", reverse=True)
    return items[:10]


result = {
    "source": "Football-Data.org",
    "sourceUrl": "https://www.football-data.org/",
    "updatedAt": now.isoformat(),
    "dateFrom": date_from,
    "dateTo": date_to,
    "competitions": [],
    "news": fetch_news(),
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

os.makedirs("data", exist_ok=True)
with open("data/football.json", "w", encoding="utf-8") as file:
    json.dump(result, file, ensure_ascii=False, separators=(",", ":"))

available = sum(1 for c in result["competitions"] if c["matchesAvailable"])
print(f"Saved data/football.json; fixtures available for {available}/{len(COMPETITIONS)} competitions.")
if available == 0:
    print("No competition fixtures could be retrieved; check API plan/token.", file=sys.stderr)
    raise SystemExit(1)
