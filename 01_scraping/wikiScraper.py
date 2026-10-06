import time
from pathlib import Path
from urllib.parse import urljoin, unquote
import requests
import pandas as pd
from bs4 import BeautifulSoup

BASE = "https://en.wikipedia.org"
LIST_URL = f"{BASE}/wiki/Tall_ship"
WIKI_API = f"{BASE}/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "__data_store" / "__wikipedia"
HEADERS = {"User-Agent": "seal-team-ITU-student-project (contact: https://github.com/jannik-el/seal-team)"}

# Links on the Tall ship page that point to disambiguation pages, mapped to the right ship
URL_OVERRIDES = {
    "Shabab Oman": f"{BASE}/wiki/RNOV_Shabab_Oman_(1977)",
    "Young Endeavour": f"{BASE}/wiki/STS_Young_Endeavour_(1987)",
}

# Wikidata properties used when a page has no 'General characteristics' in its infobox
WIKIDATA_PROPERTIES = {
    "P2043": "Length",
    "P2261": "Beam",
    "P2262": "Draft",
    "P1093": "Tonnage",
    "P2386": "Displacement",
    "P2052": "Speed",
}
WIKIDATA_UNITS = {"Q11573": "m", "Q128822": "knots", "Q180154": "km/h", "Q11570": "kg", "Q191118": "t"}


def get_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def get_ships(soup):
    """Return one dict per ship in the wikitables on the Tall ship page, including the table columns."""
    ships = {}
    for table in soup.select("table.wikitable"):
        columns = [th.get_text(" ", strip=True) for th in table.select("tr")[0].select("th")]
        for row in table.select("tr")[1:]:
            cells = row.find_all(["td", "th"])
            a = cells[0].find("a", href=True) if cells else None
            # skip ships without an article (red links)
            if not a or "/wiki/" not in a["href"] or "new" in a.get("class", []):
                continue
            name = a.get_text(strip=True)
            table_data = {f"list_{col}": cell.get_text(" ", strip=True) for col, cell in zip(columns[1:], cells[1:])}
            ships[name] = {"name": name, "url": URL_OVERRIDES.get(name, urljoin(BASE, a["href"])), **table_data}
    return list(ships.values())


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


def get_wikidata_id(url):
    """Look up the Wikidata item (e.g. Q1261400) linked to a Wikipedia article."""
    title = unquote(url.rsplit("/wiki/", 1)[1])
    params = {"action": "query", "titles": title, "prop": "pageprops", "ppprop": "wikibase_item",
              "redirects": 1, "format": "json"}
    pages = requests.get(WIKI_API, params=params, headers=HEADERS, timeout=20).json()["query"]["pages"]
    return next(iter(pages.values())).get("pageprops", {}).get("wikibase_item")


def format_quantity(value):
    amount = value["amount"].lstrip("+")
    unit = WIKIDATA_UNITS.get(value.get("unit", "").rsplit("/", 1)[-1], "")
    return f"{amount} {unit}".strip()


def get_wikidata_characteristics(url):
    """Fallback: read length, beam, draft etc. from Wikidata."""
    item_id = get_wikidata_id(url)
    if item_id is None:
        return {}
    params = {"action": "wbgetentities", "ids": item_id, "props": "claims", "format": "json"}
    claims = requests.get(WIKIDATA_API, params=params, headers=HEADERS, timeout=20).json()["entities"][item_id]["claims"]
    data = {}
    for prop, label in WIKIDATA_PROPERTIES.items():
        value = claims.get(prop, [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value")
        if value:
            data[label] = format_quantity(value)
    return data


def scrape_ship(ship):
    characteristics = get_general_characteristics(get_soup(ship["url"]))
    source = "wikipedia_infobox"
    if not characteristics:
        characteristics = get_wikidata_characteristics(ship["url"])
        source = "wikidata" if characteristics else "none"
    return {**ship, "data_source": source, **characteristics}


def main():
    ships = get_ships(get_soup(LIST_URL))
    print(f"Found {len(ships)} ships")
    rows = []
    for ship in ships:
        try:
            row = scrape_ship(ship)
            rows.append(row)
            print(f"OK   {ship['name']} ({row['data_source']})")
        except (requests.RequestException, KeyError, ValueError) as error:
            rows.append({**ship, "data_source": "error"})
            print(f"FAIL {ship['name']}: {error}")
        time.sleep(1)  # be polite to Wikipedia
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUTPUT_DIR / "tallships_characteristics.csv", index=False)


if __name__ == "__main__":
    main()
