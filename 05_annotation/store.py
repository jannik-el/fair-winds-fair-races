"""Everything the annotation app reads and writes, kept out of the UI code.

Annotations are appended as JSON lines, one file per annotator, in
__data_store/__annotations/<annotator>.jsonl. One file each means two people
never edit the same file, so pulling each other's work never conflicts in git.
02_parsing/build_database.py loads these files into the database.

Vessels are keyed by name, not vessel_id: the database is rebuilt from the
sources and the surrogate ids can shift between builds.

Images live in __data_store/__vessel_images/ and are named after the vessel's
slug: fryderyk-chopin.jpg, or fryderyk-chopin_2.jpg for a second image.
"""

from __future__ import annotations

import io
import json
import random
import re
import sqlite3
import unicodedata
import zlib
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "__data_store"
DB = DATA / "__database" / "tallships.db"
METRICS_CSV = DATA / "__vessel_metrics" / "vessel_metrics.csv"
WIKI_CSV = DATA / "__wikipedia" / "tallships_characteristics.csv"
ANNOTATION_DIR = DATA / "__annotations"
IMAGE_DIR = DATA / "__vessel_images"

TEAM = ["Jannik", "João", "Martin", "Cosmo", "Adam"]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
LARGE_VESSELS_LIST = "https://en.wikipedia.org/wiki/List_of_large_sailing_vessels"
HEADERS = {"User-Agent": "seal-team-ITU-student-project (contact: https://github.com/jannik-el/seal-team)"}
# letters that do not decompose to ASCII with NFKD
SPECIAL_LETTERS = str.maketrans({"ł": "l", "Ł": "L", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "ß": "ss", "đ": "d"})

METRICS = {  # field -> label shown in the app
    "loa_m": "Length over all, LOA (m)",
    "sail_area_m2": "Sail area (m²)",
    "gt": "Gross tonnage (GT)",
    "displacement_t": "Displacement (t)",
    "beam_m": "Beam (m)",
    "draught_m": "Draught (m)",
}
REQUIRED = ["loa_m", "sail_area_m2"]
PRIORITY_CLASSES = {"A", "B"}  # the big ships come first; there are many more small C/D boats


# ------------------------------------------------------------------- keys
def ascii_fold(name: str) -> str:
    text = unicodedata.normalize("NFKD", str(name).translate(SPECIAL_LETTERS))
    return "".join(c for c in text if not unicodedata.combining(c))


def slug(name: str) -> str:
    """'Dar Młodzieży' -> 'dar-mlodziezy'. Used for image and annotation file names."""
    return re.sub(r"[^a-z0-9]+", "-", ascii_fold(name).lower()).strip("-")


def norm(name: str) -> str:
    """Same key as 01_scraping/vessel_metrics.py: 'Sørlandet (Norway)' -> 'SORLANDET'."""
    return re.sub(r"[^A-Z0-9]", "", re.sub(r"\(.*?\)", "", ascii_fold(name)).upper())


def assign_owners(pool: pd.DataFrame) -> pd.Series:
    """Deal the vessels round-robin, class A/B first and then in hash order.

    Equal shares, an equal number of A/B vessels in each share, and the same
    split on every machine.
    """
    order = pd.DataFrame({"later": ~pool["class"].isin(PRIORITY_CLASSES),
                          "hash": pool["name"].map(lambda n: zlib.crc32(slug(n).encode()))})
    rank = order.sort_values(["later", "hash"]).reset_index().reset_index().set_index("index")["level_0"]
    return rank.sort_index().map(lambda i: TEAM[i % len(TEAM)])


# ------------------------------------------------------------------- pool
def load_pool() -> pd.DataFrame:
    """The vessels to annotate (vessel_metrics.csv), with the scraped values and a source URL for each."""
    pool = pd.read_csv(METRICS_CSV)
    wiki_url = _wikipedia_urls(pool)
    for field in ["loa_m", "sail_area_m2", "gt"]:
        pool[f"{field}_source"] = [
            _source_url(tag, wiki_url.get(row.name), row.sti_url) for row, tag in
            zip(pool.itertuples(), pool[f"{field}_source"])]
    pool["owner"] = assign_owners(pool)
    return pool


