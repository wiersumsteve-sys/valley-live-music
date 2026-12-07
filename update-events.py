
import json
import re
import math
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

SOURCE = "https://www.stcalliance.org/livemusic"
OUTPUT = Path("music-events.json")

ZIP_CODE = "60174"
RADIUS = 15
DAYS_AHEAD = 30

TZ = ZoneInfo("America/Chicago")

session = requests.Session()
session.headers.update({
    "User-Agent": "Valley879-LiveMusic/1.0"
})

location_cache = {}

WEEKDAYS = [
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
]


def get_zip_center():

    response = session.get(
        f"https://api.zippopotam.us/us/{ZIP_CODE}",
        timeout=30
    )

    response.raise_for_status()

    place = response.json()["places"][0]

    return (
        float(place["latitude"]),
        float(place["longitude"])
    )




def geocode_address(address):

    # Pollyanna Brewing - St. Charles
    if "106 s riverside" in address.lower():
        return (41.912845, -88.311891)

    # The House Pub - St. Charles
    if "16 s riverside" in address.lower():
        return (41.913473, -88.312179)

    if address in location_cache:
        return location_cache[address]



    clean_address = re.sub(
        r",?\s*USA$",
        "",
        address,
        flags=re.IGNORECASE
    )

    clean_address = re.sub(
        r"\s+(?:Ste|Suite|Unit|#)\s*[\w-]+",
        "",
        clean_address,
        flags=re.IGNORECASE
    )

    try:

        response = session.get(
            "https://geocoding.geo.census.gov/"
            "geocoder/locations/onelineaddress",
            params={
                "address": clean_address,
                "benchmark": "Public_AR_Current",
                "format": "json"
            },
            timeout=20
        )

        response.raise_for_status()

        matches = response.json()[
            "result"
        ]["addressMatches"]

        if not matches:
            print(f"Address not found: {address}")
            location_cache[address] = None
            return None

        coordinates = matches[0]["coordinates"]

        result = (
            float(coordinates["y"]),
            float(coordinates["x"])
        )

        location_cache[address] = result

        return result

    except Exception as error:

        print(f"Geocoding error: {address}: {error}")
        return None


def distance_miles(point1, point2):

    lat1, lon1 = map(math.radians, point1)
    lat2, lon2 = map(math.radians, point2)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    return 3958.8 * 2 * math.asin(
        min(1, math.sqrt(a))
    )


