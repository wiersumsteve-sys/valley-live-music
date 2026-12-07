
import requests
from bs4 import BeautifulSoup

URL = "https://www.evenflowmusic.com/calendar"

response = requests.get(URL, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

print("Website status:", response.status_code)
print("Final URL:", response.url)

print("\n--- CALENDAR TABLES ---")

for table in soup.find_all("table"):
    print(str(table)[:20000])

print("\n--- STRUCTURED DATA ---")

for script in soup.find_all(
    "script", type="application/ld+json"
):
    print(script.get_text()[:5000])

print("\n--- CALENDAR TEXT ---")

print(soup.get_text(separator="\n", strip=True)[:10000])

print("\nInspection complete.")
