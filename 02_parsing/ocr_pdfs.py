"""OCR every scanned page of the race-result and prize PDFs and cache the text.

A page is OCR'd when a large image covers it (the table is a bitmap). That
includes pages that *also* have a text layer, because several 2017-2018 PDFs
ship a poor embedded OCR layer ("S" for "5", digits run together) that is
worse than a fresh read.

RapidOCR returns word boxes, not lines, so boxes are regrouped into text lines
by vertical position and ordered left to right. The output has the same shape
as pdfplumber's ``extract_text()`` so the same line parser can read both.

One text file per PDF, mirroring the source tree, with a marker per page:

    __data_store/__ocr_text/__race_result_pdfs/2014/<name>.txt
    === page 1
    TALL SHIPS RACES 2014 RACE 1 FINAL RESULTS
    ...

OCR takes a few seconds per page, so existing files are skipped unless --force.

Usage:
    uv run python 02_parsing/ocr_pdfs.py
    uv run python 02_parsing/ocr_pdfs.py --force --resolution 400
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pdfplumber

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "__data_store"
SOURCE_DIRS = [DATA / "__race_result_pdfs", DATA / "__sailonboard_prize_pdfs"]
OUT_DIR = DATA / "__ocr_text"

# Same threshold as triage_pdfs.py: an image this large is the table, not a logo.
OCR_IMAGE_COVERAGE = 0.2
# Two boxes are on the same line when their centres are closer than this
# fraction of the box height.
SAME_LINE = 0.5


def image_coverage(page) -> float:
    page_area = float(page.width) * float(page.height)
    best = 0.0
    for im in page.images:
        w = abs(float(im["x1"]) - float(im["x0"]))
        h = abs(float(im["y1"]) - float(im["y0"]))
        best = max(best, (w * h) / page_area if page_area else 0.0)
    return best


def is_sideways(boxes) -> bool:
    """Most text boxes taller than wide -> the page content is rotated 90 degrees."""
    if boxes is None or len(boxes) == 0:
        return False
    tall = sum(np.ptp(b[:, 1]) > 1.5 * np.ptp(b[:, 0]) for b in boxes)
    return tall > len(boxes) / 2


def boxes_to_lines(boxes, texts) -> list[str]:
    """Group OCR word boxes into reading-order lines."""
    items = sorted(
        (float(b[:, 1].mean()), float(b[:, 0].min()), float(np.ptp(b[:, 1])), t)
        for b, t in zip(boxes, texts)
    )
    lines, current = [], []
    for item in items:
        if current and item[0] - np.mean([c[0] for c in current]) > SAME_LINE * item[2]:
            lines.append(current)
            current = []
        current.append(item)
    if current:
        lines.append(current)
    return [" ".join(t for *_, t in sorted(line, key=lambda c: c[1])) for line in lines]


def ocr_pdf(path: Path, engine, resolution: int) -> str | None:
    """OCR text for every image page of a PDF, or None when it has none."""
    chunks = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            if image_coverage(page) < OCR_IMAGE_COVERAGE:
                continue
            img = np.array(page.to_image(resolution=resolution).original.convert("RGB"))
            out = engine(img)
            if is_sideways(out.boxes):
                # landscape table printed on a portrait page (2010 Historical Seas)
                out = engine(np.ascontiguousarray(np.rot90(img, k=-1)))
            lines = boxes_to_lines(out.boxes, out.txts) if out.boxes is not None else []
            chunks.append(f"=== page {page.page_number}\n" + "\n".join(lines))
    return "\n".join(chunks) + "\n" if chunks else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--resolution", type=int, default=300, help="render DPI")
    ap.add_argument("--force", action="store_true", help="redo files already cached")
    args = ap.parse_args()

    from rapidocr import RapidOCR  # slow import, keep --help fast

    logging.getLogger("RapidOCR").setLevel(logging.WARNING)
    engine = RapidOCR()

    for src in SOURCE_DIRS:
        for path in sorted(src.rglob("*.pdf")):
            rel = path.relative_to(DATA)
            out = (OUT_DIR / rel).with_suffix(".txt")
            if out.exists() and not args.force:
                print(f"  cached   {rel}")
                continue
            text = ocr_pdf(path, engine, args.resolution)
            if text is None:
                print(f"  no scan  {rel}")
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            print(f"  ocr      {rel} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
