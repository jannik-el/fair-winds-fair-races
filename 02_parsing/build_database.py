"""Build the shared SQLite database from every parsed source.

Recreates __data_store/__database/tallships.db from schema.sql, then loads:

    source_document   every PDF/CSV in __race_result_pdfs/ and __sailonboard_prize_pdfs/,
                      plus the parsed files in __sti_results/ (with their source URL)
    event, race       from the results parser (results_parser.SOURCES)
    vessel(+_alias)   one vessel per ship, with every raw spelling mapped to it
    race_entry        one row per vessel per race, flagged rows kept (needs_review)
    race_time_limit   inferred: the finish instant most of a class shares
    award             the hand-collected 2023 prize CSV
    vessel_annotation the annotation app's saves in __annotations/*.jsonl, with the
                      latest per vessel copied onto vessel (rig, loa_m, gt, ...)

tallships.db is committed so the notebooks run without a rebuild. After changing
a source, the parser or the annotations, rebuild it and commit the new file
alongside the change. The OCR text is cached in __data_store/__ocr_text/, so no
OCR runs here.

The built database is locked against modification: every table gets triggers
that abort INSERT, UPDATE and DELETE, and the file is made read-only. Any edit
made in the .db would be lost on the next rebuild, so changes go through the
sources and scripts in 02_parsing/ instead, where they are reviewable in git.
Querying, and temporary tables/views for analysis, still work as normal.

Vessel matching: spellings that agree on their letters ("RONAII" = "RONA II")
are merged outright. A spelling seen only in a single OCR'd document is fuzzy-
matched to a known name (difflib, ratio >= 0.85) and left unconfirmed in
vessel_alias, so the guess stays visible and can be overruled. Spellings that
the letters cannot join ("HNLMS URANIA", "MIR (SHIP)") are joined by hand in
__manifests/vessel_alias_overrides.csv, one reviewed row per spelling.

Usage:
    uv run python 02_parsing/build_database.py
    uv run python 02_parsing/build_database.py --db /tmp/test.db
"""

from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import os
import re
import sqlite3
import stat
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd
import pdfplumber

from results_parser import DATA, RACE_PDFS, SAILONBOARD, SOURCES, STI, SUPERSEDED, ocr_cache, load_results

SCHEMA = DATA / "__database" / "schema.sql"
DB = DATA / "__database" / "tallships.db"
TRIAGE = DATA / "__manifests" / "pdf_triage.csv"
OVERRIDES = DATA / "__manifests" / "vessel_alias_overrides.csv"
STI_SOURCES = DATA / STI / "sources.csv"
AWARDS_2023 = DATA / SAILONBOARD / "2023-TSR-results.csv"
ANNOTATIONS = DATA / "__annotations"
FUZZY_CUTOFF = 0.85
ROMAN = re.compile(r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)$")
# letters that do not decompose to ASCII with NFKD (same table as 01_scraping/vessel_metrics.py)
SPECIAL_LETTERS = str.maketrans({"Ø": "O", "Æ": "AE", "Ł": "L", "Đ": "D", "ß": "SS"})


def normalise(name: str) -> str:
    name = re.sub(r"^\d+(?=[A-Za-z])", "", name.strip(" *"))  # footnote digits glued on: "13BIES"
    name = unicodedata.normalize("NFKD", name.upper().translate(SPECIAL_LETTERS))
    name = "".join(c for c in name if not unicodedata.combining(c))  # "UNIÓN" -> "UNION"
    return re.sub(r"\s+", " ", name.replace("-", " ")).strip()


def read_overrides() -> dict[str, str]:
    """alias -> the alias of the ship it is, from the hand-reviewed overrides file."""
    with OVERRIDES.open(encoding="utf-8", newline="") as fh:
        return {normalise(r["alias"]): normalise(r["same_as"]) for r in csv.DictReader(fh)}


def letters(alias: str) -> str:
    """Spacing- and punctuation-free key: "RONAII" == "RONA II", "CHALLENGER 1" != "CHALLENGER 4"."""
    return re.sub(r"[^A-Z0-9]", "", alias)


