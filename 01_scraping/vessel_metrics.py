"""Collect LOA, gross tonnage (GT) and sail area for the vessels that race most often.

Sources, in order of preference per field:
    1. Wikipedia infobox      (__data_store/__wikipedia/tallships_characteristics.csv)
    2. Wikipedia 'List of large sailing vessels'
    3. Wikidata               (GT and length, via the vessel's Wikipedia article)
    4. Sail Training International vessel pages (length of hull only)

Writes to __data_store/__vessel_metrics/:
    vessel_metrics.csv   one row per vessel, each value with its source
    missing_metrics.md   what is still missing, to be annotated by hand

Needs the results database (build it first with 02_parsing/build_database.py).

Usage:
    python 01_scraping/vessel_metrics.py
    python 01_scraping/vessel_metrics.py --min-races 3 --limit 10
"""

from __future__ import annotations

import argparse
import re
import sqlite3
import time
import unicodedata
from pathlib import Path
from urllib.parse import unquote

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "__data_store"
DB = DATA / "__database" / "tallships.db"
WIKI_CSV = DATA / "__wikipedia" / "tallships_characteristics.csv"
OUTPUT_DIR = DATA / "__vessel_metrics"

WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"
STI_SITEMAP = "https://sailtraininginternational.org/vessels-sitemap.xml"
HEADERS = {"User-Agent": "seal-team-ITU-student-project (contact: https://github.com/jannik-el/seal-team)"}
SQFT_TO_M2 = 0.092903
FIELDS = ["loa_m", "gt", "sail_area_m2"]
# letters that do not decompose to ASCII with NFKD
SPECIAL_LETTERS = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "đ": "d"})


def norm(name) -> str:
    """'Sørlandet (Norway)' -> 'SORLANDET', 'Dar Młodzieży' -> 'DARMLODZIEZY'."""
    text = unicodedata.normalize("NFKD", str(name).translate(SPECIAL_LETTERS))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"\(.*?\)", "", text).upper())


def to_number(text) -> float | None:
    """'1,360' -> 1360.0; anything that is not a plain number -> None."""
    if not isinstance(text, (str, int, float)) or pd.isna(text):
        return None
    try:
        return float(str(text).replace(",", ""))
    except ValueError:
        return None


def leading_number(text) -> float | None:
    """'2,384 GT [3]' -> 2384.0."""
    match = re.search(r"[\d][\d.,]*", text) if isinstance(text, str) else None
    return to_number(match.group(0)) if match else None


def get_json(url: str, params: dict) -> dict:
    """GET JSON, backing off when Wikimedia rate-limits us (it answers with HTML, not JSON)."""
    for attempt in range(1, 4):
        response = requests.get(url, params=params, headers=HEADERS, timeout=30)
        if response.ok and "json" in response.headers.get("content-type", ""):
            return response.json()
        print(f"  rate limited by {url.split('/')[2]}, waiting {10 * attempt}s")
        time.sleep(10 * attempt)
    raise requests.RequestException(f"{url} kept refusing after 3 attempts")


def safe(source_name: str, fetch, *args) -> dict:
    """Run one source; if it fails, warn and carry on with the others."""
    try:
        return fetch(*args)
    except (requests.RequestException, KeyError, ValueError) as error:
        print(f"WARNING: skipped {source_name}: {error}")
        return {}


# text parsing
def parse_metres(text) -> float | None:
    """First length in metres: '65 m (213 ft)' -> 65.0, '364.8 ft (111 m)' -> 111.0."""
    if not isinstance(text, str):
        return None
    match = re.search(r"([\d.,]+)\s*m\b(?!\s*2)", text)
    return to_number(match.group(1)) if match else None


def parse_gt(text) -> float | None:
    """'763 GT /228 NT' -> 763, '534 GRT' -> 534, '1,203 gross' -> 1203."""
    if not isinstance(text, str):
        return None
    match = re.search(r"([\d.,]+)\s*(?:GT|GRT|gross|BRZ)", text, re.I)
    return to_number(match.group(1)) if match else None


def parse_sail_area(text) -> float | None:
    """'1,360 m 2 (14,600 sq ft)' -> 1360, '2,700 sq ft' -> 250.8."""
    if not isinstance(text, str):
        return None
    match = re.search(r"([\d.,]+)\s*(?:m\s*2|m²)", text)
    if match:
        return to_number(match.group(1))
    match = re.search(r"([\d.,]+)\s*sq\s*ft", text)
    value = to_number(match.group(1)) if match else None
    return round(value * SQFT_TO_M2, 1) if value else None


