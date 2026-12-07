
import requests
from bs4 import BeautifulSoup

SOURCE = "https://rochaus.com/"

response = requests.get(SOURCE, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("RocHaus website:", response.status_code)

print("\n--- STRUCTURED DATA ---")

for script in soup.find_all(
    "script", type="application/ld+json"
):
    print(script.get_text()[:20000])

print("\n--- EVENT STRUCTURE ---")

for heading in soup.find_all(["h3", "h5"])[:12]:
    print(str(heading.parent.parent)[:8000])

print("\n--- TICKET LINKS ---")

for link in soup.find_all("a", href=True):
    text = link.get_text(" ", strip=True)

    if "ticket" in text.lower():
        print(text, link["href"])

print("\n--- CALENDAR TEXT ---")

print(soup.get_text(separator="\n", strip=True)[:15000])

print("\nRocHaus inspection complete.")
