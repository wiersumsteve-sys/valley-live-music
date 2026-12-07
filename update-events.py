
import json
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

SOURCE = "https://www.stcalliance.org/livemusic"
OUTPUT = Path("music-events.json")
TZ = ZoneInfo("America/Chicago")

# Venue distances must be verified before publication.
# Add verified distances from the center of ZIP 60174 here.
VENUE_DISTANCES = {}

def collect_events():

    response = requests.get(
        SOURCE,
        timeout=30,
        headers={
            "User-Agent": "Valley879-LiveMusic/1.0"
        }
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    lines = [
        line.strip()
        for line in soup.stripped_strings
        if line.strip()
    ]

    today = datetime.now(TZ).date()

    # Identify the date range in the weekly schedule.
    pattern = (
        r"([A-Za-z]+)\s+(\d+)(?:st|nd|rd|th)?"
        r"\s*[-–]\s*"
        r"([A-Za-z]+)\s+(\d+)(?:st|nd|rd|th)?"
    )

    match = re.search(pattern, " ".join(lines))

    if not match:
        raise RuntimeError("Weekly date range not found")

    month, day, end_month, end_day = match.groups()

    candidates = [
        datetime.strptime(
            f"{month} {day} {year}", "%B %d %Y"
        ).date()
        for year in [
            today.year - 1,
            today.year,
            today.year + 1
        ]
    ]

    start = min(
        candidates,
        key=lambda d: abs((d - today).days)
    )

    end = datetime.strptime(
        f"{end_month} {end_day} {start.year}",
        "%B %d %Y"
    ).date()

    if end < start:
        end = end.replace(year=end.year + 1)

    events = []
    event_date = None
    seen = set()

    weekdays = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    for i, line in enumerate(lines):

        if line in weekdays:
            event_date = next(
                (
                    start + timedelta(days=n)
                    for n in range((end - start).days + 1)
                    if (
                        start + timedelta(days=n)
                    ).strftime("%A") == line
                ),
                None
            )

        if not event_date or i < 2:
            continue

        if not re.search(
            r"\bIL\s+60\d{3}\b", line
        ):
            continue

        if i + 1 >= len(lines):
            continue

        artist = lines[i - 2]
        venue = lines[i - 1]
        address = line
        time = lines[i + 1]

        if not re.match(
            r"\d{1,2}:\d{2}\s*[AP]M",
            time,
            re.IGNORECASE
        ):
            continue

        if re.search(
            r"karaoke|DJ dance party",
            artist,
            re.IGNORECASE
        ):
            continue

        if not today <= event_date <= today + timedelta(days=30):
            continue

     distance = VENUE_DISTANCES.get(venue)

print(
    f"Found: {artist} | {venue} | "
    f"{address} | {event_date} | {time}",
    flush=True
)

if distance is None:
    print(f"Distance not verified: {venue}", flush=True)
    continue

if distance > 15:
    print(f"Outside search radius: {venue}", flush=True)
    continue

        key = (artist, venue, event_date.isoformat(), time)

        if key in seen:
            continue

        seen.add(key)

        events.append({
            "venue": venue,
            "artist": artist,
            "date": event_date.isoformat(),
            "time": time,
            "description": "Live music performance.",
            "address": address,
            "distance": distance,
            "website": SOURCE
        })

    events.sort(key=lambda event: event["date"])

    return events


if __name__ == "__main__":

    events = collect_events()

    if not events:
        raise RuntimeError(
            "No verified events collected. "
            "Existing listings have been preserved."
        )

    data = {
        "updated": datetime.now(TZ).isoformat(),
        "events": events
    }

    temporary = OUTPUT.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    temporary.replace(OUTPUT)

    print(f"Collected {len(events)} music events.")