def numerals(alias: str) -> list[str]:
    return [w for w in alias.split() if ROMAN.match(w) or w.isdigit()]


def display_name(alias: str) -> str:
    return " ".join(w if ROMAN.match(w) else w.capitalize() for w in alias.split())


# --------------------------------------------------------------- documents
def load_documents(con) -> dict[str, int]:
    triage = pd.read_csv(TRIAGE).set_index("file")
    results_paths = {s.path for s in SOURCES}
    sti = pd.read_csv(STI_SOURCES).set_index("file")
    ids = {}
    files = (sorted((DATA / RACE_PDFS).rglob("*.pdf")) + sorted((DATA / SAILONBOARD).glob("*"))
             + sorted(f for f in (DATA / STI).glob("*") if str(f.relative_to(DATA)) in results_paths))
    for f in files:
        rel = str(f.relative_to(DATA))
        if f.suffix == ".pdf":
            with pdfplumber.open(f) as pdf:
                n_pages = len(pdf.pages)
            inner = str(f.relative_to(DATA / RACE_PDFS)) if rel.startswith(RACE_PDFS) else None
            verdict = triage.loc[inner, "verdict"] if inner in triage.index else (
                "ocr" if ocr_cache(rel).exists() else "text")
        else:
            n_pages, verdict = None, None
        year = int(re.search(r"(20\d{2})", f.name).group(1))
        url, retrieved = (sti.loc[f.name, "source_url"], sti.loc[f.name, "retrieved_on"]) \
            if rel.startswith(STI) else (None, None)
        cur = con.execute(
            "INSERT INTO source_document (path, source_url, year, doc_type, triage_verdict, n_pages, sha256, "
            "retrieved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (rel, url, year, "results" if rel in results_paths or rel in SUPERSEDED else "prizes", verdict,
             n_pages, hashlib.sha256(f.read_bytes()).hexdigest(), retrieved))
        ids[rel] = cur.lastrowid
    return ids


# ------------------------------------------------------------------ vessels
def resolve_vessels(entries: pd.DataFrame, extra_names: list[str]) -> dict[str, int]:
    """alias -> vessel group number. Fuzzy merges never put two entries of one race together."""
    entries = entries.assign(alias=entries["vessel_raw"].map(normalise))
    sources_per_alias = entries.groupby("alias")["source_path"].nunique()
    text_aliases = set(entries.loc[entries["extraction"] != "ocr", "alias"]) | {normalise(n) for n in extra_names}
    all_aliases = sorted(set(entries["alias"]) | {normalise(n) for n in extra_names})

    # 1. exact match on letters only
    group_of = {}
    by_letters: dict[str, int] = {}
    for a in all_aliases:
        group_of[a] = by_letters.setdefault(letters(a), len(by_letters))

    # 2. hand-reviewed overrides: spellings the letters cannot join ("HNLMS URANIA")
    for alias, same_as in read_overrides().items():
        if alias not in group_of or same_as not in group_of:
            print(f"  override skipped, spelling not in the data: {alias!r} -> {same_as!r}")
            continue
        old, new = group_of[alias], group_of[same_as]
        for b, g in group_of.items():
            if g == old:
                group_of[b] = new

    # 3. fuzzy: a spelling from a single OCR'd document -> closest trusted spelling
    trusted = {letters(a): a for a in all_aliases
               if a in text_aliases or sources_per_alias.get(a, 0) >= 2}
    races_of_group: dict[int, set] = {}
    for a, rk in zip(entries["alias"], entries["race_key"]):
        races_of_group.setdefault(group_of[a], set()).add(rk)
    fuzzy = {}
    for a in all_aliases:
        key = letters(a)
        if key in trusted or not key:
            continue
        match = difflib.get_close_matches(key, list(trusted), n=1, cutoff=FUZZY_CUTOFF)
        if not match:
            continue
        target = group_of[trusted[match[0]]]
        mine = group_of[a]
        if races_of_group.get(mine, set()) & races_of_group.get(target, set()):
            continue  # both in one race: different ships
        if numerals(a) and numerals(a) != numerals(trusted[match[0]]):
            continue  # "SHABAB OMAN I" vs "SHABAB OMAN II": sister ships, not a typo
        for b, g in group_of.items():
            if g == mine:
                group_of[b] = target
        races_of_group.setdefault(target, set()).update(races_of_group.pop(mine, set()))
        fuzzy[a] = trusted[match[0]]
    return group_of, fuzzy, text_aliases


