"""Parse every race-results document into one row per vessel per race.

Three kinds of input:

    text  - PDFs with a real text layer (2004-2009, the 2010 TSR and Historical Seas,
            2014 Black Sea, and 2018-2025), read with pdfplumber
    ocr   - scanned PDFs, read from the cache written by ocr_pdfs.py
    csv   - results tables that STI published only in a news post (2022, 2024 R2),
            saved as CSV next to the HTML page in __sti_results/

Each source is listed in SOURCES with its event, race number and column layout,
because the layouts differ by year and guessing them per file is how silent
column swaps happen. Adding a new PDF means adding one entry here.

OCR rows are noisy: classes read as look-alike glyphs (日 for B, 了 for C),
digits as letters (ε for 3, Z for 2), and digits get dropped from times. The
parser repairs what it can unambiguously and sets ``needs_review`` with a note
on anything it could not, instead of guessing. ``finalize`` then adds the
cross-row checks (class inferred from the vessel's other races, corrected time
out of order with position).

Usage (from the repo root):
    uv run python 02_parsing/results_parser.py      # prints a per-race summary
"""

from __future__ import annotations

import csv
import difflib
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import pdfplumber

from ocr_review import apply_reviews, settle_reviews

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "__data_store"
OCR_DIR = DATA / "__ocr_text"

RACE_PDFS = "__race_result_pdfs"
SAILONBOARD = "__sailonboard_prize_pdfs"
STI = "__sti_results"  # sailtraininginternational.org files; URLs in __sti_results/sources.csv


# ------------------------------------------------------------------ sources
@dataclass
class Layout:
    """Column order of a vessel-first results table."""
    positions: tuple[str, ...] = ("pos_in_class", "pos_overall")
    durations: tuple[str, ...] = ("elapsed", "corrected")
    dated: bool = True  # has finish date + time columns before the durations
    unpadded: bool = False  # durations printed "1 6 45 0" rather than "01 06 45 00" (2025)


DATED = Layout()
SERIES = Layout(positions=("pos_overall", "pos_in_class"), durations=("corrected", "elapsed"), dated=False)


@dataclass
class Source:
    path: str                     # relative to __data_store/
    event_slug: str
    event_name: str
    layout: str                   # class_first | vessel_first | far_east
    race_number: int | None = None
    race_kind: str = "leg"        # leg | series
    columns: Layout = field(default_factory=Layout)
    skip_pages: tuple[int, ...] = ()
    finish_date: str | None = None  # when the date column is unreadable but known
    race_name: str | None = None    # route, when the page header prints it ("Antwerp to Aalborg")
    stop_at: str | None = None      # stop at the first line matching this: a second copy of the table follows
    bare_status: str | None = None  # status of "NAME CLASS" rows that sit under one merged status cell
    note: str | None = None

    @property
    def year(self) -> int:
        return int(re.search(r"(20\d{2})", self.path).group(1))

    @property
    def extraction(self) -> str:
        return "ocr" if ocr_cache(self.path).exists() else "pdfplumber"


def _tsr(year, race=None, path=None, **kw):
    return Source(path=path, event_slug=f"{year}-the-tall-ships-races",
                  event_name=f"The Tall Ships Races {year}", race_number=race, **kw)


