
import requests
from bs4 import BeautifulSoup

SOURCE = "https://www.themusicvenue.org/calendar"

response = requests.get(SOURCE, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("The Venue website:", response.status_code)

print("\n--- STRUCTURED DATA ---")

for script in soup.find_all(
    "script", type="application/ld+json"
):
    print(script.get_text()[:20000])

print("\n--- EVENT STRUCTURE ---")

for heading in soup.find_all("h2")[:6]:
    print(str(heading.parent.parent)[:10000])

print("\n--- CALENDAR TEXT ---")

print(soup.get_text(separator="\n", strip=True)[:15000])

print("\nAurora inspection complete.")
