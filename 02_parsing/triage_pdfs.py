"""Split the race-results PDFs into ones pdfplumber can read and ones needing OCR.

Classification is done per page, because some PDFs mix the two: a real text
layer for the heading with the results table pasted in as a bitmap. Page verdicts
are then rolled up to a file verdict:

    text   - every content page has an extractable text layer -> pdfplumber
    ocr    - every content page is a raster image -> OCR
    mixed  - some pages each way -> route page by page
    blank  - nothing on any page

Absence of text is not on its own enough to mean "needs OCR": these files contain
genuinely empty separator pages (Word page breaks) that have no text *and* no
image. Sending those to OCR would burn time and invite garbage rows, so a page
only counts as an OCR case when a large image is actually present to read. Blank
pages are excluded from the file-level verdict entirely.

A page is instead marked suspect when it *has* text but a large image covers most
of it and the text is sparse: the signature of a scanned table sitting under a
text heading, which would otherwise be silently routed to pdfplumber and come out
empty.

Writes a manifest CSV that the extraction steps read, so routing is decided once
and reviewable in git rather than re-guessed in each notebook.

Usage:
    uv run python 02_parsing/triage_pdfs.py
    uv run python 02_parsing/triage_pdfs.py --min-chars 100 --verbose
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, asdict
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR = ROOT / "__data_store" / "__race_result_pdfs"
OUT_CSV = ROOT / "__data_store" / "__manifests" / "pdf_triage.csv"

# A page needs this many extractable characters to count as having a text layer.
# Kept low on purpose: some real pages hold only a short trailing note (20-50
# chars), and a high threshold would misfile those as scans.
MIN_CHARS_PER_PAGE = 10
# An image covering this much of the page is the table itself, not a logo.
OCR_IMAGE_COVERAGE = 0.2
# Text present but this sparse, under a page-filling image, means the table is a
# bitmap and the text layer is just the heading.
SUSPECT_MAX_CHARS = 400


@dataclass
class PageStats:
    page: int
    n_chars: int
    n_words: int
    n_images: int
    image_coverage: float  # largest image bbox / page area
    n_lines: int           # ruled lines, hints at table strategy later
    n_rects: int
    verdict: str
    suspect: bool


def page_stats(page, min_chars: int) -> PageStats:
    text = page.extract_text() or ""
    n_chars = len("".join(text.split()))

    page_area = float(page.width) * float(page.height)
    coverage = 0.0
    for im in page.images:
        w = abs(float(im["x1"]) - float(im["x0"]))
        h = abs(float(im["y1"]) - float(im["y0"]))
        if page_area:
            coverage = max(coverage, (w * h) / page_area)

    has_text = n_chars >= min_chars
    has_big_image = coverage >= OCR_IMAGE_COVERAGE

    if has_text:
        verdict = "text"
    elif has_big_image:
        verdict = "ocr"
    else:
        # No text and no image to read: an empty separator page.
        verdict = "blank"

    suspect = bool(has_text and has_big_image and n_chars <= SUSPECT_MAX_CHARS)
    return PageStats(
        page=page.page_number,
        n_chars=n_chars,
        n_words=len(page.extract_words()),
        n_images=len(page.images),
        image_coverage=round(coverage, 3),
        n_lines=len(page.lines),
        n_rects=len(page.rects),
        verdict=verdict,
        suspect=suspect,
    )


def roll_up(pages: list[PageStats]) -> str:
    """File verdict from page verdicts, ignoring blank pages."""
    verdicts = {p.verdict for p in pages if p.verdict != "blank"}
    if not verdicts:
        return "blank"
    if verdicts == {"text"}:
        return "text"
    if verdicts == {"ocr"}:
        return "ocr"
    return "mixed"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf-dir", type=Path, default=PDF_DIR)
    ap.add_argument("--out", type=Path, default=OUT_CSV)
    ap.add_argument("--min-chars", type=int, default=MIN_CHARS_PER_PAGE)
    ap.add_argument("--verbose", action="store_true", help="print per-page stats")
    args = ap.parse_args()

    pdfs = sorted(args.pdf_dir.rglob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"no PDFs under {args.pdf_dir}")

    rows = []
    for path in pdfs:
        rel = path.relative_to(args.pdf_dir)
        try:
            with pdfplumber.open(path) as pdf:
                pages = [page_stats(pg, args.min_chars) for pg in pdf.pages]
        except Exception as exc:  # noqa: BLE001 - a broken file is a triage result
            print(f"  UNREADABLE {rel}: {exc}")
            rows.append(
                {
                    "file": str(rel),
                    "year": rel.parts[0],
                    "n_pages": 0,
                    "verdict": "unreadable",
                    "text_pages": "",
                    "ocr_pages": "",
                    "blank_pages": "",
                    "suspect_pages": "",
                    "total_chars": 0,
                    "max_image_coverage": "",
                    "note": str(exc)[:120],
                }
            )
            continue

        verdict = roll_up(pages)
        suspects = [p.page for p in pages if p.suspect]
        rows.append(
            {
                "file": str(rel),
                "year": rel.parts[0],
                "n_pages": len(pages),
                "verdict": verdict,
                "text_pages": " ".join(str(p.page) for p in pages if p.verdict == "text"),
                "ocr_pages": " ".join(str(p.page) for p in pages if p.verdict == "ocr"),
                "blank_pages": " ".join(str(p.page) for p in pages if p.verdict == "blank"),
                "suspect_pages": " ".join(str(p) for p in suspects),
                "total_chars": sum(p.n_chars for p in pages),
                "max_image_coverage": max(p.image_coverage for p in pages),
                "note": "table may be a bitmap under a text heading" if suspects else "",
            }
        )
        if args.verbose:
            print(f"\n{rel}")
            for p in pages:
                print("   ", asdict(p))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    counts: dict[str, int] = {}
    for r in rows:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1

    print(f"\n{len(rows)} PDFs -> {args.out.relative_to(ROOT)}")
    for verdict in ("text", "ocr", "mixed", "blank", "unreadable"):
        if counts.get(verdict):
            print(f"  {verdict:<11} {counts[verdict]}")
    flagged = [r for r in rows if r["suspect_pages"]]
    if flagged:
        print(f"\n  {len(flagged)} file(s) with suspect pages (check these by eye):")
        for r in flagged:
            print(f"    {r['file']}  pages {r['suspect_pages']}")


if __name__ == "__main__":
    main()
