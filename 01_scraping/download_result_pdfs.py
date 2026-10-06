"""Download The Tall Ships Races results/prizes PDFs from sailonboard.com.

Scrapes https://www.sailonboard.com/trophies-awards-prize-winners/ for links to
PDFs, filters them by the year in the link text, and saves them under
__data_store/__race_result_pdfs/<year>/.

Usage:
    python 01_scraping/download_result_pdfs.py                # all years
    python 01_scraping/download_result_pdfs.py 2004 2014      # year range
"""

import html
import re
import sys
import time
import urllib.request
from pathlib import Path

PAGE_URL = "https://www.sailonboard.com/trophies-awards-prize-winners/"
OUT_DIR = Path(__file__).resolve().parent.parent / "__data_store" / "__race_result_pdfs"
UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
LINK_RE = re.compile(r'<a\b[^>]*href="([^"]*\.pdf)"[^>]*>(.*?)</a>', re.S | re.I)


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def find_links(page_html: str):
    """Yield (year, label, url) for every PDF link whose text starts with a year."""
    for match in LINK_RE.finditer(page_html):
        url = match.group(1)
        label = html.unescape(re.sub(r"<[^>]+>", "", match.group(2))).strip()
        label = re.sub(r"\s+", " ", label)
        year_match = re.match(r"(19|20)\d{2}", label)
        if not year_match:
            continue
        yield int(year_match.group(0)), label, url


def main() -> None:
    year_from, year_to = 0, 9999
    if len(sys.argv) == 3:
        year_from, year_to = int(sys.argv[1]), int(sys.argv[2])

    page = fetch(PAGE_URL).decode("utf-8", errors="replace")
    links = [l for l in find_links(page) if year_from <= l[0] <= year_to]
    print(f"{len(links)} PDF links in range {year_from}-{year_to}")

    failed = []
    for year, label, url in sorted(links):
        dest = OUT_DIR / str(year) / f"{slugify(label)}.pdf"
        if dest.exists():
            print(f"skip (exists)  {dest.name}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = fetch(url)
        except Exception as exc:  # noqa: BLE001 - report and keep going
            print(f"FAIL           {label}: {exc}")
            failed.append((label, url, str(exc)))
            continue
        if not data.startswith(b"%PDF"):
            print(f"FAIL           {label}: not a PDF ({len(data)} bytes)")
            failed.append((label, url, "not a PDF"))
            continue
        dest.write_bytes(data)
        print(f"ok  {len(data):>9,} B  {dest.relative_to(OUT_DIR)}")
        time.sleep(0.5)

    if failed:
        print(f"\n{len(failed)} failed:")
        for label, url, why in failed:
            print(f"  {label} -> {url} ({why})")


if __name__ == "__main__":
    main()
