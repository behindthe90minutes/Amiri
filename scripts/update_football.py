#!/usr/bin/env python3
# Refresh trigger: manual refresh 2 — 2026-12-11
"""دریافت برنامه‌ها و جدول‌های فوتبال بدون نمایش کلید دسترسی."""
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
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


PLAYER_LEADER_PAGES = [
    {"code": "PL", "name": "لیگ برتر انگلیس", "url": "https://forepitch.com/football/premier-league/players/"},
    {"code": "PD", "name": "لالیگا", "url": "https://forepitch.com/football/la-liga/players/"},
    {"code": "SA", "name": "سری آ", "url": "https://forepitch.com/football/serie-a/players/"},
    {"code": "BL1", "name": "بوندس‌لیگا", "url": "https://forepitch.com/football/bundesliga/players/"},
    {"code": "FL1", "name": "لیگ یک فرانسه", "url": "https://forepitch.com/football/ligue-1/players/"},
    {"code": "CL", "name": "لیگ قهرمانان اروپا", "url": "https://forepitch.com/football/champions-league/players/"},
]

PLAYER_NAME_FA = {
    "Erling Haaland": "ارلینگ هالند", "Dominic Calvert-Lewin": "دومینیک کالورت‌لوین",
    "Thierno Barry": "تیِرنو باری", "Alexander Isak": "الکساندر ایساک",
    "Evanilson": "اوانلیسون", "Declan Rice": "دکلان رایس", "Florian Wirtz": "فلوریان ویرتز",
    "Raphinha": "رافینیا", "Kylian Mbappé": "کیلیان امباپه", "Lamine Yamal": "لامین یامال",
    "Yassir Zabiri": "یاسیر زبیری", "Javi Hernández": "خابی هرناندز",
    "Alberto Moleiro": "آلبرتو مولیرو", "A. Moleiro": "آلبرتو مولیرو",
    "Arda Güler": "آردا گولر", "Julián Álvarez": "خولیان آلوارز", "J.alvarez": "خولیان آلوارز",
    "Fermín López": "فرمین لوپس", "Fermin": "فرمین لوپس",
    "Donyell Malen": "دونیل مالن", "Gustavo Varela": "گوستاوو وارلا",
    "Marcus Thuram": "مارکوس تورام", "Nikola Krstović": "نیکولا کرستوویچ",
    "Mattia Zaccagni": "ماتیا زاکانی", "Nicola Zalewski": "نیکولا زالفسکی",
    "Adrien Rabiot": "آدرین رابیو", "Andy Diouf": "اندی دیوف",
    "Patrik Schick": "پاتریک شیک", "Niclas Füllkrug": "نیکلاس فولکروگ",
    "Phillip Tietz": "فیلیپ تییتس", "Harry Kane": "هری کین",
    "Antonio Nusa": "آنتونیو نوسا", "Marco Grüll": "مارکو گرویل",
    "Fabian Rieder": "فابیان ریدر", "Estéban Lepaul": "استبان لوپول",
    "Lassine Sinayoko": "لاسین سینایوکو", "Amine Gouiri": "امین گویری",
    "Elye Wahi": "الیه وهی", "Florian Thauvin": "فلوریان تاووین",
    "Cristian Cásseres": "کریستیان کاسرس", "Nico Paz": "نیکو پاز",
    "Tasos Douvikas": "تاسوس دوویکاس", "Anastasios Douvikas": "تاسوس دوویکاس",
    "Luis Suárez": "لوئیس سوارز", "Nicolò Tresoldi": "نیکولو تریسولدی",
    "Brahim Díaz": "براهیم دیاز", "Carlos Forbs": "کارلوس فوربس",
    "Zlatko Tripić": "زلاتکو تریپیچ", "Ousmane Dembélé": "عثمان دمبله",
    "Bruno Fernandes": "برونو فرناندز", "Michael Olise": "مایکل اولیسه",
    "Younes Ebnoutalib": "یونس ابن‌طالب", "Nicola Füllkrug": "نیکلاس فولکروگ",

    "Raphinha": "رافینیا", "Kylian Mbappé": "کیلیان امباپه", "Lamine Yamal": "لامین یامال",
    "Yassir Zabiri": "یاسیر زبیری", "Javi Hernández": "خابی هرناندز", "Fermín López": "فرمین لوپس",
    "Arda Güler": "آردا گولر", "Julián Álvarez": "خولیان آلوارز", "Alberto Moleiro": "آلبرتو مولیرو",
    "Donyell Malen": "دونیل مالن", "Gustavo Varela": "گوستاوو وارلا", "Marcus Thuram": "مارکوس تورام",
    "Nikola Krstović": "نیکولا کرستوویچ", "Mattia Zaccagni": "ماتیا زاکانی",
    "Nicola Zalewski": "نیکولا زالفسکی", "Adrien Rabiot": "آدرین رابیو", "Andy Diouf": "اندی دیوف",
    "Patrik Schick": "پاتریک شیک", "Niclas Füllkrug": "نیکلاس فولکروگ", "Phillip Tietz": "فیلیپ تییتس",
    "Michael Olise": "مایکل اولیسه", "Antonio Nusa": "آنتونیو نوسا", "Fabian Rieder": "فابیان ریدر",
    "Marco Grüll": "مارکو گرویل", "Estéban Lepaul": "استبان لوپول", "Lassine Sinayoko": "لاسین سینایوکو",
    "Amine Gouiri": "امین گویری", "Elye Wahi": "الیه وهی", "Florian Thauvin": "فلوریان تاووین",
    "Cristian Cásseres": "کریستیان کاسرس", "Anastasios Douvikas": "تاسوس دوویکاس",
    "Luis Suárez": "لوئیس سوارز", "Nico Paz": "نیکو پاز", "Zlatko Tripić": "زلاتکو تریپیچ",
    "Carlos Forbs": "کارلوس فوربس", "Brahim Díaz": "براهیم دیاز", "Younes Ebnoutalib": "یونس ابن‌طالب",
    "Evanilson": "اوانلیسون", "Declan Rice": "دکلان رایس", "Florian Wirtz": "فلوریان ویرتز",
    "Bruno Fernandes": "برونو فرناندز", "Javi Hernández": "خابی هرناندز",
}