#sources
def load_vessels(db_path: Path, min_races: int) -> pd.DataFrame:
    """Vessels with at least `min_races` race entries, plus every spelling they were printed under."""
    if not db_path.exists():
        raise SystemExit(f"{db_path} not found - build it first: uv run python 02_parsing/build_database.py")
    con = sqlite3.connect(db_path)
    vessels = pd.read_sql(
        """SELECT v.vessel_id, v.name, COUNT(*) AS races,
                  (SELECT e2.class FROM race_entry e2 WHERE e2.vessel_id = v.vessel_id
                   GROUP BY e2.class ORDER BY COUNT(*) DESC LIMIT 1) AS cls
           FROM vessel v JOIN race_entry e USING (vessel_id)
           GROUP BY v.vessel_id HAVING COUNT(*) >= ?
           ORDER BY races DESC""",
        con, params=(min_races,))
    aliases = pd.read_sql("SELECT vessel_id, alias FROM vessel_alias", con)
    con.close()
    keys = aliases.groupby("vessel_id")["alias"].apply(lambda a: {norm(x) for x in a})
    vessels["keys"] = vessels.apply(lambda r: keys.get(r.vessel_id, set()) | {norm(r["name"])}, axis=1)
    return vessels


def from_wikipedia_csv() -> dict:
    wiki = pd.read_csv(WIKI_CSV)
    result = {}
    for _, row in wiki.iterrows():
        result[norm(row["name"])] = {
            "loa_m": to_number(row.get("list_Length excluding bowsprit [m]")) or parse_metres(row.get("Length")),
            "gt": parse_gt(row.get("Tonnage")),
            "sail_area_m2": parse_sail_area(row.get("Sail plan")) or parse_sail_area(row.get("Propulsion")),
            "url": row["url"],
        }
    return result


def from_large_vessels_list() -> dict:
    params = {"action": "parse", "page": "List_of_large_sailing_vessels", "prop": "text",
              "format": "json", "formatversion": 2}
    html = get_json(WIKI_API, params)["parse"]["text"]
    soup = BeautifulSoup(html, "html.parser")
    result = {}
    for table in soup.select("table.wikitable"):
        columns = [th.get_text(" ", strip=True) for th in table.select("tr")[0].select("th")]
        for row in table.select("tr")[1:]:
            cells = row.find_all(["td", "th"])
            if len(cells) != len(columns):
                continue
            data = {col: cell.get_text(" ", strip=True) for col, cell in zip(columns, cells)}
            values = {
                "loa_m": parse_metres(data.get("LOA sparred") or data.get("LOA")),
                "gt": leading_number(data.get("Gross tonnage") or data.get("Gross Tonnage")),
                "sail_area_m2": parse_sail_area(data.get("Sail area")),
            }
            names = [a.get_text() for a in cells[0].find_all("a")] + [cells[0].get_text(" ", strip=True)]
            for name in names:
                result[norm(name)] = values
    return result


