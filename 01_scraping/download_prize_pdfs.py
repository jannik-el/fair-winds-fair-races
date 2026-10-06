#!/usr/bin/env python3
# Run from the repository root: cd 01_scraping && uv run download_prize_pdfs.py
# uv creates the project environment and installs the locked dependencies.

import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from bs4 import BeautifulSoup


PAGE_URL = "https://www.sailonboard.com/trophies-awards-prize-winners/"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "__data_store" / "__sailonboard_prize_pdfs"
USER_AGENT = "seal-team-prize-pdf-downloader/1.0"
DELAY_SECONDS = 1
YEAR_MIN = 2015
YEAR_MAX = 2025


def find_pdf_links(page_html):
    """Return (year, URL) pairs for PDF links in the target year range."""
    soup = BeautifulSoup(page_html, "html.parser")
    links = []
    seen_urls = set()
    year_pattern = re.compile(r"^(20\d{2})\b")

    for anchor in soup.find_all("a", href=True):
        match = year_pattern.match(anchor.get_text(" ", strip=True))
        if not match:
            continue

        year = int(match.group(1))
        if not YEAR_MIN <= year <= YEAR_MAX:
            continue

        pdf_url = urljoin(PAGE_URL, anchor["href"])
        parsed_url = urlparse(pdf_url)
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.path.lower().endswith(".pdf"):
            continue
        if pdf_url in seen_urls:
            continue

        seen_urls.add(pdf_url)
        links.append((year, pdf_url))

    return links


def output_path(year, pdf_url, used_names):
    original_name = unquote(Path(urlparse(pdf_url).path).name)
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "-", original_name).strip("-")
    candidate = f"{year}-{safe_name}"
    suffix = 2
    while candidate in used_names:
        candidate = f"{year}-{safe_name.rsplit('.', 1)[0]}-{suffix}.pdf"
        suffix += 1
    used_names.add(candidate)
    return OUTPUT_DIR / candidate


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    page_response = session.get(PAGE_URL, timeout=30)
    page_response.raise_for_status()
    pdf_links = find_pdf_links(page_response.text)

    downloaded = 0
    skipped = 0
    request_count = 0
    year_counts = Counter(year for year, _ in pdf_links)
    used_names = set()

    for year, pdf_url in pdf_links:
        destination = output_path(year, pdf_url, used_names)
        if destination.exists():
            skipped += 1
            continue

        if request_count:
            time.sleep(DELAY_SECONDS)

        pdf_response = session.get(pdf_url, timeout=60)
        request_count += 1
        pdf_response.raise_for_status()
        if not pdf_response.content.startswith(b"%PDF"):
            raise RuntimeError(f"Expected a PDF from {pdf_url}")

        partial_destination = destination.with_name(destination.name + ".part")
        partial_destination.write_bytes(pdf_response.content)
        partial_destination.replace(destination)
        downloaded += 1
        print(f"Downloaded {destination.name}")

    print(f"Downloaded: {downloaded}; skipped: {skipped}; total: {len(pdf_links)}")
    for year in sorted(year_counts, reverse=True):
        print(f"{year}: {year_counts[year]}")


if __name__ == "__main__":
    main()
