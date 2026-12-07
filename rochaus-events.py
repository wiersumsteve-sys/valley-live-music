
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SOURCE = "https://rochaus.com/shows-tickets/"

response = requests.get(SOURCE, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("RocHaus website:", response.status_code)

print("\n--- TICKET LINKS ---")

for link in soup.find_all("a", href=True):
    text = link.get_text(" ", strip=True)

    if "ticket" in text.lower():
        print(text, urljoin(SOURCE, link["href"]))

print("\n--- EVENT HTML ---")

for element in soup.find_all(
    string=lambda s: s and "Suburban Sound Syndicate" in s
):
    print(str(element.parent.parent.parent)[:10000])

print("\n--- EMBEDDED CALENDARS ---")

for frame in soup.find_all("iframe"):
    print(str(frame))

print("\nRocHaus inspection complete.")
