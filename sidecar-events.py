
import requests
from bs4 import BeautifulSoup

SOURCE = "https://www.sidecarsupperclub.com/events"

response = requests.get(SOURCE, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("Sidecar website:", response.status_code)

print("\n--- EVENT STRUCTURE ---")

for event in soup.find_all("article")[:5]:
    print(str(event)[:12000])

print("\n--- STRUCTURED DATA ---")

for script in soup.find_all(
    "script", type="application/ld+json"
):
    print(script.get_text()[:10000])

print("\n--- CALENDAR TEXT ---")

print(soup.get_text(separator="\n", strip=True)[:12000])

print("\nSidecar inspection complete.")
