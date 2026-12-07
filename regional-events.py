
import json
import re
import requests
import runpy

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse

TZ = ZoneInfo("America/Chicago")

SOURCE = "https://www.evenflowmusic.com/calendar"
VENUE = "EvenFlow Music & Spirits"
ADDRESS = "302 W State St, Geneva, IL 60134"

RADIUS = 15
DAYS_AHEAD = 30


def get_field(text, field):

    pattern = (
        r'"' + re.escape(field)
        + r'"\s*:\s*("(?:\\.|[^"\\])*")'
    )

    match = re.search(pattern, text)

    if not match:
        return ""

    try:
        return json.loads(match.group(1))
    except ValueError:
        return ""


def collect_regional_events():

    response = requests.get(SOURCE, timeout=30)
    response.raise_for_status()

    print("EvenFlow website:", response.status_code)

    # Reuse our working geographic functions.
    geo = runpy.run_path("update-events.py")

    center = geo["get_zip_center"]()
    coordinates = geo["geocode_address"](ADDRESS)

    if coordinates is None:
        raise RuntimeError("Venue address not verified.")

    distance = geo["distance_miles"](
        center, coordinates
    )

    print(f"Venue distance: {distance:.2f} miles")

    if distance > RADIUS:
        return []

    # Extract individual event records even when
    # the surrounding JSON is malformed.
    records = re.split(
        r'"@type"\s*:\s*"(?:Event|MusicEvent)"',
        response.text
    )[1:]

    print(f"Potential event records: {len(records)}")

    today = datetime.now(TZ).date()

    events = []
    seen = set()

    for record in records:

        artist = get_field(record, "name")
        start_date = get_field(record, "startDate")

        if not artist or not start_date:
            continue

        if re.search(
            r"karaoke|closed|DJ night|private event",
            artist,
            re.IGNORECASE
        ):
            continue

        try:

            start = datetime.fromisoformat(
                start_date.replace("Z", "+00:00")
            )

            if start.tzinfo is None:
                start = start.replace(tzinfo=TZ)

            start = start.astimezone(TZ)

        except ValueError:
            continue

        if not (
            today <= start.date()
            <= today + timedelta(days=DAYS_AHEAD)
        ):
            continue

        links = re.findall(
            r'"url"\s*:\s*("(?:\\.|[^"\\])*")',
            record
        )

        website = SOURCE

        for link in links:

            try:
                url = urljoin(SOURCE, json.loads(link))
            except ValueError:
                continue

            parsed = urlparse(url)

            if (
                parsed.scheme == "https"
                and parsed.hostname in (
                    "www.evenflowmusic.com",
                    "evenflowmusic.com"
                )
                and re.fullmatch(
                    r"/shows/\d+/?", parsed.path
                )
            ):
                website = url
                break

        key = (artist, start.isoformat())

        if key in seen:
            continue

        seen.add(key)

        description = "Live music in downtown Geneva."

        if "•" in artist:
            artist, description = [
                part.strip()
                for part in artist.split("•", 1)
            ]

        events.append({
            "venue": VENUE,
            "artist": artist,
            "date": start.date().isoformat(),
            "time": start.strftime("%I:%M %p").lstrip("0"),
            "description": description,
            "address": ADDRESS,
            "distance": round(distance, 2),
            "website": website
        })

        print(
            f"Found: {artist} | "
            f"{start.date()} | "
            f"{start.strftime('%I:%M %p')}"
        )

    events.sort(key=lambda event: event["date"])

    return events


if __name__ == "__main__":

    events = collect_regional_events()

    print(json.dumps(events, indent=2))

    print(f"Collected {len(events)} regional events.")

    if not events:
        raise RuntimeError("No regional events found.")
