"""Find a results row on its page and crop the page image around it.

Scanned pages are re-OCR'd to get each line's position (the text cache in
__data_store/__ocr_text/ keeps no coordinates). They are read exactly the way
02_parsing/ocr_pdfs.py reads them -- same bitmap, same scale, same engine
settings -- so the lines come out identical to the cache, and the row the parser
read is found by its exact text. Text-layer pages use pdfplumber's line boxes and
are found by the vessel name.
"""

from __future__ import annotations

import difflib
import logging
import re
from dataclasses import dataclass
from functools import lru_cache
import sys
from pathlib import Path

import numpy as np
import pdfplumber
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "02_parsing"))
import ocr_pdfs  # noqa: E402  same bitmap and settings as the OCR cache

DATA = ROOT / "__data_store"
RESOLUTION = 200  # render DPI for text-layer pages
SAME_LINE = ocr_pdfs.SAME_LINE


@dataclass
class Line:
    y: float     # centre, in pixels of the rendered page
    h: float     # height
    x0: float
    x1: float
    text: str


@lru_cache(maxsize=1)
def _engine():
    from rapidocr import RapidOCR  # slow import

    logging.getLogger("RapidOCR").setLevel(logging.WARNING)
    return RapidOCR(params={"Global.max_side_len": ocr_pdfs.MAX_SIDE_LEN})


@lru_cache(maxsize=64)
def page_image(path: str, page: int, ocr: bool = False) -> Image.Image:
    with pdfplumber.open(DATA / path) as pdf:
        if ocr:
            return ocr_pdfs.page_bitmap(DATA / path, pdf.pages[page - 1])
        return pdf.pages[page - 1].to_image(resolution=RESOLUTION).original.convert("RGB")


@lru_cache(maxsize=64)
def page_lines(path: str, page: int, ocr: bool) -> tuple[Line, ...]:
    if not ocr:
        scale = RESOLUTION / 72
        with pdfplumber.open(DATA / path) as pdf:
            return tuple(Line(y=(l["top"] + l["bottom"]) / 2 * scale, h=(l["bottom"] - l["top"]) * scale,
                              x0=l["x0"] * scale, x1=l["x1"] * scale, text=l["text"])
                         for l in pdf.pages[page - 1].extract_text_lines())
    out = _engine()(np.array(page_image(path, page, True)))
    if out.boxes is None:
        return ()
    items = sorted((float(b[:, 1].mean()), float(np.ptp(b[:, 1])), float(b[:, 0].min()), float(b[:, 0].max()), t)
                   for b, t in zip(out.boxes, out.txts))
    groups, cur = [], []
    for it in items:
        if cur and it[0] - np.mean([c[0] for c in cur]) > SAME_LINE * it[1]:
            groups.append(cur)
            cur = []
        cur.append(it)
    if cur:
        groups.append(cur)
    return tuple(Line(y=float(np.mean([c[0] for c in g])), h=float(np.median([c[1] for c in g])),
                      x0=min(c[2] for c in g), x1=max(c[3] for c in g),
                      text=" ".join(c[4] for c in sorted(g, key=lambda c: c[2])))
                 for g in groups)


def _score(name: str, text: str) -> float:
    """Best match of the vessel name against any same-length run of words in the line."""
    want = re.sub(r"\s+", " ", name.upper()).strip()
    words = text.upper().split()
    k = max(1, len(want.split()))
    runs = [" ".join(words[i:i + k]) for i in range(max(1, len(words) - k + 1))]
    return max(difflib.SequenceMatcher(None, want, r).ratio() for r in runs)


def find_row(path: str, page: int, vessel: str, ocr: bool, occurrence: int = 0,
             line_text: str | None = None) -> tuple[int | None, float]:
    """(index into page_lines, match score) of the row printing this vessel.

    Pass `line_text`, the whole line the parser read, whenever it is known: the
    name alone is not enough ("WODNIK II" scored highest against "SHABAB OVAN II"),
    while the name plus its numbers identifies one row.
    """
    lines = page_lines(path, page, ocr)
    if not lines:
        return None, 0.0
    if line_text:
        exact = [i for i, l in enumerate(lines) if l.text == line_text]
        if exact:
            return exact[min(occurrence, len(exact) - 1)], 1.0
        want = re.sub(r"\s+", "", line_text.upper())
        scores = [difflib.SequenceMatcher(None, want, re.sub(r"\s+", "", l.text.upper())).ratio() for l in lines]
    else:
        scores = [_score(vessel, l.text) for l in lines]
    best = max(scores)
    # the n-th equally good match, for a name printed twice on one page
    hits = [i for i, s in enumerate(scores) if s >= best - 1e-9]
    return hits[min(occurrence, len(hits) - 1)], best


def crop(path: str, page: int, ocr: bool, line_idx: int | None, context: int = 4, nudge: int = 0) -> Image.Image:
    """Page image cut to the table width, `context` rows above and below the row, row highlighted."""
    img = page_image(path, page, ocr)
    lines = page_lines(path, page, ocr)
    if line_idx is None or not lines:
        return img
    line = lines[line_idx]
    ys = [l.y for l in lines]
    pitch = float(np.median(np.diff(ys))) if len(ys) > 1 else line.h * 2
    pitch = max(pitch, line.h)
    cy = line.y + nudge * pitch
    top = max(0, int(cy - (context + 0.5) * pitch))
    bottom = min(img.height, int(cy + (context + 0.5) * pitch))
    x0 = max(0, int(min(l.x0 for l in lines) - 20))
    x1 = min(img.width, int(max(l.x1 for l in lines) + 20))

    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rectangle([x0, line.y - pitch / 2, x1, line.y + pitch / 2], fill=(255, 200, 0, 70),
                                      outline=(230, 120, 0, 255), width=2)
    marked = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return marked.crop((x0, top, x1, bottom))