def load_vessels(con, entries, award_names, doc_ids) -> dict[str, int]:
    group_of, fuzzy, text_aliases = resolve_vessels(entries, award_names)
    counts = Counter(entries["vessel_raw"].map(normalise))
    first_source = (entries.assign(alias=entries["vessel_raw"].map(normalise))
                    .groupby("alias")["source_path"].first())

    vessel_id_of_group = {}
    for g in sorted(set(group_of.values())):
        members = [a for a, gg in group_of.items() if gg == g]
        # canonical spelling: prefer text-layer spellings, then the most frequent
        best = max(members, key=lambda a: (a in text_aliases, counts.get(a, 0), -len(a)))
        cur = con.execute("INSERT INTO vessel (name) VALUES (?)", (display_name(best),))
        vessel_id_of_group[g] = cur.lastrowid

    alias_to_vessel = {}
    for a, g in group_of.items():
        vid = vessel_id_of_group[g]
        alias_to_vessel[a] = vid
        con.execute("INSERT INTO vessel_alias (alias, vessel_id, first_seen_source_id, confirmed) VALUES (?, ?, ?, ?)",
                    (a, vid, doc_ids.get(first_source.get(a)), 0 if a in fuzzy else 1))
    print(f"  vessels: {len(vessel_id_of_group)} from {len(group_of)} spellings "
          f"({len(fuzzy)} fuzzy-matched, unconfirmed)")
    return alias_to_vessel, fuzzy


# ---------------------------------------------------------- events, races
def load_races(con, entries) -> dict[str, int]:
    event_ids = {}
    for (slug, name, year), _ in entries.groupby(["event_slug", "event_name", "year"]):
        event_ids[slug] = con.execute("INSERT INTO event (year, name, slug) VALUES (?, ?, ?)",
                                      (year, name, slug)).lastrowid
    race_ids = {}
    for rk, g in entries.groupby("race_key", sort=False):
        first = g.iloc[0]
        num = None if pd.isna(first["race_number"]) else int(first["race_number"])
        if first["race_kind"] == "series":
            name = "Race series (overall)"
        else:
            name = f"Race {num}" if num else "Race"
            if pd.notna(first["race_name"]):
                name += f" - {first['race_name']}"
        race_ids[rk] = con.execute(
            "INSERT INTO race (event_id, race_number, kind, name) VALUES (?, ?, ?, ?)",
            (event_ids[first["event_slug"]], num, first["race_kind"], name)).lastrowid
    return event_ids, race_ids


