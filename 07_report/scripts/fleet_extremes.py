"""Write the fleet-extremes figure (fig-fleet-extremes) and its numbers for the Background section.

Picks, among the annotated vessels with a photo, the shortest and the longest ship, and the two
ships with the largest difference in length that raced in the same class in the same leg. Class A
entries under 24 m are left out of that search: class A needs a hull of over 24 m (rule B.1), so
such an entry is a misprint or a scraping error, not a real pairing. Writes
07_report/generated/fleet_extremes.typ with the dict fleet-extremes and the photo grid
fleet-photos.

    uv run python 07_report/scripts/fleet_extremes.py
"""

from __future__ import annotations

import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "__data_store" / "__database" / "tallships.db"
OUT = ROOT / "07_report" / "generated" / "fleet_extremes.typ"
PHOTO_DIR = OUT.parent / "vessel_photos"
ASPECT = 1.4  # width / height of the cropped photos
CLASS_A_MIN_LOA = 24.0
LEG_PREFIX = re.compile(r"^Race \d+\s*-\s*")  # "Race 1 - Antwerp to Aalborg" -> "Antwerp to Aalborg"

VESSELS = """
SELECT v.vessel_id, v.name, v.rig, v.loa_m, v.sail_area_m2, v.displacement_t, v.image_path,
       (SELECT e.class FROM race_entry e WHERE e.vessel_id = v.vessel_id AND e.class IS NOT NULL
        GROUP BY e.class ORDER BY COUNT(*) DESC, e.class LIMIT 1) AS class
FROM vessel v
WHERE v.loa_m IS NOT NULL AND v.image_path IS NOT NULL
  AND EXISTS (SELECT 1 FROM vessel_annotation a WHERE a.vessel_id = v.vessel_id AND a.is_current = 1)
"""

ENTRIES = """
SELECT r.race_id, ev.name AS event, r.race_number, r.name AS leg, e.class, e.vessel_id, e.rating,
       e.elapsed_s, e.corrected_s, e.finished_at_time_limit
FROM race_entry e JOIN race r USING (race_id) JOIN event ev ON ev.event_id = r.event_id
WHERE r.kind = 'leg' AND e.class IS NOT NULL
"""


def display(name: str) -> str:
    """The name without a disambiguating suffix such as "(netherlands)"."""
    return re.sub(r"\s*\(.*\)$", "", name).replace(" Von ", " von ")