TEAM_NAME_FA = {
    "Manchester City": "منچسترسیتی", "Leeds United": "لیدز یونایتد",
    "Everton": "اورتون", "Liverpool": "لیورپول", "Arsenal": "آرسنال",
    "AFC Bournemouth": "بورنموث", "Barcelona": "بارسلونا",
    "Real Madrid": "رئال مادرید", "Racing Santander": "راسینگ سانتاندر",
    "Racing de Santander": "راسینگ سانتاندر", "Espanyol": "اسپانیول",
    "Villarreal": "ویارئال", "Atlético Madrid": "اتلتیکو مادرید",
    "Atletico Madrid": "اتلتیکو مادرید", "Roma": "رم", "Monza": "مونتزا",
    "Inter": "اینتر", "Atalanta": "آتالانتا", "Lazio": "لاتزیو",
    "Milan": "میلان", "Bayer Leverkusen": "بایر لورکوزن",
    "Werder Bremen": "وردربرمن", "Mainz 05": "ماینتس",
    "Bayern München": "بایرن مونیخ", "RB Leipzig": "لایپزیگ",
    "Rennes": "رن", "Paris FC": "پاری اف‌سی", "Marseille": "مارسی",
    "Nice": "نیس", "Lens": "لانس", "Toulouse": "تولوز",
    "Como": "کومو", "Sporting CP": "اسپورتینگ", "Club Brugge": "کلوب بروژ",
    "Viking": "وایکینگ",

    "Osasuna": "اوساسونا", "Frosinone": "فروزینونه", "Augsburg": "آگزبورگ",
    "Eintracht Frankfurt": "آینتراخت فرانکفورت", "Racing Santander": "راسینگ سانتاندر",
    "Racing de Santander": "راسینگ سانتاندر", "Bayer Leverkusen": "بایر لورکوزن",
    "Freiburg": "فرایبورگ", "Borussia Dortmund": "بوروسیا دورتموند", "Werder Bremen": "وردربرمن",
    "Mainz 05": "ماینتس", "Bayern München": "بایرن مونیخ", "RB Leipzig": "لایپزیگ",
    "VfB Stuttgart": "اشتوتگارت", "1. FC Köln": "کلن", "Paderborn": "پادربورن",
    "Paris Saint-Germain": "پاری‌سن‌ژرمن", "Auxerre": "اوسر", "Brest": "برست",
    "Le Mans": "لو مان", "Angers": "آنژه", "Le Havre": "لو آور", "Strasbourg": "استراسبورگ",
    "Monaco": "موناکو", "Lyon": "لیون", "Chelsea": "چلسی", "Hull City": "هال سیتی",
    "Newcastle United": "نیوکاسل", "Brighton & Hove Albion": "برایتون", "Coventry City": "کاونتری",
    "Fulham": "فولام", "Brentford": "برنتفورد", "Manchester United": "منچستریونایتد",
    "Aston Villa": "استون ویلا", "Sporting CP": "اسپورتینگ", "Como": "کومو",
    "Club Brugge": "کلوب بروژ", "Viking": "وایکینگ", "Lens": "لانس", "Nice": "نیس",
    "Toulouse": "تولوز", "Rennes": "رن", "Paris FC": "پاری اف‌سی", "Marseille": "مارسی",
    "Lazio": "لاتزیو", "Roma": "رم", "Monza": "مونتزا", "Inter": "اینتر",
    "Atalanta": "آتالانتا", "Milan": "میلان", "Everton": "اورتون", "Leeds United": "لیدز یونایتد",
    "Liverpool": "لیورپول", "Arsenal": "آرسنال", "Barcelona": "بارسلونا", "Real Madrid": "رئال مادرید",
}

