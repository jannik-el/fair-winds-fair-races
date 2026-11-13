"""Level the horizon of the cover photo (fig-banner) for the report.

Finds the horizon as the sharpest drop from bright sky to dark sea in vertical strips on
both sides of the ships, fits a line through it, rotates the photo by that angle and crops
the empty corners. Writes 07_report/generated/cover.jpg, which report.typ includes.

    uv run python 07_report/scripts/cover_image.py
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "__assets" / "ships-racing.jpg"
OUT = ROOT / "07_report" / "generated" / "cover.jpg"

BAND = (580, 780)  # rows that contain the horizon
STRIPS = [*range(0, 360, 30), *range(1140, 1620, 30)]  # columns clear of the ships
STRIP_W = 30


def horizon_angle(img: Image.Image) -> float:
    """Angle of the horizon in degrees; positive when it rises to the right."""
    lum = np.asarray(img.convert("L"), dtype=float)
    pts = []
    for x0 in STRIPS:
        col = lum[BAND[0]:BAND[1], x0:x0 + STRIP_W].mean(axis=1)
        col = np.convolve(col, np.ones(5) / 5, "same")
        drop = col[6:] - col[:-6]
        pts.append((x0 + STRIP_W / 2, BAND[0] + 3 + int(np.argmin(drop[2:-2])) + 2))
    xs, ys = np.array(pts).T
    m, b = np.polyfit(xs, ys, 1)
    keep = np.abs(ys - (m * xs + b)) < 8  # drop strips caught by a wave crest
    m, _ = np.polyfit(xs[keep], ys[keep], 1)
    return -math.degrees(math.atan(m))


def main() -> None:
    img = Image.open(SRC).convert("RGB")
    angle = horizon_angle(img)
    w, h = img.size
    level = img.rotate(-angle, resample=Image.BICUBIC)
    s = math.sin(math.radians(abs(angle)))
    dx, dy = math.ceil(h * s), math.ceil(w * s)
    level.crop((dx, dy, w - dx, h - dy)).save(OUT, quality=92)
    print(f"wrote {OUT.relative_to(ROOT)}: rotated by {angle:.2f}°")


if __name__ == "__main__":
    main()