def crop(v: dict) -> str:
    """Crop the vessel's photo to ASPECT around its middle; return its path relative to OUT."""
    src = ROOT / "__data_store" / v["image_path"].replace("\\", "/")
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        if w / h > ASPECT:
            cw = round(h * ASPECT)
            box = ((w - cw) // 2, 0, (w - cw) // 2 + cw, h)
        else:
            ch = round(w / ASPECT)
            box = (0, (h - ch) // 2, w, (h - ch) // 2 + ch)
        PHOTO_DIR.mkdir(exist_ok=True)
        dst = PHOTO_DIR / src.with_suffix(".jpg").name
        im.crop(box).save(dst, quality=90)
    return f"{PHOTO_DIR.name}/{dst.name}"


def tcf(e: dict) -> float | None:
    """The printed TCF, or corrected / elapsed for a finish that is not at the time limit."""
    if e["rating"]:
        return e["rating"]
    if e["elapsed_s"] and e["corrected_s"] and not e["finished_at_time_limit"]:
        return e["corrected_s"] / e["elapsed_s"]
    return None


def rig(v: dict) -> str:
    """The rig in lower case for running text, keeping the proper name Bermuda."""
    return f'"{v["rig"] if v["rig"].startswith("Bermuda") else v["rig"].lower()}"'


def num(x: float, decimals: int = 0) -> str:
    return f'"{x:,.{decimals}f}"' if x is not None else '"–"'


def main() -> None:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    vessels = {r["vessel_id"]: dict(r) for r in con.execute(VESSELS)}
    vessels = {k: v for k, v in vessels.items()
               if (ROOT / "__data_store" / v["image_path"].replace("\\", "/")).exists()}
    entries = [dict(r) for r in con.execute(ENTRIES)]
    con.close()

    shortest = min(vessels.values(), key=lambda v: v["loa_m"])
    longest = max(vessels.values(), key=lambda v: v["loa_m"])

    # the largest length ratio between two ships in the same class of the same leg
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for e in entries:
        v = vessels.get(e["vessel_id"])
        if v is None or (e["class"] == "A" and v["loa_m"] < CLASS_A_MIN_LOA):
            continue
        groups[(e["race_id"], e["class"])].append(e)
    best = None
    for (race_id, cls), es in groups.items():
        lo = min(es, key=lambda e: vessels[e["vessel_id"]]["loa_m"])
        hi = max(es, key=lambda e: vessels[e["vessel_id"]]["loa_m"])
        ratio = vessels[hi["vessel_id"]]["loa_m"] / vessels[lo["vessel_id"]]["loa_m"]
        # ties (the same two ships in several legs): prefer a leg with both TCFs, then the latest
        key = (round(ratio, 6), tcf(lo) is not None and tcf(hi) is not None, race_id)
        if best is None or key > best[0]:
            best = (key, ratio, cls, lo, hi)
    _, ratio, cls, lo_e, hi_e = best
    small, big = vessels[lo_e["vessel_id"]], vessels[hi_e["vessel_id"]]
    met = sum(1 for (rid, c), es in groups.items() if c == cls
              and {small["vessel_id"], big["vessel_id"]} <= {e["vessel_id"] for e in es})
    year = re.search(r"\d{4}", lo_e["event"]).group()

    stats = {
        "shortest": f'"{display(shortest["name"])}"', "shortest-loa": num(shortest["loa_m"], 1),
        "shortest-rig": rig(shortest),
        "longest": f'"{display(longest["name"])}"', "longest-loa": num(longest["loa_m"]),
        "longest-rig": rig(longest),
        "pair-class": f'"{cls}"', "pair-year": year, "pair-race": lo_e["race_number"],
        "pair-legs": met, "pair-ratio": num(ratio, 1),
        "pair-small": f'"{display(small["name"])}"', "pair-small-loa": num(small["loa_m"], 1),
        "pair-small-rig": rig(small), "pair-small-tcf": num(tcf(lo_e), 2),
        "pair-big": f'"{display(big["name"])}"', "pair-big-loa": num(big["loa_m"]),
        "pair-big-rig": rig(big), "pair-big-tcf": num(tcf(hi_e), 2),
        "pair-small-hours": num(lo_e["elapsed_s"] / 3600 if lo_e["elapsed_s"] else None),
        "pair-big-hours": num(hi_e["elapsed_s"] / 3600 if hi_e["elapsed_s"] else None),
        "pair-leg": f'"{LEG_PREFIX.sub("", lo_e["leg"])}"',
        # who finished ahead on corrected time in that leg (empty if either time is missing)
        "pair-ahead": f'"{display((big if hi_e["corrected_s"] < lo_e["corrected_s"] else small)["name"])}"'
        if hi_e["corrected_s"] and lo_e["corrected_s"] else '""',
    }

    cards = []
    seen = set()
    for v in (shortest, small, big if big is not longest else longest):
        if v["vessel_id"] in seen:
            continue
        seen.add(v["vessel_id"])
        facts = (f'Class {v["class"]} · {v["rig"]} · {v["loa_m"]:.1f} m' +
                 (f' · {v["sail_area_m2"]:,.0f} m²' if v["sail_area_m2"] else "") +
                 (f' · {v["displacement_t"]:,.0f} t' if v["displacement_t"] else ""))
        cards.append(f'  stack(spacing: 0.3em, image("{crop(v)}", width: 100%),\n'
                     f'    text(size: 8pt, weight: "bold")[{display(v["name"])}],\n'
                     f'    text(size: 7pt)[{facts}]),')
    if longest["vessel_id"] not in seen:
        v = longest
        cards.append(f'  stack(spacing: 0.3em, image("{crop(v)}", width: 100%),\n'
                     f'    text(size: 8pt, weight: "bold")[{display(v["name"])}],\n'
                     f'    text(size: 7pt)[Class {v["class"]} · {v["rig"]} · {v["loa_m"]:.1f} m]),')

    OUT.write_text(
        "// Generated by 07_report/scripts/fleet_extremes.py. Do not edit by hand.\n\n"
        "#let fleet-extremes = (\n" + "".join(f"  {k}: {v},\n" for k, v in stats.items()) + ")\n\n"
        f"#let fleet-photos = grid(columns: {len(cards)}, column-gutter: 0.8em, align: left + top,\n"
        + "\n".join(cards) + "\n)\n",
        encoding="utf-8",
    )
    print(f"wrote {OUT.relative_to(ROOT)}: {stats}")


if __name__ == "__main__":
    main()