PLAYER_LEADER_FALLBACK_DATES = {code: "2026-12-07" for code in ("PL", "PD", "SA", "BL1", "FL1", "CL")}

PLAYER_LEADERS_SEED = {
    "season": "2026/27",
    "updatedAt": "2026-12-11T00:00:00+00:00",
    "source": "Forepitch",
    "competitions": [
        {
            "code": "PL", "name": "لیگ برتر انگلیس", "source": "Forepitch",
            "sourceUrl": "https://forepitch.com/football/premier-league/players/",
            "statsUpdatedAt": "2026-12-10",
            "topScorers": [
                {"name": "ارلینگ هالند", "team": "منچسترسیتی", "goals": 12, "appearances": 14},
                {"name": "دومینیک کالورت‌لوین", "team": "لیدز یونایتد", "goals": 8, "appearances": 14},
                {"name": "تیِرنو باری", "team": "اورتون", "goals": 7, "appearances": 14},
                {"name": "الکساندر ایساک", "team": "لیورپول", "goals": 7, "appearances": 13},
            ],
            "topAssists": [
                {"name": "دکلان رایس", "team": "آرسنال", "assists": 6, "appearances": 13},
                {"name": "اوانلیسون", "team": "بورنموث", "assists": 5, "goals": 6, "appearances": 14},
                {"name": "فلوریان ویرتز", "team": "لیورپول", "assists": 5, "goals": 3, "appearances": 14},
            ],
        },
        {
            "code": "PD", "name": "لالیگا", "source": "Forepitch",
            "sourceUrl": "https://forepitch.com/football/la-liga/players/",
            "statsUpdatedAt": "2026-12-10",
            "topScorers": [
                {"name": "رافینیا", "team": "بارسلونا", "goals": 21, "appearances": 15},
                {"name": "کیلیان امباپه", "team": "رئال مادرید", "goals": 14, "appearances": 16},
                {"name": "لامین یامال", "team": "بارسلونا", "goals": 12, "appearances": 15},
                {"name": "یاسیر زبیری", "team": "راسینگ سانتاندر", "goals": 12, "appearances": 15},
            ],
            "topAssists": [
                {"name": "لامین یامال", "team": "بارسلونا", "assists": 11, "appearances": 15},
                {"name": "خابی هرناندز", "team": "اسپانیول", "assists": 7, "appearances": 15},
                {"name": "آلبرتو مولیرو", "team": "ویارئال", "assists": 6, "appearances": 15},
                {"name": "آردا گولر", "team": "رئال مادرید", "assists": 6, "appearances": 16},
                {"name": "خولیان آلوارز", "team": "اتلتیکو مادرید", "assists": 6, "appearances": 12},
                {"name": "فرمین لوپس", "team": "بارسلونا", "assists": 6, "appearances": 13},
            ],
        },
        {
            "code": "SA", "name": "سری آ", "source": "Forepitch",
            "sourceUrl": "https://forepitch.com/football/serie-a/players/",
            "statsUpdatedAt": "2026-12-10",
            "topScorers": [
                {"name": "دونیل مالن", "team": "رم", "goals": 13, "appearances": 13},
                {"name": "گوستاوو وارلا", "team": "مونتزا", "goals": 12, "appearances": 13},
                {"name": "مارکوس تورام", "team": "اینتر", "goals": 9, "appearances": 13},
                {"name": "نیکولا کرستوویچ", "team": "آتالانتا", "goals": 9, "appearances": 14},
            ],
            "topAssists": [
                {"name": "ماتیا زاکانی", "team": "لاتزیو", "assists": 7, "appearances": 12},
                {"name": "نیکولا زالفسکی", "team": "آتالانتا", "assists": 7, "appearances": 12},
                {"name": "آدرین رابیو", "team": "میلان", "assists": 6, "appearances": 12},
                {"name": "اندی دیوف", "team": "اینتر", "assists": 6, "appearances": 12},
            ],
        },
        {
            "code": "BL1", "name": "بوندس‌لیگا", "source": "Forepitch / Bundesliga",
            "sourceUrl": "https://www.bundesliga.com/en/bundesliga/stats/players/",
            "statsUpdatedAt": "2026-12-11",
            "topScorers": [
                {"name": "پاتریک شیک", "team": "بایر لورکوزن", "goals": 13, "appearances": 12},
                {"name": "نیکلاس فولکروگ", "team": "وردربرمن", "goals": 11, "appearances": 12},
                {"name": "فیلیپ تییتس", "team": "ماینتس", "goals": 8, "appearances": 12},
            ],
            "topAssists": [
                {"name": "هری کین", "team": "بایرن مونیخ", "assists": 7},
                {"name": "آنتونیو نوسا", "team": "لایپزیگ", "assists": 7},
                {"name": "مارکو گرویل", "team": "وردربرمن", "assists": 6, "appearances": 10},
            ],
        },
        {
            "code": "FL1", "name": "لیگ یک فرانسه", "source": "Forepitch",
            "sourceUrl": "https://forepitch.com/football/ligue-1/players/",
            "statsUpdatedAt": "2026-12-11",
            "topScorers": [
                {"name": "استبان لوپول", "team": "رن", "goals": 11, "appearances": 10},
                {"name": "لاسین سینایوکو", "team": "پاری اف‌سی", "goals": 9, "appearances": 12},
                {"name": "امین گویری", "team": "مارسی", "goals": 9, "appearances": 13},
                {"name": "الیه وهی", "team": "نیس", "goals": 9, "appearances": 12},
            ],
            "topAssists": [
                {"name": "فلوریان تاووین", "team": "لانس", "assists": 9, "appearances": 13},
                {"name": "کریستیان کاسرس", "team": "تولوز", "assists": 6, "appearances": 13},
                {"name": "لاسین سینایوکو", "team": "پاری اف‌سی", "assists": 5, "appearances": 12},
                {"name": "امین گویری", "team": "مارسی", "assists": 4, "appearances": 13},
            ],
        },
        {
            "code": "CL", "name": "لیگ قهرمانان اروپا", "source": "Forepitch / UEFA",
            "sourceUrl": "https://www.uefa.com/uefachampionsleague/news/02a9-218f8e669a0a-debba167a199-1000--champions-league-top-scorer-kylian-mbappe-leads-erling-haal/",
            "statsUpdatedAt": "2026-12-09",
            "topScorers": [
                {"name": "کیلیان امباپه", "team": "رئال مادرید", "goals": 8, "appearances": 6},
                {"name": "تاسوس دوویکاس", "team": "کومو", "goals": 6, "appearances": 6},
                {"name": "ارلینگ هالند", "team": "منچسترسیتی", "goals": 6, "appearances": 5},
                {"name": "لوئیس سوارز", "team": "اسپورتینگ", "goals": 6, "appearances": 6},
                {"name": "نیکولو تریسولدی", "team": "کلوب بروژ", "goals": 6, "appearances": 6},
            ],
            "topAssists": [
                {"name": "نیکو پاز", "team": "کومو", "assists": 5},
                {"name": "آردا گولر", "team": "رئال مادرید", "assists": 5},
                {"name": "براهیم دیاز", "team": "رئال مادرید", "assists": 4},
                {"name": "کارلوس فوربس", "team": "کلوب بروژ", "assists": 4},
                {"name": "زلاتکو تریپیچ", "team": "وایکینگ", "assists": 4},
                {"name": "لامین یامال", "team": "بارسلونا", "assists": 4},
            ],
        },
    ],
}

class StatsTableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.table_depth = 0
        self.current_table = None
        self.current_row = None
        self.current_cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            if self.table_depth == 0:
                self.current_table = []
            self.table_depth += 1
        elif self.table_depth and tag == "tr" and self.current_row is None:
            self.current_row = []
        elif self.table_depth and tag in ("td", "th") and self.current_row is not None:
            self.current_cell = []

    def handle_data(self, data):
        if self.current_cell is not None:
            self.current_cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.current_cell is not None and self.current_row is not None:
            self.current_row.append(" ".join(" ".join(self.current_cell).split()))
            self.current_cell = None
        elif tag == "tr" and self.current_row is not None:
            if self.current_row and any(self.current_row):
                self.current_table.append(self.current_row)
            self.current_row = None
        elif tag == "table" and self.table_depth:
            self.table_depth -= 1
            if self.table_depth == 0 and self.current_table is not None:
                self.tables.append(self.current_table)
                self.current_table = None


def _stat_int(value):
    match = re.search(r"\d+", str(value or ""))
    return int(match.group()) if match else None


def parse_player_stats_page(page_html):
    parser = StatsTableParser()
    parser.feed(page_html)
    top_scorers, top_assists = [], []
    combined_rows = []
    for table in parser.tables:
        header_index = None
        player_idx = goals_idx = assists_idx = team_idx = apps_idx = None
        for ri, row in enumerate(table[:4]):
            labels = [re.sub(r"[^a-z]", "", cell.lower()) for cell in row]
            p = next((i for i, label in enumerate(labels) if label in ("player", "players", "name")), None)
            g = next((i for i, label in enumerate(labels) if label in ("goals", "goal", "g")), None)
            a = next((i for i, label in enumerate(labels) if label in ("assists", "assist", "a")), None)
            if p is not None and g is not None and a is not None:
                header_index, player_idx, goals_idx, assists_idx = ri, p, g, a
                team_idx = next((i for i, label in enumerate(labels) if label in ("team", "club")), None)
                apps_idx = next((i for i, label in enumerate(labels) if label in ("apps", "appearances", "played")), None)
                break
        if header_index is None:
            continue
        rows = []
        for row in table[header_index + 1:]:
            if max(player_idx, goals_idx, assists_idx) >= len(row):
                continue
            raw_name = row[player_idx].strip()
            if not raw_name or raw_name.lower() in ("player", "players"):
                continue
            player_name, embedded_team = _split_player_team(raw_name)
            raw_team = row[team_idx].split("·")[0].strip() if team_idx is not None and team_idx < len(row) else embedded_team
            goals = _stat_int(row[goals_idx])
            assists = _stat_int(row[assists_idx])
            appearances = _stat_int(row[apps_idx]) if apps_idx is not None and apps_idx < len(row) else None
            if goals is None or assists is None:
                continue
            item = {
                "name": player_name,
                "team": TEAM_NAME_FA.get(raw_team, raw_team),
                "goals": goals,
                "assists": assists,
            }
            if appearances is not None:
                item["appearances"] = appearances
            rows.append(item)
        if not rows:
            continue
        combined_rows = rows
        if assists_idx < goals_idx:
            top_assists = sorted(rows, key=lambda x: (x["assists"], x["goals"]), reverse=True)[:6]
        else:
            top_scorers = sorted(rows, key=lambda x: (x["goals"], x["assists"]), reverse=True)[:6]
    if not top_assists and combined_rows:
        top_assists = sorted(combined_rows, key=lambda x: (x["assists"], x["goals"]), reverse=True)[:6]
    return top_scorers, top_assists