SOURCES: list[Source] = [
    # 2004-2009: text layer, class-first tables, several races per file
    *[Source(path=f"{RACE_PDFS}/{p}", event_slug=p.split("/")[1].removesuffix("-results.pdf"),
             event_name=name, layout="class_first")
      for p, name in [
          ("2004/2004-the-tall-ships-races-results.pdf", "The Tall Ships Races 2004"),
          ("2005/2005-the-tall-ships-races-results.pdf", "The Tall Ships Races 2005"),
          ("2006/2006-the-50th-anniversary-tall-ships-races-results.pdf", "The 50th Anniversary Tall Ships Races 2006"),
          ("2007/2007-the-tall-ships-races-baltic-results.pdf", "The Tall Ships Races Baltic 2007"),
          ("2007/2007-the-tall-ships-races-mediterranean-results.pdf", "The Tall Ships Races Mediterranean 2007"),
          ("2008/2008-funchal-500-tall-ships-regatta-results.pdf", "Funchal 500 Tall Ships Regatta 2008"),
          ("2008/2008-the-tall-ships-races-results.pdf", "The Tall Ships Races 2008"),
          ("2009/2009-tall-ships-atlantic-challenge-results.pdf", "Tall Ships Atlantic Challenge 2009"),
          ("2009/2009-the-tall-ships-races-results.pdf", "The Tall Ships Races Baltic 2009"),
      ]],
    # 2010-2014: scans
    Source(path=f"{RACE_PDFS}/2010/2010-garibaldi-tall-ships-regatta-results.pdf",
           event_slug="2010-garibaldi-tall-ships-regatta", event_name="Garibaldi Tall Ships Regatta 2010",
           layout="vessel_first", columns=Layout(dated=False), finish_date="2010-04-14",
           note="finish time column printed as a broken spreadsheet date (January 1, 1970)"),
    # STI's text PDF, one race per page. It replaces the scanned race-one file in
    # __race_result_pdfs (same values, and it reads the two positions OCR could not).
    # Page 1 prints "Pos OA, Pos in Class"; pages 2-3 print "Pos In Class, Pos OA".
    *[Source(path=f"{STI}/2010-historical-seas-tall-ships-regatta-results.pdf",
             event_slug="2010-historical-seas-tall-ships-regatta", event_name="Historical Seas Tall Ships Regatta 2010",
             layout="vessel_first", race_number=n, race_name=route, skip_pages=skip,
             columns=Layout(positions=positions, dated=False))
      for n, route, skip, positions in [
          (1, "Volos to Varna", (2, 3), ("pos_overall", "pos_in_class")),
          (2, "Varna to Istanbul", (1, 3), ("pos_in_class", "pos_overall")),
          (3, "Istanbul to Lavrion", (1, 2), ("pos_in_class", "pos_overall"))]],
    # 2010 TSR: text layer. sailonboard.com labels this file "prizes", but its six
    # pages are the results of both races: pages 1-3 Antwerp to Aalborg, 4-6
    # Kristiansand to Hartlepool.
    *[_tsr(2010, n, path=f"{RACE_PDFS}/2010/2010-the-tall-ships-races-prizes.pdf", layout="vessel_first",
           skip_pages=skip, race_name=route)
      for n, skip, route in [(1, (4, 5, 6), "Antwerp to Aalborg"), (2, (1, 2, 3), "Kristiansand to Hartlepool")]],
    _tsr(2011, path=f"{RACE_PDFS}/2011/2011-the-tall-ships-races-results.pdf", layout="vessel_first",
         columns=SERIES, note="race not named in the PDF; no finish date/time columns"),
    *[_tsr(2012, n, path=f"{RACE_PDFS}/2012/2012-the-tall-ships-races-race-{w}-results.pdf", layout="vessel_first")
      for n, w in [(1, "one"), (2, "two"), (3, "three")]],
    *[_tsr(2014, n, path=f"{RACE_PDFS}/2014/2014-the-tall-ships-races-race-{w}-results.pdf", layout="vessel_first")
      for n, w in [(1, "one"), (2, "two")]],
    # Wayback copy; the "In Class" copy below it swaps the two position columns
    Source(path=f"{STI}/2014-scf-black-sea-tall-ships-regatta-race-one-results.pdf",
           event_slug="2014-scf-black-sea-tall-ships-regatta", event_name="SCF Black Sea Tall Ships Regatta 2014",
           layout="vessel_first", race_number=1, race_name="Varna to Novorossiysk",
           columns=Layout(positions=("pos_overall", "pos_in_class")), stop_at=r"^Final Results - In Class"),
    # 2015-2025: sailonboard.com downloads
    _tsr(2015, 1, path=f"{SAILONBOARD}/2015-TSR-15-Race-1-Results-.pdf", layout="vessel_first"),
    _tsr(2015, 2, path=f"{SAILONBOARD}/2015-TSR-15-Race-2-Results-1.pdf", layout="vessel_first"),
    *[_tsr(2016, n, path=f"{SAILONBOARD}/2016-TSR-16-Race-{n}-Results.pdf", layout="vessel_first") for n in (1, 2, 3)],
    _tsr(2017, 1, path=f"{SAILONBOARD}/2017-TSR-17-Race-1-Results-1.pdf", layout="vessel_first"),
    _tsr(2017, 2, path=f"{SAILONBOARD}/2017-TSR-17-Race-2-Results.pdf", layout="vessel_first"),
    _tsr(2017, 3, path=f"{SAILONBOARD}/2017-TSR-17-Race-3-Results-1.pdf", layout="vessel_first"),
    Source(path=f"{SAILONBOARD}/2018-TFR-Race-1-Results-1-1.pdf", event_slug="2018-three-festivals-tall-ships-regatta",
           event_name="Three Festivals Tall Ships Regatta 2018", layout="vessel_first", race_number=1),
    Source(path=f"{SAILONBOARD}/2018-TFR-Race-2-Results-1.pdf", event_slug="2018-three-festivals-tall-ships-regatta",
           event_name="Three Festivals Tall Ships Regatta 2018", layout="vessel_first", race_number=2),
    Source(path=f"{SAILONBOARD}/2018-SCF-Far-East-Tall-Ships-Regatta-2018-Race-Results.pdf",
           event_slug="2018-scf-far-east-tall-ships-regatta", event_name="SCF Far East Tall Ships Regatta 2018",
           layout="far_east"),
    # STI's text copy of the series report replaces the scanned sailonboard copy
    # (same values; OCR lost four classes and misread two names)
    _tsr(2018, path=f"{STI}/2018-the-tall-ships-races-series-results.pdf", layout="vessel_first",
         race_kind="series", columns=SERIES),
    # 2018-2025 legs from sailtraininginternational.org; sailonboard.com has only the series reports
    _tsr(2018, 1, path=f"{STI}/2018-the-tall-ships-races-race-one-results.pdf", layout="vessel_first",
         race_name="Sunderland to Esbjerg", bare_status="retired"),
    _tsr(2018, 2, path=f"{STI}/2018-the-tall-ships-races-race-two-results.pdf", layout="vessel_first",
         race_name="Stavanger to Harlingen"),
    _tsr(2019, 1, path=f"{SAILONBOARD}/2019-TSR-2019-Race-One.pdf", layout="vessel_first"),
    _tsr(2019, 2, path=f"{SAILONBOARD}/2019-2019-Tall-Ships-Races-Race-Two-Results.pdf", layout="vessel_first"),
    _tsr(2022, path=f"{SAILONBOARD}/2022-TSR22-Race-results.pdf", layout="vessel_first",
         race_kind="series", columns=SERIES),
    _tsr(2022, 1, path=f"{STI}/2022-the-tall-ships-races-race-one-results.csv", layout="csv_table",
         race_name="Esbjerg to Harlingen", note="finish time column printed as a broken date (January 1, 1970)"),
    _tsr(2022, 2, path=f"{STI}/2022-the-tall-ships-races-race-two-results.csv", layout="csv_table",
         race_name="Antwerp to Aalborg"),
    # Race 1 of 2023 exists only as the unofficial YB tracker leaderboard
    _tsr(2023, 2, path=f"{STI}/2023-the-tall-ships-races-race-two-results.pdf", layout="vessel_first",
         race_name="Hartlepool to Fredrikstad"),
    # Race 3 has two rankings. Endurance: pages 1-2 (the same table twice). Sprint:
    # page 3, a shorter contest of other ships; stored as its own unnumbered race.
    _tsr(2023, 3, path=f"{STI}/2023-the-tall-ships-races-race-three-results.pdf", layout="vessel_first",
         race_name="Lerwick to Arendal (Endurance)", skip_pages=(3,)),
    _tsr(2023, path=f"{STI}/2023-the-tall-ships-races-race-three-results.pdf", layout="vessel_first",
         race_name="Lerwick to Arendal (Sprint)", skip_pages=(1, 2),
         note="Sprint ranking of Race 3, scored apart from the Endurance ranking"),
    _tsr(2023, path=f"{STI}/2023-the-tall-ships-races-series-corrected-time.pdf", layout="vessel_first",
         race_kind="series", columns=Layout(positions=("pos_overall", "pos_in_class"), durations=("corrected",),
                                            dated=False),
         note="series report gives corrected time only"),
    _tsr(2024, path=f"{SAILONBOARD}/2024-TSR24-Race-results.pdf", layout="vessel_first",
         race_kind="series", columns=SERIES),
    _tsr(2024, 1, path=f"{STI}/2024-the-tall-ships-races-race-one-results.pdf", layout="vessel_first",
         race_name="Klaipeda to Helsinki", note="report time printed as Local: finish times may not be UTC"),
    _tsr(2024, 2, path=f"{STI}/2024-the-tall-ships-races-race-two-results.csv", layout="csv_table",
         race_name="Tallinn to Turku"),
    _tsr(2024, 3, path=f"{STI}/2024-the-tall-ships-races-race-three-results.pdf", layout="vessel_first",
         race_name="Mariehamn to Szczecin"),
    *[_tsr(2025, n, path=f"{STI}/2025-the-tall-ships-races-race-{w}-results.pdf", layout="sti_2025", race_name=route)
      for n, w, route in [(1, "one", "Le Havre to Dunkirk"), (2, "two", "Dunkirk to Aberdeen"),
                          (3, "three", None), (4, "four", None)]],
    # page 2 of the 2025 PDF is a stray copy of the 2022 report
    _tsr(2025, path=f"{SAILONBOARD}/2025-TSR25-Race-results.pdf", layout="vessel_first", race_kind="series",
         columns=Layout(positions=("pos_overall", "pos_in_class"), durations=("corrected",), dated=False,
                        unpadded=True),
         skip_pages=(2,), note="series report gives corrected time only"),
]


