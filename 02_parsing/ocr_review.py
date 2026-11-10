"""Hand corrections to parsed race-result rows, checked by eye against the page.

The review app (09_ocr_review/app.py) appends one JSON line per reviewed row to
__data_store/__ocr_review/<reviewer>.jsonl. One file per person means pulling
each other's work never conflicts in git. results_parser.load_results applies
the reviews in two steps:

    apply_reviews   before finalize: overwrite the corrected fields, or drop a
                    row that is not a real entry. The cross-row checks and the
                    vessel matching then run on the corrected values.
    settle_reviews  after finalize: clear needs_review on rows a person checked,
                    keeping the old note so the change stays traceable.

A row is keyed by where it is printed and how it was parsed, not by entry_id
(which shifts between builds): source file, page, vessel name as parsed, and an
occurrence number for the rare name printed twice on one page. If a parser
change alters the parsed name, the review stops matching and is reported as
orphaned instead of being applied to the wrong row.

Only the most recent review of a row counts, whoever wrote it.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "__data_store"
REVIEW_DIR = DATA / "__ocr_review"

VERDICTS = {
    "ok": "values match the page",
    "fixed": "values corrected from the page",
    "drop": "not a real entry (OCR noise or a repeated row)",
    "unsure": "cannot be read from the page either; stays flagged",
}
# parsed columns a reviewer may correct
FIELDS = ["vessel_raw", "cls", "division", "status", "pos_in_class", "pos_overall",
          "finish_date", "finish_time", "elapsed_raw", "corrected_raw"]
DURATIONS = {"elapsed_raw": "elapsed_s", "corrected_raw": "corrected_s"}


def review_keys(df: pd.DataFrame) -> pd.Series:
    """'path|page|vessel_raw|n' for every parsed row, in the parser's row order."""
    page = df["source_page"].astype("Int64").astype(str)
    occ = df.groupby(["source_path", page, "vessel_raw"], sort=False).cumcount()
    return df["source_path"] + "|" + page + "|" + df["vessel_raw"] + "|" + occ.astype(str)


def dhms_seconds(raw: str | None) -> int | None:
    """'01 09 26 40' (days hours minutes seconds) -> seconds."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    d, h, m, s = map(int, raw.split())
    return ((d * 24 + h) * 60 + m) * 60 + s


def reviewer_file(reviewer: str) -> Path:
    slug = unicodedata.normalize("NFKD", reviewer).encode("ascii", "ignore").decode().lower()
    return REVIEW_DIR / f"{re.sub(r'[^a-z0-9]+', '-', slug).strip('-')}.jsonl"


def load_reviews() -> dict[str, dict]:
    """review key -> the latest review of that row, across every reviewer's file."""
    latest: dict[str, dict] = {}
    for f in sorted(REVIEW_DIR.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r["key"] not in latest or r["reviewed_at"] >= latest[r["key"]]["reviewed_at"]:
                    latest[r["key"]] = r
    return latest


def save_review(reviewer: str, key: str, verdict: str, changes: dict, note: str | None = None) -> dict:
    if verdict not in VERDICTS:
        raise ValueError(f"unknown verdict {verdict!r}")
    rec = {"key": key, "verdict": verdict, "changes": changes, "note": note or None,
           "reviewer": reviewer, "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    with reviewer_file(reviewer).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def apply_reviews(df: pd.DataFrame, reviews: dict[str, dict] | None = None) -> pd.DataFrame:
    """Overwrite reviewed fields and drop rows reviewed as not real. Run before finalize."""
    reviews = load_reviews() if reviews is None else reviews
    df = df.copy()
    keys = review_keys(df)
    orphans = sorted(set(reviews) - set(keys))
    if orphans:
        print(f"  {len(orphans)} review(s) match no parsed row (did the parser change?):")
        for k in orphans:
            print(f"    {k}")

    df["_review"] = keys.map(reviews.get)
    df["_note_before"] = df["review_note"]
    for i in df.index[df["_review"].notna()]:
        r = df.at[i, "_review"]
        changes = r.get("changes") or {}
        for field, value in changes.items():
            df.at[i, field] = value
        for raw, secs in DURATIONS.items():
            if raw in changes:
                df.at[i, secs] = dhms_seconds(changes[raw])
        if changes:
            df.at[i, "extraction"] = "manual"
        if df.at[i, "status"] != "finished":
            df.at[i, "pos_in_class"] = df.at[i, "pos_overall"] = None
        if r["verdict"] in ("ok", "fixed"):
            # the parse notes are settled; finalize re-runs the cross-row checks
            df.at[i, "needs_review"] = 0
            df.at[i, "review_note"] = None
    drop = df["_review"].map(lambda r: isinstance(r, dict) and r["verdict"] == "drop")
    return df[~drop].reset_index(drop=True)


def settle_reviews(df: pd.DataFrame) -> pd.DataFrame:
    """Clear needs_review on checked rows and record who checked them. Run after finalize."""
    df = df.copy()
    for i in df.index[df["_review"].notna()]:
        r = df.at[i, "_review"]
        before = df.at[i, "_note_before"]
        if r["verdict"] == "unsure":
            parts = [df.at[i, "review_note"], f"{r['reviewer']} could not read it from the page either",
                     r.get("note")]
            df.at[i, "needs_review"] = 1
        else:
            what = "corrected from" if r["verdict"] == "fixed" else "checked against"
            parts = [f"{what} the page by {r['reviewer']}", r.get("note"),
                     f"was: {before}" if isinstance(before, str) and before else None]
            # a finisher with no corrected time breaks a schema CHECK unless flagged
            missing = df.at[i, "status"] == "finished" and pd.isna(df.at[i, "corrected_s"])
            df.at[i, "needs_review"] = int(missing)
            if missing:
                parts.insert(0, "no corrected time on the page")
        df.at[i, "review_note"] = "; ".join(p for p in parts if isinstance(p, str) and p)
    return df.drop(columns=["_review", "_note_before"])