def _source_updated_date(page_html, fallback=None):
    visible_text = re.sub(r"<[^>]+>", " ", page_html)
    visible_text = re.sub(r"\s+", " ", visible_text)
    match = re.search(r"updated\s+(\d{1,2}\s+[A-Za-z]+\s+\d{4})", visible_text, re.I)
    if not match:
        return fallback
    try:
        return datetime.strptime(match.group(1), "%d %B %Y").date().isoformat()
    except ValueError:
        return fallback


def _split_player_team(raw_name):
    combined = str(raw_name or "").strip()
    base = combined.split("·", 1)[0].strip()
    for english_name in sorted(PLAYER_NAME_FA, key=len, reverse=True):
        if base.casefold().startswith(english_name.casefold()):
            remainder = base[len(english_name):].strip(" -—|")
            return PLAYER_NAME_FA[english_name], TEAM_NAME_FA.get(remainder, remainder)
    return PLAYER_NAME_FA.get(base, base), ""




def load_existing_player_leaders():
    try:
        with open("data/football.json", encoding="utf-8") as file:
            return json.load(file).get("playerLeaders")
    except (OSError, json.JSONDecodeError, AttributeError):
        return None


def refresh_player_leaders(existing):
    if not existing:
        existing = json.loads(json.dumps(PLAYER_LEADERS_SEED, ensure_ascii=False))
    entries = {item.get("code"): item for item in existing.get("competitions", [])}
    refreshed = 0
    for page in PLAYER_LEADER_PAGES:
        try:
            request = Request(page["url"], headers={
                "User-Agent": "Mozilla/5.0 (compatible; BehindThe90Minutes/1.0)",
                "Accept": "text/html,application/xhtml+xml",
            })
            with urlopen(request, timeout=20) as response:
                page_html = response.read().decode("utf-8", "replace")
            scorers, assists = parse_player_stats_page(page_html)
            if len(scorers) < 3 or len(assists) < 3:
                print(f"Player leaders fallback retained for {page['code']}: no complete public table.")
                continue
            previous = entries.get(page["code"], {})
            source_date = _source_updated_date(page_html, PLAYER_LEADER_FALLBACK_DATES[page["code"]])
            entries[page["code"]] = {
                "code": page["code"],
                "name": page["name"],
                "source": "Forepitch",
                "sourceUrl": page["url"],
                "statsUpdatedAt": source_date,
                "topScorers": scorers,
                "topAssists": assists,
            }
            refreshed += 1
        except (HTTPError, URLError, TimeoutError, UnicodeDecodeError) as exc:
            print(f"Player leaders fallback retained for {page['code']}: {str(exc)[:180]}")
    existing["competitions"] = [
        entries.get(page["code"], next((item for item in PLAYER_LEADERS_SEED["competitions"] if item["code"] == page["code"]), {}))
        for page in PLAYER_LEADER_PAGES
    ]
    if refreshed:
        existing["updatedAt"] = datetime.now(timezone.utc).isoformat()
    print(f"Player leaderboards refreshed from public stats pages: {refreshed}/{len(PLAYER_LEADER_PAGES)}.")
    return existing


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
    "playerLeaders": refresh_player_leaders(load_existing_player_leaders()),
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
                "scorer": PLAYER_NAME_FA.get(scorer.get("name") or "", scorer.get("name") or "نامشخص"),
                "team": team_name,
                "assist": PLAYER_NAME_FA.get(assist.get("name") or "", assist.get("name") or None),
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

# Run daily and on script changes; generated match cards remain Persian.
