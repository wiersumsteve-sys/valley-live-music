
import requests
from bs4 import BeautifulSoup

SOURCE = "https://riveredgeaurora.com/"

response = requests.get(SOURCE, timeout=30)

print("RiverEdge website:", response.status_code)

response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("\n--- WEBSITE TEXT ---")
print(soup.get_text(separator="\n", strip=True)[:15000])

print("\n--- WEBSITE LINKS ---")

for link in soup.find_all("a", href=True):
    text = link.get_text(" ", strip=True)

    if text:
        print(text, link["href"])

print("\n--- STRUCTURED DATA ---")

for script in soup.find_all(
    "script", type="application/ld+json"
):
    print(script.get_text()[:15000])

print("\nRiverEdge inspection complete.")