def _wikipedia_urls(pool: pd.DataFrame) -> dict[str, str]:
    """Vessel name -> Wikipedia article, matched on every spelling the vessel was printed under."""
    by_key = {norm(n): u for n, u in pd.read_csv(WIKI_CSV, usecols=["name", "url"]).itertuples(index=False)}
    aliases: dict[int, set[str]] = {}
    if DB.exists():
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        for vid, alias in con.execute("SELECT vessel_id, alias FROM vessel_alias"):
            aliases.setdefault(vid, set()).add(norm(alias))
        con.close()
    urls = {}
    for row in pool.itertuples():
        keys = aliases.get(row.vessel_id, set()) | {norm(row.name)}
        url = next((by_key[k] for k in keys if k in by_key), None)
        if url:
            urls[row.name] = url
    return urls


def _source_url(tag, wiki_url, sti_url) -> str | None:
    """vessel_metrics.csv names its sources ('wikipedia', 'sti_hull_length'...); turn them into links."""
    if not isinstance(tag, str):
        return None
    if tag in ("wikipedia", "wikidata"):  # the Wikidata item was reached through the article
        return wiki_url
    if tag == "large_vessels_list":
        return LARGE_VESSELS_LIST
    if tag == "sti_hull_length":
        return sti_url if isinstance(sti_url, str) else None
    return None


# ------------------------------------------------------------ annotations
def annotation_file(annotator: str) -> Path:
    return ANNOTATION_DIR / f"{slug(annotator)}.jsonl"


def read_annotations() -> pd.DataFrame:
    rows = []
    for path in sorted(ANNOTATION_DIR.glob("*.jsonl")):
        with path.open(encoding="utf-8") as f:
            rows += [json.loads(line) for line in f if line.strip()]
    return pd.DataFrame(rows, columns=None if rows else ["vessel_name", "annotator", "status", "timestamp"])


def append_annotation(record: dict) -> None:
    ANNOTATION_DIR.mkdir(parents=True, exist_ok=True)
    record = {**record, "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with annotation_file(record["annotator"]).open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def pick_vessel(pool: pd.DataFrame, annotations: pd.DataFrame, annotator: str,
                whole_pool: bool, exclude: str | None = None) -> str | None:
    """A random vessel nobody has finished: class A/B before C/D, and vessels this annotator skipped last."""
    done = set(annotations.loc[annotations["status"] == "done", "vessel_name"])
    mine = annotations[annotations["annotator"] == annotator].sort_values("timestamp")
    last_status = mine.groupby("vessel_name")["status"].last()
    skipped = set(last_status[last_status == "skipped"].index)

    candidates = pool[~pool["name"].isin(done) & (pool["name"] != exclude)]
    if not whole_pool:
        candidates = candidates[candidates["owner"] == annotator]
    if candidates.empty:
        return None
    tier = (candidates["name"].isin(skipped).astype(int) * 2
            + (~candidates["class"].isin(PRIORITY_CLASSES)).astype(int))
    return random.choice(list(candidates.loc[tier == tier.min(), "name"]))


# ----------------------------------------------------------------- images
def images_for(vessel_name: str) -> list[Path]:
    s = slug(vessel_name)
    if not IMAGE_DIR.exists():
        return []
    return sorted(p for p in IMAGE_DIR.iterdir()
                  if p.suffix.lower() in IMAGE_EXTS and (p.stem == s or p.stem.startswith(f"{s}_")))


def save_image(vessel_name: str, image: Image.Image) -> Path:
    """Store an added image next to any existing ones and return its path relative to __data_store/.

    Downscaled to 1600 px and saved as JPEG: the folder is committed, and a
    pasted screenshot can easily be several MB as PNG.
    """
    IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    s, n = slug(vessel_name), len(images_for(vessel_name))
    path = IMAGE_DIR / (f"{s}.jpg" if n == 0 else f"{s}_{n + 1}.jpg")
    image = image.copy()
    image.thumbnail((1600, 1600))
    if image.mode != "RGB":  # flatten transparency onto white; JPEG has no alpha
        rgba = image.convert("RGBA")
        image = Image.new("RGB", rgba.size, "white")
        image.paste(rgba, mask=rgba.getchannel("A"))
    image.save(path, format="JPEG", quality=88)
    return path.relative_to(DATA)


def fetch_image(url: str) -> Image.Image:
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    image = Image.open(io.BytesIO(response.content))
    image.load()
    return image