# Results files that a better copy in SOURCES replaces. Kept in the repo, and still
# a results document (not a prize list) in source_document.
SUPERSEDED = [
    f"{RACE_PDFS}/2010/2010-historical-seas-tall-ships-regatta-race-one-results.pdf",
    f"{SAILONBOARD}/2018-tsr2018-final-race-series-2.pdf",
]


def ocr_cache(path: str) -> Path:
    return (OCR_DIR / path).with_suffix(".txt")


def iter_lines(src: Source):
    """(page_number, line) from the OCR cache if there is one, else the text layer."""
    for page, line in _raw_lines(src):
        if src.stop_at and re.search(src.stop_at, line):
            return
        yield page, line


def _raw_lines(src: Source):
    cache = ocr_cache(src.path)
    if cache.exists():
        page = 1
        for line in cache.read_text(encoding="utf-8").splitlines():
            if m := re.fullmatch(r"=== page (\d+)", line):
                page = int(m[1])
            elif page not in src.skip_pages and line.strip():
                yield page, line.strip()
        return
    with pdfplumber.open(DATA / src.path) as pdf:
        for page in pdf.pages:
            if page.page_number in src.skip_pages:
                continue
            for line in (page.extract_text() or "").splitlines():
                if line.strip():
                    yield page.page_number, line.strip()


# ------------------------------------------------------------- OCR repairs
# Look-alike glyphs, by the slot they appear in. Only applied to OCR'd sources.
CLASS_GLYPHS = {"A": "A", "B": "B", "C": "C", "D": "D", "c": "C", "了": "C", "つ": "C", "U": "C",
                "日": "B", "8": "B", "E": "B"}
DIGIT_GLYPHS = str.maketrans({"O": "0", "o": "0", "Q": "0", "S": "5", "s": "5", "Z": "2", "z": "2",
                              "l": "1", "I": "1", "i": "1", "|": "1", "ε": "3", "E": "3", "m": "3",
                              "G": "6", "B": "8"})
STATUS_CODES = {"retired": "retired", "dnf": "dnf", "dns": "dns", "did not start": "dns", "didnotstart": "dns",
                "disqualified": "disqualified", "accompanying": "not_classified"}
STATUS_RE = re.compile(
    r"^(?P<head>.+?)\s+(?P<status>retired(?:\s+race\s+\d+)?|did not start|didnotstart|dns|dnf|disqualified"
    r"|accompanying)$", re.I)
IMPOSSIBLE_DIVISIONS = {"B/D"}
COMBINED_CLASS = re.compile(r"(?<!\S)([A-D])\s?/\s?([A-D])(?!\S)")
NOT_A_ROW = re.compile(r"^(vessel|pos\b|report|page\b|class\b|notes?:|final|the tall|tall ships|race\b|leg\b)", re.I)


def as_pos(tok: str) -> int | None:
    digits = tok.translate(DIGIT_GLYPHS)
    return int(digits) if digits.isdigit() and len(digits) <= 3 else None


def is_pos_slot(tok: str) -> bool:
    """A token sitting where a position belongs, readable or not ("L", "QA")."""
    return as_pos(tok) is not None or (len(tok) <= 2 and tok not in CLASS_GLYPHS)


def to_seconds(d, h, m, s) -> int | None:
    if h > 23 or m > 59 or s > 59:
        return None
    return ((d * 24 + h) * 60 + m) * 60 + s


def parse_durations(tokens: list[str], n: int, unpadded: bool = False):
    """n "dd hh mm ss" durations -> ([seconds|None]*n, [raw|None]*n)."""
    clean = [t.translate(DIGIT_GLYPHS) for t in tokens]
    groups = None
    if unpadded and len(clean) == 4 * n and all(t.isdigit() and len(t) <= 2 for t in clean):
        groups = [int(t) for t in clean]                      # "1 6 45 0" (2025)
    else:
        digits = re.sub(r"\D", "", "".join(clean))
        if len(digits) == 8 * n:
            groups = [int(digits[i:i + 2]) for i in range(0, len(digits), 2)]
    if groups is None:
        return [None] * n, [None] * n
    secs, raws = [], []
    for k in range(n):
        d, h, m, s = groups[4 * k:4 * k + 4]
        secs.append(to_seconds(d, h, m, s))
        raws.append(f"{d:02d} {h:02d} {m:02d} {s:02d}")
    return secs, raws


