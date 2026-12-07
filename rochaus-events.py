
import requests
from bs4 import BeautifulSoup

SOURCE = "https://www.rochaus.com/shows-tickets/"

response = requests.get(SOURCE, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("RocHaus ticket page:", response.status_code)

print("\n--- CALENDAR TEXT ---")
print(soup.get_text(separator="\n", strip=True)[:15000])

print("\n--- TICKET LINKS ---")

for link in soup.find_all("a", href=True):
    text = link.get_text(" ", strip=True)
    if text:
        print(text, link["href"])

print("\n--- EMBEDDED CALENDARS ---")

for frame in soup.find_all("iframe"):
    print(str(frame))

print("\n--- STRUCTURED DATA ---")

for script in soup.find_all(
    "script", type="application/ld+json"
):
    print(script.get_text()[:15000])

print("\nRocHaus ticket inspection complete.")