def from_wikidata(wiki_urls: list[str]) -> dict:
    """GT (P1093) and length (P2043) for vessels that have a Wikipedia article."""
    titles = [unquote(u.rsplit("/wiki/", 1)[1]) for u in wiki_urls]
    title_to_qid = {}
    for i in range(0, len(titles), 50):
        params = {"action": "query", "titles": "|".join(titles[i:i + 50]), "prop": "pageprops",
                  "ppprop": "wikibase_item", "redirects": 1, "format": "json"}
        query = get_json(WIKI_API, params)["query"]
        renamed = {r["to"]: r["from"] for r in query.get("redirects", []) + query.get("normalized", [])}
        for page in query["pages"].values():
            qid = page.get("pageprops", {}).get("wikibase_item")
            if qid:
                title_to_qid[renamed.get(page["title"], page["title"])] = qid
    result = {}
    qids = list(title_to_qid.values())
    for i in range(0, len(qids), 50):
        params = {"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]), "props": "claims", "format": "json"}
        entities = get_json(WIKIDATA_API, params)["entities"]
        for title, qid in title_to_qid.items():
            claims = entities.get(qid, {}).get("claims", {})
            result[title] = {"gt": first_quantity(claims, "P1093"), "loa_m": first_quantity(claims, "P2043")}
    return {title.replace(" ", "_"): values for title, values in result.items()}


def first_quantity(claims: dict, prop: str) -> float | None:
    value = claims.get(prop, [{}])[0].get("mainsnak", {}).get("datavalue", {}).get("value")
    return to_number(value["amount"].lstrip("+")) if value else None


def sti_pages() -> dict:
    sitemap = requests.get(STI_SITEMAP, headers=HEADERS, timeout=30).text
    urls = [u for u in re.findall(r"<loc>(.*?)</loc>", sitemap) if "/vessel/" in u]
    return {norm(u.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")): u for u in urls}


def sti_length(url: str) -> float | None:
    lines = BeautifulSoup(requests.get(url, headers=HEADERS, timeout=20).text, "html.parser").get_text("\n", strip=True).split("\n")
    for label, value in zip(lines, lines[1:]):
        if label == "Length of hull:":
            return parse_metres(value)
    return None


#combine
def pick(vessel_keys: set, source: dict) -> dict:
    return next((source[k] for k in vessel_keys if k in source), {})


def collect(vessels: pd.DataFrame) -> pd.DataFrame:
    wiki = from_wikipedia_csv()
    large = safe("List of large sailing vessels", from_large_vessels_list)
    wiki_urls = [v["url"] for v in wiki.values() if isinstance(v.get("url"), str)]
    wikidata = safe("Wikidata", from_wikidata, wiki_urls)
    sti = safe("STI sitemap", sti_pages)

    rows = []
    for vessel in vessels.itertuples():
        w = pick(vessel.keys, wiki)
        wd = wikidata.get(unquote(w["url"].rsplit("/wiki/", 1)[1]), {}) if w.get("url") else {}
        candidates = [("wikipedia", w), ("large_vessels_list", pick(vessel.keys, large)), ("wikidata", wd)]
        row = {"vessel_id": vessel.vessel_id, "name": vessel.name, "class": vessel.cls, "races": vessel.races}
        for field in FIELDS:
            source, value = next(((s, c[field]) for s, c in candidates if c.get(field)), (None, None))
            row[field], row[f"{field}_source"] = value, source
        sti_url = next((sti[k] for k in vessel.keys if k in sti), None)
        row["sti_url"] = sti_url
        if row["loa_m"] is None and sti_url:
            try:
                row["loa_m"], row["loa_m_source"] = sti_length(sti_url), "sti_hull_length"
            except requests.RequestException as error:
                print(f"FAIL STI {vessel.name}: {error}")
            time.sleep(1)  # be polite to STI
        print(f"{vessel.name:30} " + " ".join(f"{f}={row[f]}" for f in FIELDS))
        rows.append(row)
    return pd.DataFrame(rows)


def write_missing_note(metrics: pd.DataFrame, path: Path) -> None:
    lines = ["# Missing vessel metrics", "",
             "Generated by `01_scraping/vessel_metrics.py`. Fill these in by hand, always with a source URL.", "",
             "| Field | Found | Missing |", "|---|---|---|"]
    for field in FIELDS:
        found = metrics[field].notna().sum()
        lines.append(f"| {field} | {found}/{len(metrics)} | {len(metrics) - found} |")
    lines += ["", "## Per class", "", "| Class | Vessels | " + " | ".join(FIELDS) + " | All three |",
              "|---|---|" + "---|" * (len(FIELDS) + 1)]
    for cls, group in metrics.groupby("class"):
        counts = [f"{group[f].notna().sum()}" for f in FIELDS]
        complete = group[FIELDS].notna().all(axis=1).sum()
        lines.append(f"| {cls} | {len(group)} | " + " | ".join(counts) + f" | {complete} |")
    lines += ["", "## Vessels to annotate (most races first)", "",
              "| Vessel | Class | Races | Missing | STI page |", "|---|---|---|---|---|"]
    for _, row in metrics.iterrows():
        missing = [f for f in FIELDS if pd.isna(row[f])]
        if missing:
            sti = f"[link]({row['sti_url']})" if row["sti_url"] else "-"
            lines.append(f"| {row['name']} | {row['class']} | {row['races']} | {', '.join(missing)} | {sti} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, default=DB)
    parser.add_argument("--min-races", type=int, default=5)
    parser.add_argument("--limit", type=int, help="only the first N vessels (for testing)")
    args = parser.parse_args()

    vessels = load_vessels(args.db, args.min_races)
    if args.limit:
        vessels = vessels.head(args.limit)
    print(f"{len(vessels)} vessels with >= {args.min_races} races")
    metrics = collect(vessels)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    metrics.to_csv(OUTPUT_DIR / "vessel_metrics.csv", index=False)
    write_missing_note(metrics, OUTPUT_DIR / "missing_metrics.md")
    print(f"Wrote {OUTPUT_DIR / 'vessel_metrics.csv'} and missing_metrics.md")


if __name__ == "__main__":
    main()
