"""Writes site/schedule.json: upcoming Seahawks and Mariners games as [start, opponent, home, time known, game ID]."""
import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
NFL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/sea/schedule?seasontype={}"
MLB = ("https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId=136&hydrate=team&startDate={}&endDate={}"
       "&gameType=R,F,D,L,W")
MARINERS = 136


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": "team-schedule"}), timeout=30) as response:
        return json.load(response)


def parse(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def unset(day):
    # Evening keeps the right date in Seattle and sorts after the first game of a doubleheader.
    return datetime(day.year, day.month, day.day, 20, tzinfo=EASTERN)


def nfl():
    for season_type in (2, 3):
        for event in fetch(NFL.format(season_type))["events"]:
            game = event["competitions"][0]
            if game["status"]["type"]["name"] in ("STATUS_POSTPONED", "STATUS_CANCELED"):
                continue
            sides = {team["team"]["abbreviation"]: team for team in game["competitors"]}
            home = sides.pop("SEA")["homeAway"] == "home"
            start, known = parse(event["date"]), game["timeValid"]
            opponent, team = next(iter(sides.items()))
            yield (start if known else unset(start.astimezone(EASTERN))), opponent, home, known, event["id"], team["id"]


def mlb():
    today = datetime.now(EASTERN).date()
    for day in fetch(MLB.format(today - timedelta(days=1), today + timedelta(days=21)))["dates"]:
        for game in day["games"]:
            if game["status"]["detailedState"].startswith(("Postponed", "Cancelled", "Canceled")):
                continue
            home = game["teams"]["home"]["team"].get("id") == MARINERS
            opponent = game["teams"]["away" if home else "home"]["team"].get("abbreviation", "TBD")
            known = not game["status"].get("startTimeTBD", False)
            start = parse(game["gameDate"]) if known else unset(parse(game["officialDate"]))
            yield start, opponent, home, known, str(game["gamePk"])


def upcoming(games, count):
    cutoff = time.time() - 4 * 3600
    rows = sorted([int(start.timestamp()), *rest] for start, *rest in games)
    return [row for row in rows if row[0] > cutoff][:count]


if __name__ == "__main__":
    schedule = {
        # Changes daily on purpose: GitHub disables scheduled jobs after 60 days without a commit.
        "updated": datetime.now(timezone.utc).date().isoformat(),
        "nfl": upcoming(nfl(), 5),
        "mlb": upcoming(mlb(), 12),
    }
    path = Path("site/schedule.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(schedule, separators=(",", ":")) + "\n", encoding="utf-8")
