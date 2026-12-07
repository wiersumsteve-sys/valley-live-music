
import json
import re
import requests
import runpy

from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse

SOURCE = "https://www.sidecarsupperclub.com/events"
VENUE = "Sidecar Supper Club & Beer Garden"
ADDRESS = "12 North River Street, Batavia, IL 60510"
TZ = ZoneInfo("America/Chicago")
RADIUS = 15
DAYS_AHEAD = 30


def collect_sidecar_events():

    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()

    print("Sidecar website:", response.status_code)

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

    articles = soup.select(
        "article.eventlist-event--upcoming"
    )

    print(f"Upcoming calendar entries: {len(articles)}")

    descriptions = {
        "hootenanny acoustic jam": "Acoustic community jam session.",
        "pickled ginger": "Blues and Americana.",
        "e.p. & the surveyors": "Rock and heartland soul.",
        "bluegrass sunday": "Live bluegrass music."
    }

    for article in articles:

        title = article.select_one(".eventlist-title-link")
        date_tag = article.select_one("time.event-date")
        time_tag = article.select_one(
            "time.event-time-12hr-start"
        )

        if not title or not date_tag or not time_tag:
            continue

        artist = title.get_text(" ", strip=True)

        if re.search(
            r"trivia|lyceum|dinner|closed|karaoke|"
            r"private event|bingo|workshop|"
            r"tasting|comedy|dj night",
            artist,
            re.IGNORECASE
        ):
            print(f"Skipped: {artist}")
            continue

        try:
            date = datetime.strptime(
                date_tag["datetime"][:10],
                "%Y-%m-%d"
            ).date()

            time_text = " ".join(
                time_tag.get_text().split()
            )

            start = datetime.strptime(
                time_text, "%I:%M %p"
            )

        except (ValueError, KeyError):
            continue

        if not (
            today <= date <= today + timedelta(days=DAYS_AHEAD)
        ):
            continue

        website = urljoin(
            SOURCE, title.get("href", "")
        )

        parsed = urlparse(website)

        if (
            parsed.scheme != "https"
            or parsed.hostname not in (
                "www.sidecarsupperclub.com",
                "sidecarsupperclub.com"
            )
        ):
            website = SOURCE

        key = (artist.casefold(), date, time_text)

        if key in seen:
            continue

        seen.add(key)

        description = descriptions.get(
            artist.casefold(),
            "Live music in downtown Batavia."
        )

        events.append({
            "venue": VENUE,
            "artist": artist,
            "date": date.isoformat(),
            "time": start.strftime("%I:%M %p").lstrip("0"),
            "description": description,
            "address": ADDRESS,
            "distance": round(distance, 2),
            "website": website
        })

        print(f"Found: {artist} | {date} | {time_text}")

    events.sort(key=lambda event: event["date"])

    return events


if __name__ == "__main__":

    events = collect_sidecar_events()

    print(json.dumps(events, indent=2))

    print(f"Collected {len(events)} Sidecar events.")

    if not events:
        raise RuntimeError("No Sidecar events found.")