def parse_date(tok: str, year: int) -> str | None:
    digits = re.sub(r"\D", "", tok.translate(DIGIT_GLYPHS))
    if len(digits) != 8:
        return None
    d, m, y = int(digits[:2]), int(digits[2:4]), int(digits[4:])
    if y != year or not (1 <= m <= 12 and 1 <= d <= 31):
        return None
    return f"{y:04d}-{m:02d}-{d:02d}"


def parse_time(toks: list[str]) -> str | None:
    digits = re.sub(r"\D", "", "".join(toks).translate(DIGIT_GLYPHS))
    if len(digits) == 4:
        digits += "00"                                        # "05:00"
    if len(digits) != 6:
        return None
    h, m, s = int(digits[:2]), int(digits[2:4]), int(digits[4:])
    return f"{h:02d}:{m:02d}:{s:02d}" if h < 24 and m < 60 and s < 60 else None


# ------------------------------------------------------------ class-first
# 2004-2009 text layer: "A 1 1 KHERSONES 28/07/2004 06:29:00 02 21 26 50 02 01 24 17"
CLS = r"(?:(?P<div>A & B|[A-D])\s+)?(?P<cls>[A-D])"
DUR = r"\d{2} \d{2} \d{2} \d{2}"
FINISHED = re.compile(
    rf"^{CLS}\s+(?P<n1>\d+)\s+(?P<n2>\d+)\s+\*?\s*(?P<vessel>.+?)\s+"
    rf"(?P<date>\d{{2}}/\d{{2}}/\d{{4}})\s+(?P<time>\d{{2}}:\d{{2}}(?:[:.]\d{{1,2}})?)\s+"
    rf"(?P<elapsed>{DUR})\s+(?P<corrected>{DUR})$")
STATUS = r"(?i:Retired|DNS|DNF|Did not start|Disqualified)"
NOT_FINISHED = re.compile(
    rf"^{CLS}\s+(?:\d+\s+)?(?:(?P<s1>{STATUS})\s+(?P<v1>.+?)(?:\s+\d{{2}}/\d{{2}}/\d{{4}}.*)?"
    rf"|(?P<v2>.+?)\s+(?P<s2>{STATUS})(?:\s+.*)?)$")
RACE_HDR = re.compile(r"^race\s+(?P<no>\d+|one|two|three)\s*[-–]?\s*(?P<route>.+\bto\b.+)$", re.I)
RACE_HDR_2008 = re.compile(r"RACES’?\s*-\s*(?P<route>.+\bto\b.+?)\s+\d{4}$", re.I)
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3}


def parse_class_first(src: Source) -> list[dict]:
    """Text-layer PDFs with several races per file; see the notebook for the quirks."""
    rows, race_no, route = [], 0, None
    mode = None  # None | "by_name" (duplicate listing, skip) | "dns_list" (bare names)

    def add(page, **kw):
        rows.append(dict(race_number=race_no, race_name=route, source_page=page, **kw))

    with pdfplumber.open(DATA / src.path) as pdf:
        for page in pdf.pages:
            pg = page.page_number
            for line in (page.extract_text() or "").splitlines():
                line = line.strip()
                if m := RACE_HDR.match(line) or RACE_HDR_2008.search(line):
                    no = m.groupdict().get("no")
                    race_no = int(NUMBER_WORDS.get(no.lower(), no)) if no else race_no + 1
                    route, mode = m["route"].strip(), None
                    continue
                if "by Vessel Name" in line:  # 2009 Atlantic: each race repeated, sorted by name
                    mode = "by_name"
                elif "did not start the race" in line:  # 2004: unclassed list of names
                    mode = "dns_list"
                    continue
                if mode == "by_name":
                    continue
                if mode == "dns_list":
                    if re.fullmatch(r"[A-Z][A-Z .'-]+", line):
                        add(pg, vessel_raw=line, cls=None, status="dns")
                        continue
                    mode = None

                if m := FINISHED.match(line):
                    d = m.groupdict()
                    add(pg, division=d["div"], cls=d["cls"], vessel_raw=d["vessel"],
                        # with a division column the two numbers are (pos OA, pos in division)
                        pos_in_class=None if d["div"] else int(d["n1"]),
                        pos_overall=int(d["n1"] if d["div"] else d["n2"]),
                        finish_date=pd.to_datetime(d["date"], format="%d/%m/%Y").strftime("%Y-%m-%d"),
                        finish_time=parse_time([d["time"]]),
                        elapsed_raw=d["elapsed"], corrected_raw=d["corrected"],
                        elapsed_s=to_seconds(*map(int, d["elapsed"].split())),
                        corrected_s=to_seconds(*map(int, d["corrected"].split())),
                        status="finished")
                elif m := NOT_FINISHED.match(line):
                    d = m.groupdict()
                    add(pg, division=d["div"], cls=d["cls"], vessel_raw=d["v1"] or d["v2"],
                        status=STATUS_CODES[(d["s1"] or d["s2"]).lower()])

            # 2009 TSR prints its retired / did-not-start lists as bare [class, vessel]
            # columns beside the penalty table; tell them apart by position on the page.
            dns_top = min((h["top"] for h in page.search("DID NOT START")), default=float("inf"))
            for table in page.find_tables():
                cells = [[c.strip() for c in r if c and c.strip()] for r in table.extract()]
                cells = [r for r in cells if r]
                if cells and all(len(r) == 2 and re.fullmatch("[A-D]", r[0]) for r in cells):
                    status = "dns" if table.bbox[1] > dns_top else "retired"
                    for c, v in cells:
                        add(pg, cls=c, vessel_raw=v, status=status)
    return rows


