import time
from pathlib import Path
from urllib.parse import urljoin
import requests
import pandas as pd
from bs4 import BeautifulSoup

BASE = "https://en.wikipedia.org"
LIST_URL = f"{BASE}/wiki/Tall_ship"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "__data_store" / "__wikipedia"
HEADERS = {"User-Agent": "seal-team-ITU-student-project (contact: your@email)"}


def get_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def get_ship_links(soup):
    """Return {name: url} for every ship in the wikitables on the Tall ship page."""
    links = {}
    for table in soup.select("table.wikitable"):
        for row in table.select("tr")[1:]:
            first_cell = row.find(["td", "th"])
            a = first_cell.find("a", href=True) if first_cell else None
            if a and "/wiki/" in a["href"] and "new" not in a.get("class", []):
                links[a.get_text(strip=True)] = urljoin(BASE, a["href"])
    return links


def get_general_characteristics(soup):
    """Read label/value rows under 'General characteristics' in the infobox."""
    infobox = soup.select_one("table.infobox")
    if infobox is None:
        return {}
    data, in_section = {}, False
    for row in infobox.select("tr"):
        header = row.select_one("th.infobox-header")
        if header:
            in_section = "General characteristics" in header.get_text()
            continue
        label, value = row.select_one("th.infobox-label"), row.select_one("td.infobox-data")
        if in_section and label and value:
            for sup in value.select("sup.reference"):  # remove footnotes like [1]
                sup.decompose()
            data[label.get_text(" ", strip=True)] = value.get_text(" ", strip=True)
    return data


def main():
    ship_links = get_ship_links(get_soup(LIST_URL))
    print(f"Found {len(ship_links)} ships")
    rows = []
    for name, url in ship_links.items():
        try:
            characteristics = get_general_characteristics(get_soup(url))
            rows.append({"name": name, "url": url, **characteristics})
            print(f"OK   {name} ({len(characteristics)} fields)")
        except requests.RequestException as error:
            print(f"FAIL {name}: {error}")
        time.sleep(1)  
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUTPUT_DIR / "tallships_characteristics.csv", index=False)


if __name__ == "__main__":
    main()
