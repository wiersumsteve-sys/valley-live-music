
import json
import re
import requests
import runpy

from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urlparse

SOURCE = "https://www.themusicvenue.org/calendar"
VENUE = "The Venue"
ADDRESS = "21 S Broadway Ave, Aurora, IL 60505"
TZ = ZoneInfo("America/Chicago")
RADIUS = 15
DAYS_AHEAD = 30


def collect_aurora_events():

    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()

    print("The Venue website:", response.status_code)

    soup = BeautifulSoup(response.text, "html.parser")

    geo = runpy.run_path("update-events.py")

    center = geo["get_zip_center"]()
    coordinates = geo["geocode_address"](ADDRESS)

    if coordinates is None:
        raise RuntimeError("Venue address not verified.")

    distance = geo["distance_miles"](center, coordinates)

    print(f"Venue distance: {distance:.2f} miles")

    if distance > RADIUS:
        return []

    today = datetime.now(TZ).date()

    text = soup.get_text(separator="\n", strip=True)

    pattern = (
        r"(Monday|Tuesday|Wednesday|Thursday|"
        r"Friday|Saturday|Sunday)\s*\n"
        r"(\d{1,2})\s*\n/\s*\n"
        r"(\d{1,2})\s*\n"
        r"([^\n]+)\s*\n"
        r"(\d{1,2}:\d{2}\s*[ap]m)"
    )

    matches = re.findall(pattern, text, re.IGNORECASE)

    print(f"Calendar entries: {len(matches)}")

    links = {}

    for link in soup.select("h2.eventColl-eventInfo a"):

        name = link.get_text(" ", strip=True)
        url = link.get("href", "")

        parsed = urlparse(url)

        if (
            parsed.scheme == "https"
            and parsed.hostname in (
                "www.eventbrite.com",
                "eventbrite.com"
            )
        ):
            links[name.casefold()] = url

    events = []
    seen = set()

    for weekday, month, day, artist, time_text in matches:

        artist = artist.strip()

        if re.search(
            r"film society|film screening|"
            r"private event|comedy|closed|trivia",
            artist,
            re.IGNORECASE
        ):
            print(f"Skipped: {artist}")
            continue

        date = None

        for year in (today.year, today.year + 1):

            try:
                candidate = datetime(
                    year, int(month), int(day)
                ).date()

            except ValueError:
                continue

            if (
                today <= candidate
                <= today + timedelta(days=DAYS_AHEAD)
                and candidate.strftime("%A").casefold()
                == weekday.casefold()
            ):
                date = candidate
                break

        if date is None:
            continue

        try:
            start = datetime.strptime(
                time_text.replace(" ", "").upper(),
                "%I:%M%p"
            )

        except ValueError:
            continue

        time_display = start.strftime(
            "%I:%M %p"
        ).lstrip("0")

        key = (artist.casefold(), date, time_display)

        if key in seen:
            continue

        seen.add(key)

        description = "Live music in downtown Aurora."

        if "big band" in artist.lower():
            description = "Live big band jazz."

        elif "roots & thirds" in artist.lower():
            description = "Live jazz performance."

        elif "tribute" in artist.lower():
            description = "Live tribute concert."

        events.append({
            "venue": VENUE,
            "artist": artist,
            "date": date.isoformat(),
            "time": time_display,
            "description": description,
            "address": ADDRESS,
            "distance": round(distance, 2),
            "website": links.get(
                artist.casefold(), SOURCE
            )
        })

        print(f"Found: {artist} | {date} | {time_display}")

    events.sort(key=lambda event: event["date"])

    return events


if __name__ == "__main__":

    events = collect_aurora_events()

    print(json.dumps(events, indent=2))

    print(f"Collected {len(events)} Aurora events.")

    if not events:
        raise RuntimeError("No Aurora events found.")