def collect_events():

    today = datetime.now(TZ).date()

    center = get_zip_center()

    print(f"ZIP center: {center}")
    print(f"Search radius: {RADIUS} miles")

    response = session.get(SOURCE, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in soup.stripped_strings
        if line.strip()
    ]

    print(f"Downloaded {len(lines)} text elements")

    pattern = (
        r"([A-Za-z]+)\s+(\d+)(?:st|nd|rd|th)?"
        r"\s*[-–—]\s*"
        r"([A-Za-z]+)\s+(\d+)(?:st|nd|rd|th)?"
    )

    match = re.search(pattern, " ".join(lines))

    if not match:
        raise RuntimeError(
            "Could not find weekly calendar dates."
        )

    month, day, end_month, end_day = match.groups()

    candidates = [
        datetime.strptime(
            f"{month} {day} {year}",
            "%B %d %Y"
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

    if (end - start).days > 14:
        raise RuntimeError("Unexpected calendar range")

    print(f"Calendar dates: {start} through {end}")

    events = []
    seen = set()
    event_date = None

    address_pattern = re.compile(
        r"\bIL\s+\d{5}\b",
        re.IGNORECASE
    )

    time_pattern = re.compile(
        r"^\d{1,2}(?::\d{2})?\s*[AP]\.?M\.?",
        re.IGNORECASE
    )

    for i, line in enumerate(lines):

        heading = re.fullmatch(
            r"(Monday|Tuesday|Wednesday|Thursday|"
            r"Friday|Saturday|Sunday)"
            r"(?:\s+Performances)?",
            line,
            re.IGNORECASE
        )

        if heading:

            weekday = heading.group(1).capitalize()

            event_date = next(
                (
                    start + timedelta(days=n)
                    for n in range(
                        (end - start).days + 1
                    )
                    if (
                        start + timedelta(days=n)
                    ).strftime("%A") == weekday
                ),
                None
            )

            continue

        if not address_pattern.search(line):
            continue

        print(f"Address detected: {line}")

        if event_date is None:
            continue

        if i < 2 or i + 1 >= len(lines):
            continue

        artist = lines[i - 2]
        venue = lines[i - 1]
        address = line
        time = lines[i + 1]

        if not time_pattern.match(time):
            print(f"Unrecognized time: {time}")
            continue

        if re.search(
            r"karaoke|DJ dance party",
            artist,
            re.IGNORECASE
        ):
            continue

        if not (
            today <= event_date
            <= today + timedelta(days=DAYS_AHEAD)
        ):
            continue

        print(
            f"Found: {artist} | {venue} | "
            f"{event_date} | {time}"
        )

        coordinates = geocode_address(address)

        if coordinates is None:
            continue

        distance = distance_miles(
            center,
            coordinates
        )

        print(f"{venue}: {distance:.2f} miles")

        if distance > RADIUS:
            continue

        key = (
            artist,
            venue,
            event_date.isoformat(),
            time
        )

        if key in seen:
            continue

        seen.add(key)

        events.append({
            "venue": venue,
            "artist": artist,
            "date": event_date.isoformat(),
            "time": time,
            "description": f"Live music at {venue}.",
            "address": address,
            "distance": round(distance, 2),
            "website": SOURCE
        })

    events.sort(
        key=lambda event: event["date"]
    )

    return events


if __name__ == "__main__":


    events = collect_events()

    try:
        import runpy

        regional = runpy.run_path("regional-events.py")

        regional_events = regional[
            "collect_regional_events"
        ]()

        events.extend(regional_events)

        print(
            f"Added {len(regional_events)} regional events."
        )

    except Exception as error:
        print(f"Regional collection warning: {error}")


    try:
        import runpy

        sidecar = runpy.run_path("sidecar-events.py")

        sidecar_events = sidecar[
            "collect_sidecar_events"
        ]()

        events.extend(sidecar_events)

        print(
            f"Added {len(sidecar_events)} Sidecar events."
        )

    except Exception as error:
        print(f"Sidecar collection warning: {error}")


    try:
        import runpy

        aurora = runpy.run_path("aurora-events.py")

        aurora_events = aurora[
            "collect_aurora_events"
        ]()

        events.extend(aurora_events)

        print(
            f"Added {len(aurora_events)} Aurora events."
        )

    except Exception as error:
        print(f"Aurora collection warning: {error}")

    
    try:
        import runpy

        rochaus = runpy.run_path("rochaus-events.py")

        rochaus_events = rochaus[
            "collect_rochaus_events"
        ]()

        events.extend(rochaus_events)

        print(
            f"Added {len(rochaus_events)} RocHaus events."
        )

    except Exception as error:
        print(f"RocHaus collection warning: {error}")

    unique = {}




    for event in events:
        key = (
            event["venue"].strip().casefold(),
            event["artist"].strip().casefold(),
            event["date"],
            event["time"]
        )
        unique[key] = event

    events = list(unique.values())

    def sort_key(event):
        try:
            start_time = event["time"].split("-")[0].strip()
            parsed = datetime.strptime(start_time, "%I:%M %p")
            return (event["date"], parsed.hour, parsed.minute)
        except ValueError:
            return (event["date"], 23, 59)

    events.sort(key=sort_key)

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
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(OUTPUT)

    print(
        f"SUCCESS: Collected {len(events)} "
        "live music events."
    )
