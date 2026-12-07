
import json
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Chicago")

SOURCE = "https://www.evenflowmusic.com/calendar"

def find_events(data):
    if isinstance(data, dict):
        if data.get("@type") in ("Event", "MusicEvent"):
            yield data

        for value in data.values():
            yield from find_events(value)

    elif isinstance(data, list):
        for item in data:
            yield from find_events(item)


def collect_regional_events():

    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    today = datetime.now(TZ).date()
    events = []
    seen = set()

    for script in soup.find_all(
        "script", type="application/ld+json"
    ):

        try:
            data = json.loads(script.get_text())
        except ValueError:
            continue

        for event in find_events(data):

            artist = event.get("name", "").strip()

            if not artist:
                continue

            if re.search(
                r"karaoke|closed|DJ night|private event",
                artist,
                re.IGNORECASE
            ):
                continue

            try:
                start = datetime.fromisoformat(
                    event["startDate"].replace(
                        "Z", "+00:00"
                    )
                )

                if start.tzinfo is None:
                    start = start.replace(tzinfo=TZ)

                start = start.astimezone(TZ)

            except (KeyError, ValueError):
                continue

            if not (
                today <= start.date()
                <= today + timedelta(days=30)
            ):
                continue

            key = (artist, start.isoformat())

            if key in seen:
                continue

            seen.add(key)

            events.append({
                "venue": "EvenFlow Music & Spirits",
                "artist": artist,
                "date": start.date().isoformat(),
                "time": start.strftime("%I:%M %p").lstrip("0"),
                "description": "Live music in downtown Geneva.",
                "address": "302 W State St, Geneva, IL 60134",
                "website": event.get("url", SOURCE)
            })

    return events


if __name__ == "__main__":

    events = collect_regional_events()

    print(json.dumps(events, indent=2))

    print(f"Collected {len(events)} regional events.")

    if not events:
        raise RuntimeError("No regional events found.")