# ----------------------------------------------------------- vessel-first
def split_class(tokens: list[str]) -> tuple[list[str], str | None]:
    if len(tokens) > 1 and tokens[-1] in CLASS_GLYPHS:
        return tokens[:-1], CLASS_GLYPHS[tokens[-1]]
    return tokens, None


def parse_vessel_first_line(line: str, src: Source) -> dict | None:
    cols = src.columns
    if NOT_A_ROW.match(line) or re.search(r"\b(RESULTS|REPORT)\b", line, re.I):
        return None

    # Classes raced together print as one class, "C/D" (2019 R2). Like the CSV
    # tables, that is the division; the single class is unknown. Taken out of the
    # line first: its slash would otherwise be read as the finish date.
    division = None
    if m := COMBINED_CLASS.search(line):
        division = f"{m[1]}/{m[2]}"
        line = (line[:m.start()] + line[m.end():]).strip()
    row = _parse_vessel_first_line(line, src)
    if row is not None and division:
        row["division"] = division
    return row


def _parse_vessel_first_line(line: str, src: Source) -> dict | None:
    cols = src.columns
    if m := STATUS_RE.match(line):
        # 2023 R3 prints the time limit before the status: "RUPEL B 01/08/2023 02:00:00 Retired"
        head = re.sub(r"(\s+\d{2}/\d{2}/\d{4})?(\s+\d{1,2}:\d{2}(:\d{2})?)?$", "", m["head"])
        name, cls = split_class(head.split())
        status = m["status"].lower()
        note = status if " race " in status else None  # "Retired Race 2" in series reports
        return dict(vessel_raw=" ".join(name), cls=cls,
                    status=STATUS_CODES[re.sub(r"\s+race\s+\d+", "", status)], review_note=note)

    tokens = line.split()
    review = []

    if cols.dated:
        di = next((i for i, t in enumerate(tokens) if i and ("/" in t or re.fullmatch(r"\d{7,9}", t))), None)
        if di is None:
            return None
        head, tail = tokens[:di], tokens[di:]
        k = 1
        while k < len(tail) and re.search(r"[:.]", tail[k]):
            k += 1
        date_tok, time_toks, dur_toks = tail[0], tail[1:k], tail[k:]
        # positions then class, read from the right of the head
        pos_toks = []
        while head and len(pos_toks) < 2 and is_pos_slot(head[-1]) and len(head) > 1:
            pos_toks.insert(0, head.pop())
        head, cls = split_class(head)
    else:
        # first token after the name that holds a digit, or a class glyph followed by one
        si = next((i for i, t in enumerate(tokens) if i and (
            re.search(r"\d", t) or (t in CLASS_GLYPHS and i + 1 < len(tokens) and re.search(r"\d", tokens[i + 1])))),
            None)
        if si is None:
            return None
        head, tail = tokens[:si], tokens[si:]
        n_dur = len(cols.durations)
        cls = None
        if tail[0] in CLASS_GLYPHS and not tail[0].isdigit():
            cls, tail = CLASS_GLYPHS[tail[0]], tail[1:]
        elif tail[0] == "8" and len(tail) > 3 and parse_durations(tail[3:], n_dur, cols.unpadded)[0][0] is not None:
            cls, tail = "B", tail[1:]                          # "JOLIE BRISE 8 2 1 ..."
        # two positions, unless taking two would leave the durations one group short
        n_pos = 2
        if (parse_durations(tail[2:], n_dur, cols.unpadded)[0][0] is None
                and parse_durations(tail[1:], n_dur, cols.unpadded)[0][0] is not None):
            n_pos = 1
        pos_toks, dur_toks = tail[:n_pos], tail[n_pos:]
        date_tok, time_toks = None, []
        if not dur_toks:
            return None

    vessel = " ".join(head).strip(" *")
    if not vessel or not re.search(r"[A-Za-z]{2}", vessel):
        return None

    row = dict(vessel_raw=vessel, cls=cls)
    if len(pos_toks) == 2 and all(as_pos(t) is not None for t in pos_toks):
        row.update(zip(cols.positions, map(as_pos, pos_toks)))
    elif pos_toks:
        review.append(f"positions unreadable: {' '.join(pos_toks)!r}")

    if cols.dated:
        row["finish_date"] = parse_date(date_tok, src.year)
        row["finish_time"] = parse_time(time_toks) if time_toks else None
        if row["finish_date"] is None:
            review.append(f"finish date unreadable: {date_tok!r}")
        if time_toks and row["finish_time"] is None:
            review.append(f"finish time unreadable: {' '.join(time_toks)!r}")
    else:
        row["finish_date"] = src.finish_date

    if not dur_toks:
        if not cls:
            return None
        row["status"] = "unknown"
        review.append("listed with a finish date but no times")
    else:
        secs, raws = parse_durations(dur_toks, len(cols.durations), cols.unpadded)
        for name, s, r in zip(cols.durations, secs, raws):
            row[f"{name}_s"], row[f"{name}_raw"] = s, r
        if all(s is None for s in secs):
            review.append(f"times unreadable: {' '.join(dur_toks)!r}")
        elif any(s is None for s in secs):
            review.append("one time unreadable")
        row["status"] = "finished"

    row["needs_review"] = int(bool(review))
    row["review_note"] = "; ".join(review) or None
    return row


