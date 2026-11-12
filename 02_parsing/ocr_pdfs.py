"""OCR every scanned page of the race-result and prize PDFs and cache the text.

A page is OCR'd when a large image covers it (the table is a bitmap). That
includes pages that *also* have a text layer, because several 2017-2018 PDFs
ship a poor embedded OCR layer ("S" for "5", digits run together) that is
worse than a fresh read.

The bitmaps are not scans but screenshots of the STI results web page, ~865 px
wide with 8 px capitals: sharp, but small. So the embedded bitmap is read at
its native pixels (not rendered via the page) and enlarged 2x with a Lanczos
filter when it is a small (~865 px wide) screenshot, which keeps glyph edges crisp; a page render at the same size is
softer, and isolated one-letter cells (the class column) then misread as "日".
RapidOCR's own resize limit (max_side_len, 2000 px by default) is lifted: these
pages are 2-3x taller than that, and the default silently shrank 8 px text to
~5 px, which garbled names and merged rows.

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
    uv run python 02_parsing/ocr_pdfs.py --force
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pdfplumber
import pypdfium2 as pdfium
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "__data_store"
SOURCE_DIRS = [DATA / "__race_result_pdfs", DATA / "__sailonboard_prize_pdfs"]
OUT_DIR = DATA / "__ocr_text"

# Same threshold as triage_pdfs.py: an image this large is the table, not a logo.
OCR_IMAGE_COVERAGE = 0.2
# Table images narrower than this are the ~865 px screenshots, OCR'd at 2x
SMALL_SCREENSHOT = 1200
# RapidOCR shrinks any image whose long side exceeds this; set well above our pages
MAX_SIDE_LEN = 12000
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


def ocr_scale(native_width: int) -> float:
    """2x for the small screenshots, 1x for the large ones.

    The detector reads glyphs of one size best. The ~865 px screenshots (8 px
    capitals) read far better at 2x; the 1736 px Far East table, with larger
    type, loses its lone one-digit positions at 2x but not at 1x. Fractional
    factors in between were measurably noisier on single-letter cells.
    """
    return 2.0 if native_width < SMALL_SCREENSHOT else 1.0


def page_bitmap(pdf_path: Path, page) -> Image.Image:
    """The page's table image, enlarged from its native pixels by ocr_scale.

    Uses the embedded bitmap when the page is one large image and nothing else.
    A page that draws text over its image (2017 Race 3, 2018 TFR Race 2: a JPEG
    background with the table as text on top) or holds several images is
    rendered at the same density instead, since the bitmap alone misses the text.
    """
    big = [im for im in page.images
           if abs(float(im["x1"]) - float(im["x0"])) * abs(float(im["y1"]) - float(im["y0"]))
           >= OCR_IMAGE_COVERAGE * float(page.width) * float(page.height)]
    if len(big) == 1 and not page.chars:
        doc = pdfium.PdfDocument(pdf_path)
        try:
            objs = [o for o in doc[page.page_number - 1].get_objects() if o.type == pdfium.raw.FPDF_PAGEOBJ_IMAGE]
            native = max((o.get_bitmap(render=False).to_pil() for o in objs), key=lambda i: i.width * i.height)
            native = native.convert("RGB")
        finally:
            doc.close()
        if native.size == tuple(big[0]["srcsize"]):
            scale = ocr_scale(native.width)
            return native.resize((round(native.width * scale), round(native.height * scale)), Image.LANCZOS)
    im = max(page.images, key=lambda i: abs(float(i["x1"]) - float(i["x0"])) * abs(float(i["y1"]) - float(i["y0"])))
    # the text is drawn over the image, so the bitmap's width says nothing about
    # the type size; 2x its pixels kept every row of 2017 Race 3 (1x lost 13)
    scale = 2.0
    dpi = 72 * scale * im["srcsize"][0] / abs(float(im["x1"]) - float(im["x0"]))
    return page.to_image(resolution=dpi).original.convert("RGB")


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


def ocr_pdf(path: Path, engine) -> str | None:
    """OCR text for every image page of a PDF, or None when it has none."""
    chunks = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            if image_coverage(page) < OCR_IMAGE_COVERAGE:
                continue
            img = np.array(page_bitmap(path, page))
            out = engine(img)
            if is_sideways(out.boxes):
                # landscape table printed on a portrait page (2010 Historical Seas)
                out = engine(np.ascontiguousarray(np.rot90(img, k=-1)))
            lines = boxes_to_lines(out.boxes, out.txts) if out.boxes is not None else []
            chunks.append(f"=== page {page.page_number}\n" + "\n".join(lines))
    return "\n".join(chunks) + "\n" if chunks else None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--force", action="store_true", help="redo files already cached")
    args = ap.parse_args()

    from rapidocr import RapidOCR  # slow import, keep --help fast

    logging.getLogger("RapidOCR").setLevel(logging.WARNING)
    engine = RapidOCR(params={"Global.max_side_len": MAX_SIDE_LEN})

    for src in SOURCE_DIRS:
        for path in sorted(src.rglob("*.pdf")):
            rel = path.relative_to(DATA)
            out = (OUT_DIR / rel).with_suffix(".txt")
            if out.exists() and not args.force:
                print(f"  cached   {rel}")
                continue
            text = ocr_pdf(path, engine)
            if text is None:
                print(f"  no scan  {rel}")
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            print(f"  ocr      {rel} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