def load_entries(con, entries, race_ids, alias_to_vessel, fuzzy, doc_ids):
    seen, skipped = set(), []
    for r in entries.itertuples(index=False):
        alias = normalise(r.vessel_raw)
        vid = alias_to_vessel[alias]
        rid = race_ids[r.race_key]
        if (rid, vid) in seen:
            skipped.append(f"{r.race_key} {r.vessel_raw}")
            continue
        seen.add((rid, vid))
        note = r.review_note if isinstance(r.review_note, str) and r.review_note else None
        review = int(r.needs_review)
        if alias in fuzzy:
            note = "; ".join(filter(None, [note, f"vessel name OCR'd as {alias!r}, matched to {fuzzy[alias]!r}"]))
            review = 1
        finished = r.status == "finished"
        con.execute(
            """INSERT INTO race_entry (race_id, vessel_id, class, division, status, pos_in_class, pos_overall,
                   is_tied, finish_utc, elapsed_s, corrected_s, elapsed_raw, corrected_raw, rating,
                   finished_at_time_limit, source_id, source_page, extraction, needs_review, review_note)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (rid, vid, r.cls if isinstance(r.cls, str) else None,
             r.division if isinstance(r.division, str) else None, r.status,
             int(r.pos_in_class) if finished and pd.notna(r.pos_in_class) else None,
             int(r.pos_overall) if finished and pd.notna(r.pos_overall) else None,
             int(r.is_tied), r.finish_utc.isoformat() if pd.notna(r.finish_utc) else None,
             int(r.elapsed_s) if pd.notna(r.elapsed_s) else None,
             int(r.corrected_s) if pd.notna(r.corrected_s) else None,
             r.elapsed_raw if isinstance(r.elapsed_raw, str) else None,
             r.corrected_raw if isinstance(r.corrected_raw, str) else None,
             float(r.rating) if pd.notna(r.rating) else None,
             int(r.finished_at_time_limit), doc_ids[r.source_path],
             int(r.source_page) if pd.notna(r.source_page) else None,
             r.extraction, review, note))
    if skipped:
        print(f"  skipped {len(skipped)} duplicate vessel-in-race rows: {skipped}")

    # one time-limit row per race + class that has timed-out finishers
    con.execute("""
        INSERT INTO race_time_limit (race_id, class, limit_utc)
        SELECT race_id, class, MIN(finish_utc) FROM race_entry
        WHERE finished_at_time_limit = 1 AND class IS NOT NULL
        GROUP BY race_id, class""")


# ------------------------------------------------------------------- awards
def read_awards_2023() -> list[dict]:
    with AWARDS_2023.open(encoding="utf-8") as fh:
        lines = [l for l in fh if not l.startswith("#")]
    return list(csv.DictReader(lines))


def load_awards(con, awards, event_ids, alias_to_vessel, doc_ids):
    slug = "2023-the-tall-ships-races"
    if slug not in event_ids:
        event_ids[slug] = con.execute("INSERT INTO event (year, name, slug) VALUES (2023, ?, ?)",
                                      ("The Tall Ships Races 2023", slug)).lastrowid
    source_id = doc_ids[str(AWARDS_2023.relative_to(DATA))]
    race_ids = {}
    for a in awards:
        num = int(m[1]) if (m := re.search(r"Race (\d+)", a["race"])) else None
        if num and num not in race_ids:
            race_ids[num] = con.execute(
                "INSERT OR IGNORE INTO race (event_id, race_number, name) VALUES (?, ?, ?)",
                (event_ids[slug], num, f"Race {num}")).lastrowid
        placing = re.match(r"(\d)", a["placing"] or "")
        cls = re.fullmatch(r"Class ([A-D])", a["category"])
        vid = alias_to_vessel.get(normalise(a["vessel"])) if a["vessel"] else None
        con.execute(
            """INSERT INTO award (event_id, race_id, scope, category, name, class, place, vessel_id,
                   criterion, raw_text, source_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (event_ids[slug], race_ids.get(num), "race" if num else "series",
             "class_placing" if cls and placing else "other", a["category"],
             cls[1] if cls else None, int(placing[1]) if placing else None, vid,
             a["notes"] or None, ",".join(a.values()), source_id))
        if vid and a["country"]:
            con.execute("UPDATE vessel SET nationality = ? WHERE vessel_id = ? AND nationality IS NULL",
                        (a["country"], vid))


# -------------------------------------------------------------- annotations
ANNOTATED = ["loa_m", "sail_area_m2", "gt", "displacement_t", "beam_m", "draught_m"]


def load_annotations(con, alias_to_vessel) -> None:
    """The annotation app's saves. Matched on the vessel name, since vessel_id can shift between builds."""
    rows = []
    for path in sorted(ANNOTATIONS.glob("*.jsonl")):
        with path.open(encoding="utf-8") as fh:
            rows += [json.loads(line) for line in fh if line.strip()]
    rows = sorted((r for r in rows if r["status"] == "done"), key=lambda r: r["timestamp"])
    by_name = {n: vid for vid, n in con.execute("SELECT vessel_id, name FROM vessel")}
    latest, unmatched = {}, []
    for r in rows:
        vid = by_name.get(r["vessel_name"]) or alias_to_vessel.get(normalise(r["vessel_name"]))
        if vid is None:
            unmatched.append(r["vessel_name"])
            continue
        image = r.get("image_added") or next(iter(r.get("image_files") or []), None)
        cur = con.execute(
            f"""INSERT INTO vessel_annotation (vessel_id, annotator, annotated_at,
                    {", ".join(f"{f}, {f}_source" for f in ANNOTATED)},
                    rig, rig_tree_suggestion, image_path, image_source, notes)
                VALUES ({", ".join("?" * (3 + 2 * len(ANNOTATED) + 5))})""",
            (vid, r["annotator"], r["timestamp"],
             *[x for f in ANNOTATED for x in (r.get(f), r.get(f"{f}_source"))],
             r["rig"], r.get("rig_tree_suggestion"), image,
             r.get("image_page_url") or r.get("image_added_source"), r.get("notes")))
        latest[vid] = cur.lastrowid
    con.execute("UPDATE vessel_annotation SET is_current = 0")
    for vid, aid in latest.items():
        con.execute("UPDATE vessel_annotation SET is_current = 1 WHERE annotation_id = ?", (aid,))
        con.execute(
            f"""UPDATE vessel SET ({", ".join(ANNOTATED)}, rig, image_path) =
                    (SELECT {", ".join(ANNOTATED)}, rig, image_path FROM vessel_annotation WHERE annotation_id = ?)
                WHERE vessel_id = ?""", (aid, vid))
    print(f"  annotations: {len(rows) - len(unmatched)} loaded for {len(latest)} vessels")
    if unmatched:
        print(f"  WARNING: {len(unmatched)} annotations name no known vessel: {sorted(set(unmatched))}")


# --------------------------------------------------------------------- lock
LOCKED = "tallships.db is read-only: change the sources or 02_parsing/ and rebuild with build_database.py"


def lock_database(con) -> int:
    """Abort every INSERT/UPDATE/DELETE on every table. Returns the number of tables locked."""
    tables = [t for (t,) in con.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    for t in tables:
        for op in ("INSERT", "UPDATE", "DELETE"):
            con.execute(f"CREATE TRIGGER lock_{t}_{op.lower()} BEFORE {op} ON {t} "
                        f"BEGIN SELECT RAISE(ABORT, '{LOCKED}'); END")
    return len(tables)


def set_read_only(path: Path, read_only: bool) -> None:
    mode = path.stat().st_mode
    write = stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH
    os.chmod(path, mode & ~write if read_only else mode | stat.S_IWUSR)


# --------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=DB)
    args = ap.parse_args()

    print("parsing results ...")
    entries = load_results()
    awards = read_awards_2023()

    if args.db.exists():
        set_read_only(args.db, False)  # needed to replace it on Windows
        args.db.unlink()
    con = sqlite3.connect(args.db)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    with con:
        doc_ids = load_documents(con)
        alias_to_vessel, fuzzy = load_vessels(con, entries, [a["vessel"] for a in awards if a["vessel"]], doc_ids)
        event_ids, race_ids = load_races(con, entries)
        load_entries(con, entries, race_ids, alias_to_vessel, fuzzy, doc_ids)
        load_awards(con, awards, event_ids, alias_to_vessel, doc_ids)
        load_annotations(con, alias_to_vessel)
        n_locked = lock_database(con)

    print(f"\n{args.db}")
    for table in ["source_document", "event", "race", "vessel", "vessel_alias",
                  "race_entry", "race_time_limit", "award", "vessel_annotation"]:
        print(f"  {table:<16} {con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>5}")
    n, rev = con.execute("SELECT COUNT(*), SUM(needs_review) FROM race_entry").fetchone()
    print(f"\n  {rev} of {n} entries need review (see race_entry.review_note)")
    con.close()
    set_read_only(args.db, True)
    print(f"  locked: {n_locked} tables reject INSERT/UPDATE/DELETE, file is read-only")


if __name__ == "__main__":
    main()