def parse_vessel_first(src: Source) -> list[dict]:
    lines = list(iter_lines(src))
    rows = []
    for i, (page, line) in enumerate(lines):
        if src.event_slug.startswith("2010-garibaldi"):
            line = line.replace("April 14,", "").replace("January 1,", "").strip()
            if re.fullmatch(r"(\(.*\)\s*)?2010 1970", line):
                continue
        # 2022 breaks one name over three lines: "ALEXANDER VON" / "A 11 7 ..." / "HUMBOLDT II"
        if (i + 2 < len(lines) and not re.search(r"\d", line)
                and re.match(r"^[A-D] \d", lines[i + 1][1]) and not re.search(r"\d", lines[i + 2][1])):
            continue
        if i >= 1 and re.match(r"^[A-D] \d", line) and not re.search(r"\d", lines[i - 1][1]) and i + 1 < len(lines):
            line = f"{lines[i - 1][1]} {lines[i + 1][1]} {line}"
        elif i >= 2 and not re.search(r"\d", line) and re.match(r"^[A-D] \d", lines[i - 1][1]):
            continue
        # 2018 R1: one merged "Retired" cell spans three rows, so two print as bare "NAME CLASS"
        if src.bare_status and re.fullmatch(r"[A-Z][A-Z .'-]+ [A-D]", line):
            name, cls = line.rsplit(" ", 1)
            rows.append(dict(vessel_raw=name, cls=cls, status=src.bare_status, source_page=page))
            continue
        # series reports end with "NAME CLASS" rows: entered, not ranked
        if src.race_kind == "series" and re.fullmatch(r"[A-Z][A-Z .'-]+ [A-D]", line):
            name, cls = line.rsplit(" ", 1)
            rows.append(dict(vessel_raw=name, cls=cls, status="not_classified", source_page=page))
            continue
        if row := parse_vessel_first_line(line, src):
            row["source_page"] = page
            rows.append(row)
    for r in rows:
        r.setdefault("race_number", src.race_number)
    return rows


# --------------------------------------------------------------- far east
FAR_EAST = re.compile(r"^(?P<vessel>.+?)\s+(?P<pos>\d+)\s+Class\s+(?P<cls>\S+)\s+(?P<rating>[\d.]+)\s+(?P<t>\d+d.*s)$")


def parse_far_east(src: Source) -> list[dict]:
    """One table: name, position in class, class, TCF, and a single time column.

    The time column is headed 'ELAPSED TIME CORRECTED'; it is read as the elapsed
    time (decided by hand, 2026-11-10). Its "2d 3h 30m 11s" is stored as the usual
    "02 03 30 11". No corrected time is derived from it, so the rows stay flagged.
    """
    rows, seen = [], set()
    for page, line in iter_lines(src):
        if (m := FAR_EAST.match(line)) and m["vessel"] not in seen:
            seen.add(m["vessel"])
            single = m["cls"] if m["cls"] in "ABCD" else None
            d, h, mi, s = map(int, re.findall(r"\d+", m["t"]))
            rows.append(dict(vessel_raw=m["vessel"].upper(), cls=single,
                             division=None if single else m["cls"], pos_in_class=int(m["pos"]),
                             status="finished", elapsed_raw=f"{d:02d} {h:02d} {mi:02d} {s:02d}",
                             elapsed_s=to_seconds(d, h, mi, s), source_page=page,
                             race_number=None, rating=float(m["rating"]), needs_review=1,
                             review_note=f"TCF {m['rating']} as printed; elapsed time from the single column "
                                         f"headed 'ELAPSED TIME CORRECTED'; no corrected time printed"))
    return rows


# ------------------------------------------------------------------- 2025
# STI's 2025 results software. Races 1-2: "Kapitan Glowacki Class A 0,537 1 1 07 Jul 12:07:46
# 08 Jul 04:46:03 0d 16h 38m 17s 0d 8h 55m 35s" (the rating is the time correction factor).
# Race 3 drops the rating and puts the positions first. Race 4 has no start or finish
# columns ("CHRISTIAN RADICH A 1 1 1D 6H 57M 53S 0D 20H 1M 21S") and ends with a Notes block.
DHMS = r"\d+[dD] \d+[hH] \d+[mM] \d+[sS]"
STAMP = r"\d\d [A-Z][a-z]{2} \d\d:\d\d:\d\d"
ROW_2025 = re.compile(
    rf"^(?P<vessel>.+?)\s+(?:Class (?P<cls>[A-D])\s+(?:(?P<rating>\d,\d+)\s+)?(?P<pc>\d+)\s+(?P<po>\d+)"
    rf"|(?P<pc2>\d+)\s+(?P<po2>\d+)\s+Class (?P<cls2>[A-D]))\s+(?P<start>{STAMP})\s+(?P<finish>{STAMP})\s+"
    rf"(?P<elapsed>{DHMS})\s+(?P<corrected>{DHMS})$")
ROW_2025_NO_STAMPS = re.compile(
    rf"^(?P<vessel>.+?)\s+(?P<cls>[A-D])\s+(?:(?P<pc>\d+)\s+(?P<po>\d+)|(?P<dsq>DSQ))\s+"
    rf"(?P<elapsed>{DHMS})\s+(?P<corrected>{DHMS})$")
ROW_2025_NO_TIME = re.compile(rf"^(?P<vessel>.+?)\s+(?P<pc>\d+)\s+(?P<po>\d+)\s+Class (?P<cls>[A-D])\s+{STAMP}$")
# races 1-2 rank retired ships last: "Belem Class A 0,567 17 38 07 Jul 12:39:00 Retired"
ROW_2025_OUT = re.compile(rf"^(?P<vessel>.+?)\s+Class (?P<cls>[A-D])\s+(?P<rating>\d,\d+)\s+(?P<pc>\d+)\s+(?P<po>\d+)\s+"
                          rf"{STAMP}\s+(?P<status>Retired|DNF|DNS|Did Not Start|Disqualified)$", re.I)
NOTE_2025 = re.compile(r"^(?P<vessel>.+?)\s+[A-D]\s+(?P<note>(?:Disqualified|Penalty|Redress)\b.*)$")
NOTE_2025_R3 = re.compile(r"^Note:\s+(?P<vessel>.+?)\s+awarded\s+(?P<note>.+)$")
MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def dhms_seconds(text: str) -> int | None:
    return to_seconds(*map(int, re.findall(r"\d+", text)))


