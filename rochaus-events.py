
import json
import re
import requests
import runpy

from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse

SOURCE = "https://rochaus.com/shows-tickets/"
VENUE = "RocHaus"
ADDRESS = "96 W Main Street, West Dundee, IL 60118"
TZ = ZoneInfo("America/Chicago")
RADIUS = 15
DAYS_AHEAD = 30


def collect_rochaus_events():

    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()

    print("RocHaus website:", response.status_code)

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
    events = []
    seen = set()

    entries = soup.select("ul.shows_main_holder > li")

    print(f"Calendar entries: {len(entries)}")

    for entry in entries:

        title = entry.select_one("h3")
        date_tag = entry.select_one("h5")
        ticket = entry.select_one("a.tickets-btn")

        if not title or not date_tag:
            continue

        artist = title.get_text(" ", strip=True)
        date_text = date_tag.get_text(" ", strip=True)

        if re.search(
            r"comedy|comedian|stand.up|magic show|"
            r"private event|trivia|closed|karaoke",
            artist,
            re.IGNORECASE
        ):
            print(f"Skipped: {artist}")
            continue

        date = None

        for year in (today.year, today.year + 1):

            try:
                candidate = datetime.strptime(
                    f"{date_text} {year}",
                    "%a, %b %d %Y"
                ).date()

            except ValueError:
                continue

            if (
                today <= candidate
                <= today + timedelta(days=DAYS_AHEAD)
                and candidate.strftime("%a").casefold()
                == date_text.split(",")[0].casefold()
            ):
                date = candidate
                break

        if date is None:
            continue

        website = SOURCE

        if ticket:

            url = urljoin(
                SOURCE, ticket.get("href", "").strip()
            )

            parsed = urlparse(url)

            if (
                parsed.scheme == "https"
                and parsed.hostname in (
                    "eventim.us",
                    "www.eventim.us",
                    "wl.eventim.us",
                    "suburbansoundsyndicate.com",
                    "www.suburbansoundsyndicate.com",
                    "rochaus.com",
                    "www.rochaus.com"
                )
            ):
                website = url

        description = "Live music in downtown West Dundee."

        if "tribute" in artist.lower():
            description = "Live tribute concert."

        elif "suburban sound syndicate" in artist.lower():
            description = "Electronic music featuring multiple artists."

        elif "dead funk summit" in artist.lower():
            description = "Live jam and funk music."

        key = (artist.casefold(), date)

        if key in seen:
            continue

        seen.add(key)

        events.append({
            "venue": VENUE,
            "artist": artist,
            "date": date.isoformat(),
            "time": "Check venue for showtime",
            "description": description,
            "address": ADDRESS,
            "distance": round(distance, 2),
            "website": website
        })

        print(f"Found: {artist} | {date} | Showtime unverified")

    events.sort(key=lambda event: event["date"])

    return events


if __name__ == "__main__":

    events = collect_rochaus_events()

    print(json.dumps(events, indent=2))

    print(f"Collected {len(events)} RocHaus events.")
