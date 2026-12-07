
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SOURCE = "https://riveredgeaurora.com/"

response = requests.get(SOURCE, timeout=30)
response.raise_for_status()

print("Website status:", response.status_code)
print("Final website URL:", response.url)

soup = BeautifulSoup(response.text, "html.parser")

print("\n--- RELEVANT CALENDAR LINKS ---")

for link in soup.find_all("a", href=True):

    text = link.get_text(" ", strip=True)
    url = urljoin(response.url, link["href"])

    keywords = [
        "show", "concert", "calendar",
        "event", "riveredge", "ticket",
        "upcoming", "festival"
    ]

    if any(
        word in (text + " " + url).lower()
        for word in keywords
    ):
        print(text, "|", url)

print("\nRiverEdge inspection complete.")