def parse_sti_2025(src: Source) -> list[dict]:
    rows, notes = [], {}
    for page, line in iter_lines(src):
        if m := ROW_2025.match(line) or ROW_2025_NO_STAMPS.match(line):
            d = m.groupdict()
            row = dict(vessel_raw=d["vessel"].upper(), cls=d["cls"] or d.get("cls2"), source_page=page,
                       elapsed_raw=d["elapsed"], corrected_raw=d["corrected"],
                       elapsed_s=dhms_seconds(d["elapsed"]), corrected_s=dhms_seconds(d["corrected"]),
                       status="disqualified" if d.get("dsq") else "finished")
            if not d.get("dsq"):
                row.update(pos_in_class=int(d["pc"] or d["pc2"]), pos_overall=int(d["po"] or d["po2"]))
            if d.get("rating"):
                row["rating"] = float(d["rating"].replace(",", "."))
            if d.get("finish"):
                day, mon, clock = d["finish"].split()
                row.update(finish_date=f"{src.year}-{MONTHS[mon]:02d}-{int(day):02d}", finish_time=clock)
            rows.append(row)
        elif m := ROW_2025_OUT.match(line):
            rows.append(dict(vessel_raw=m["vessel"].upper(), cls=m["cls"], source_page=page,
                             status=STATUS_CODES[m["status"].lower()], rating=float(m["rating"].replace(",", ".")),
                             review_note=f"ranked {m['pc']} in class and {m['po']} overall"))
        elif m := ROW_2025_NO_TIME.match(line):                # 2025 R3: MILPAT ranked last, no times
            rows.append(dict(vessel_raw=m["vessel"].upper(), cls=m["cls"], source_page=page, status="unknown",
                             needs_review=1, review_note=f"ranked {m['pc']} in class and {m['po']} overall, "
                                                         f"but no finish or elapsed time is printed"))
        elif m := NOTE_2025.match(line) or NOTE_2025_R3.match(line):
            notes[re.sub(r"[^A-Z]", "", m["vessel"].upper())] = m["note"]
        elif m := STATUS_RE.match(line):
            name, cls = split_class(m["head"].split())
            rows.append(dict(vessel_raw=" ".join(name).upper(), cls=cls, source_page=page,
                             status=STATUS_CODES[m["status"].lower()]))
    # notes name the ship loosely ("Wilde Swan" for WYLDE SWAN): match on the closest name
    keys = {re.sub(r"[^A-Z]", "", r["vessel_raw"]): r for r in rows}
    for name, note in notes.items():
        hit = difflib.get_close_matches(name, list(keys), n=1, cutoff=0.85)
        if hit:
            keys[hit[0]]["review_note"] = f"results note: {note}"
    for r in rows:
        r["race_number"] = src.race_number
    return rows


# -------------------------------------------------------------- csv table
# Results published only as an HTML table in an STI news post, saved as CSV with
# the columns: vessel, class, pos in class, pos overall, finish date, finish time,
# elapsed "dd hh mm ss", corrected "dd hh mm ss".
def parse_csv_table(src: Source) -> list[dict]:
    with (DATA / src.path).open(encoding="utf-8", newline="") as fh:
        table = list(csv.reader(fh))[1:]
    rows = []
    for cells in table:
        vessel, cls, p_in, p_oa, date, clock, elapsed, corrected = (cells + [""] * 8)[:8]
        row = dict(vessel_raw=vessel.strip(), source_page=1)
        if "/" in cls:
            row["division"] = cls                              # "C/D" started together
        else:
            row["cls"] = cls
        status = next((STATUS_CODES[v.strip().lower()] for v in (p_in, date) if v.strip().lower() in STATUS_CODES),
                      None)
        if status:
            rows.append(dict(row, status=status))
            continue
        row["finish_date"] = (pd.to_datetime(date, format="%B %d, %Y" if "," in date else "%d/%m/%Y")
                              .strftime("%Y-%m-%d") if date else None)
        row["finish_time"] = clock if re.fullmatch(r"\d\d:\d\d:\d\d", clock) else None
        if not elapsed and not corrected:
            rows.append(dict(row, status="unknown", needs_review=1,
                             review_note="listed with a finish date but no times"))
            continue
        row.update(status="finished", pos_in_class=int(float(p_in)), pos_overall=int(float(p_oa)),
                   elapsed_raw=elapsed, corrected_raw=corrected,
                   elapsed_s=to_seconds(*map(int, elapsed.split())),
                   corrected_s=to_seconds(*map(int, corrected.split())))
        rows.append(row)
    for r in rows:
        r["race_number"] = src.race_number
    return rows


# ------------------------------------------------------------------ public
PARSERS = {"class_first": parse_class_first, "vessel_first": parse_vessel_first, "far_east": parse_far_east,
           "sti_2025": parse_sti_2025, "csv_table": parse_csv_table}

COLUMNS = ["source_path", "source_page", "extraction", "year", "event_slug", "event_name",
           "race_number", "race_name", "race_kind", "vessel_raw", "cls", "division", "status",
           "pos_in_class", "pos_overall", "is_tied", "finish_date", "finish_time", "finish_utc",
           "elapsed_raw", "corrected_raw", "elapsed_s", "corrected_s",
           "rating", "finished_at_time_limit", "needs_review", "review_note"]


def parse_source(src: Source) -> pd.DataFrame:
    df = pd.DataFrame(PARSERS[src.layout](src))
    df = df.assign(source_path=src.path, extraction=src.extraction, year=src.year,
                   event_slug=src.event_slug, event_name=src.event_name, race_kind=src.race_kind)
    if src.race_name:
        df["race_name"] = src.race_name
    df = df.reindex(columns=COLUMNS)
    # Several reports print the same table twice, sorted by class and then overall
    # (2023 R3, 2024 R3). Keep the first copy of each identical row.
    return df.drop_duplicates(subset=[c for c in COLUMNS if c != "source_page"]).reset_index(drop=True)


def _add_note(df, mask, note):
    df.loc[mask, "needs_review"] = 1
    df.loc[mask, "review_note"] = df.loc[mask, "review_note"].fillna("").str.cat(
        pd.Series(note, index=df.index)[mask], sep="; ").str.strip("; ")


def finalize(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-row repairs and checks; every change is noted in review_note."""
    df = df.copy()
    df["needs_review"] = df["needs_review"].fillna(0).astype(int)
    df["review_note"] = df["review_note"].replace("", None)
    df["vessel_key"] = df["vessel_raw"].str.upper().str.replace(r"[^A-Z0-9()]+", " ", regex=True).str.strip()
    df["race_key"] = (df["event_slug"] + "/" + df["race_number"].fillna(0).astype(int).astype(str)
                      + "/" + df["race_kind"])

    # class missing (OCR or 2004's unclassed non-starters): take it from the same
    # vessel's other races in the same event, when that is unambiguous
    known = (df.dropna(subset=["cls"]).groupby(["event_slug", "vessel_key"])["cls"]
             .agg(lambda s: s.iloc[0] if s.nunique() == 1 else None))
    fill = df["cls"].isna() & df["division"].isna()
    inferred = df.loc[fill].set_index(["event_slug", "vessel_key"]).index.map(known.to_dict().get)
    df.loc[fill, "cls"] = list(inferred)
    _add_note(df, fill & df["cls"].notna() & (df["extraction"] == "ocr"), "class inferred from other races")
    _add_note(df, df["cls"].isna() & df["division"].isna() & (df["status"] == "finished"), "class unknown")
    # B and D never race as one class (2018 Far East prints "Class B/D"); kept as
    # printed but flagged, so a person decides the class from the vessel and page
    _add_note(df, df["division"].isin(IMPOSSIBLE_DIVISIONS),
              "combined class " + df["division"].fillna("") + " is not possible; check the class")

    df["finish_utc"] = pd.to_datetime(df["finish_date"] + " " + df["finish_time"].fillna(""),
                                      errors="coerce", format="mixed")
    df.loc[df["finish_time"].isna(), "finish_utc"] = pd.NaT

    # No check or repair against a shared class start: vessels in one class do not
    # always start at the same moment, so finish - elapsed can differ legitimately,
    # and an unreadable elapsed time is left for a person to read off the page.

    # corrected must rise with overall position. Rows that share a position are
    # sorted by corrected time, highest first, with a stable sort. Highest first
    # keeps an OCR-misread position from flagging the correct ship next to the
    # tie; those tied rows already carry "duplicate overall position". The stable
    # sort keeps the flags of one race independent of the other sources.
    fin = df[(df["status"] == "finished") & df["pos_overall"].notna() & df["corrected_s"].notna()]
    for _, g in fin.sort_values(["pos_overall", "corrected_s"], ascending=[True, False],
                                kind="stable").groupby("race_key"):
        c = g["corrected_s"].to_numpy()
        prev_ok = pd.Series(c).diff().fillna(0).to_numpy() >= 0
        next_ok = (-pd.Series(c).diff(-1)).fillna(0).to_numpy() >= 0
        _add_note(df, df.index.isin(g.index[~(prev_ok & next_ok)]), "corrected time out of order with position")
    ratio = df["corrected_s"] / df["elapsed_s"]
    _add_note(df, (ratio < 0.25) | (ratio > 4), "corrected/elapsed ratio implausible")

    # in OCR'd rows, a position beyond the number of finishers is a misread ("88" for
    # "38"). Text rows keep it: the 2025 reports rank retired ships too (BELEM is 34th of
    # 33 finishers in R2).
    n_fin = df.groupby("race_key")["status"].transform(lambda s: (s == "finished").sum())
    over = (df["race_kind"] == "leg") & (df["extraction"] == "ocr") & (df["pos_overall"] > n_fin)
    _add_note(df, over, "overall position " + df["pos_overall"].astype("Int64").astype(str)
              + " exceeds finishers, dropped")
    df.loc[over, "pos_overall"] = None

    # ties: same overall position and same corrected time (2009 Atlantic R1)
    dup = df.dropna(subset=["pos_overall"]).duplicated(["race_key", "pos_overall"], keep=False)
    dup = dup.reindex(df.index, fill_value=False)
    same_time = df.groupby(["race_key", "pos_overall"])["corrected_s"].transform("nunique") == 1
    df["is_tied"] = (dup & same_time).astype(int)
    _add_note(df, dup & ~same_time, "duplicate overall position")

    # time limit: most finishers of a class share one (latest) finish instant
    df["finished_at_time_limit"] = 0
    for (rk, c), g in df[df["finish_utc"].notna() & (df["status"] == "finished")].groupby(["race_key", "cls"]):
        top = g["finish_utc"].value_counts()
        if top.iloc[0] >= 3 and top.index[0] == g["finish_utc"].max():
            df.loc[g.index[g["finish_utc"] == top.index[0]], "finished_at_time_limit"] = 1

    return df


def load_results(sources: list[Source] = SOURCES, reviews: bool = True) -> pd.DataFrame:
    """Every parsed row. With reviews=True (the default), the hand corrections from
    __data_store/__ocr_review/ are applied (see ocr_review.py); the review app
    passes False to see the rows as parsed."""
    frames = [parse_source(s) for s in sources]
    df = pd.concat([f for f in frames if not f.empty], ignore_index=True)
    for src in sources:
        if src.note:
            m = df["source_path"] == src.path
            df.loc[m, "review_note"] = df.loc[m, "review_note"].fillna("").str.cat(
                pd.Series(src.note, index=df.index)[m], sep="; ").str.strip("; ")
    if not reviews:
        return finalize(df)
    return settle_reviews(finalize(apply_reviews(df)))


if __name__ == "__main__":
    res = load_results()
    summary = (res.groupby(["year", "event_slug", "race_number", "race_kind"], dropna=False)
               .agg(rows=("vessel_raw", "size"),
                    finished=("status", lambda s: (s == "finished").sum()),
                    max_pos=("pos_overall", "max"),
                    review=("needs_review", "sum")))
    pd.set_option("display.width", 200, "display.max_rows", 200)
    print(summary)
    print(f"\n{len(res)} rows, {res['needs_review'].sum()} flagged for review")
