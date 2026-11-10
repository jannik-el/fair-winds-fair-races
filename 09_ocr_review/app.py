"""Streamlit app for checking parsed race-result rows against the page they came from.

Run from the repo root:
    uv run streamlit run 09_ocr_review/app.py
    uv run streamlit run 09_ocr_review/app.py -- --focus rows.json   # only these rows

A focus file is {"<review key>": "what to fix", ...}: the app then shows just
those rows, each with its note, and counts a row done once it is saved again.

Pick a document, step through its flagged rows, and for each one compare the
parsed values with the highlighted row on the page. Correct what differs and
save. Reviews are appended to __data_store/__ocr_review/<reviewer>.jsonl --
commit and push that file. Rebuilding the database applies them:
    uv run python 02_parsing/build_database.py
"""

from __future__ import annotations

import csv
import difflib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "02_parsing"))

import locate  # noqa: E402
import ocr_review  # noqa: E402
from results_parser import DATA, load_results, ocr_cache  # noqa: E402

st.set_page_config(page_title="OCR review", page_icon="🔍", layout="wide")

TEAM = ["Jannik", "João", "Martin", "Cosmo", "Adam"]
# a combined class ("C/D": classes raced together) is stored as the division, class empty
CLASSES = ["", "A", "A+", "B", "C", "D", "B/C", "C/D"]  # no B/D: B and D never race as one class
STATUSES = ["finished", "retired", "dns", "dnf", "disqualified", "not_classified", "unknown"]
LABELS = {"vessel_raw": "Vessel", "cls": "Class", "division": "Division", "status": "Status", "pos_in_class": "Pos in class",
          "pos_overall": "Pos overall", "finish_date": "Finish date", "finish_time": "Finish time",
          "elapsed_raw": "Elapsed (DD HH MM SS)", "corrected_raw": "Corrected (DD HH MM SS)"}
ICON = {"ok": "✅", "fixed": "✏️", "drop": "🗑️", "unsure": "❓"}


# ------------------------------------------------------------------- data
@st.cache_data(show_spinner="Parsing every results document (about 30 s, once per session) ...")
def load_rows() -> tuple[pd.DataFrame, list[str]]:
    df = load_results(reviews=False)
    df["review_key"] = ocr_review.review_keys(df)
    df["occurrence"] = df.groupby(["source_path", "source_page", "vessel_raw"], sort=False).cumcount()
    # names from documents with a real text layer, to suggest for misread ones
    known = sorted(set(df.loc[df["extraction"] != "ocr", "vessel_raw"].str.upper().str.strip()))
    # build_database trusts a name printed in a text-layer document or in two or more
    # OCR'd ones, and fuzzy-matches (and flags) the rest only after parsing. Flag
    # those here too: an OCR'd name seen in no other document may be a misread.
    name = df["vessel_raw"].str.upper().str.strip()
    n_docs = df.groupby(name)["source_path"].transform("nunique")
    odd = (df["extraction"] == "ocr") & ~name.isin(known) & (n_docs < 2)
    df.loc[odd, "needs_review"] = 1
    df.loc[odd, "review_note"] = df.loc[odd, "review_note"].fillna("").str.cat(
        pd.Series("vessel name seen in no other document (misread?)", index=df.index)[odd], sep="; ").str.strip("; ")
    return df, known


@st.cache_data
def cache_page_lines(path: str, page: int) -> list[str]:
    """The lines of one page in the OCR text cache (what the parser read)."""
    lines, cur = [], None
    for line in ocr_cache(path).read_text(encoding="utf-8").splitlines():
        if m := re.fullmatch(r"=== page (\d+)", line):
            cur = int(m[1])
        elif cur == page and line.strip():
            lines.append(line.strip())
    return lines


def best_line(lines: list[str], vessel: str, occurrence: int = 0) -> str | None:
    """The line the parser read this vessel from: one starting with its exact name
    (the n-th, for a name printed twice), else the closest fuzzy match."""
    if not lines:
        return None
    exact = [l for l in lines if l.upper().startswith(vessel.upper() + " ")]
    if exact:
        return exact[min(occurrence, len(exact) - 1)]
    return max(lines, key=lambda l: locate._score(vessel, l))


# ------------------------------------------------------------- formatting
def show(v) -> str:
    if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NaT:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def parsed_values(row) -> dict:
    return {f: (int(row[f]) if f.startswith("pos_") and pd.notna(row[f]) else (row[f] if pd.notna(row[f]) else None))
            for f in ocr_review.FIELDS}


def norm_pos(s: str):
    s = s.strip()
    if not s:
        return None
    if not s.isdigit():
        raise ValueError(f"position {s!r} is not a whole number")
    return int(s)


def norm_date(s: str):
    s = s.strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d%m%Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    raise ValueError(f"finish date {s!r}: use YYYY-MM-DD or DD/MM/YYYY")


def norm_time(s: str):
    d = re.sub(r"\D", "", s)
    if not d:
        return None
    if len(d) == 4:
        d += "00"
    if len(d) != 6:
        raise ValueError(f"finish time {s!r}: use HH:MM:SS")
    h, m, sec = int(d[:2]), int(d[2:4]), int(d[4:6])
    if h > 23 or m > 59 or sec > 59:
        raise ValueError(f"finish time {s!r}: use HH:MM:SS")
    return f"{h:02d}:{m:02d}:{sec:02d}"


def norm_duration(s: str, label: str):
    d = re.sub(r"\D", "", s)
    if not d:
        return None
    if len(d) != 8:
        raise ValueError(f"{label} {s!r}: need 8 digits, DD HH MM SS")
    D, H, M, S = (int(d[i:i + 2]) for i in range(0, 8, 2))
    if H > 23 or M > 59 or S > 59:
        raise ValueError(f"{label} {s!r}: hours/minutes/seconds out of range")
    return f"{D:02d} {H:02d} {M:02d} {S:02d}"


# ---------------------------------------------------------------- sidebar
rows, known_names = load_rows()
reviews = ocr_review.load_reviews()
rows["verdict"] = rows["review_key"].map(lambda k: reviews.get(k, {}).get("verdict"))

FOCUS: dict[str, str] = {}
if "--focus" in sys.argv:
    FOCUS = json.loads(Path(sys.argv[sys.argv.index("--focus") + 1]).read_text(encoding="utf-8"))
if FOCUS:
    # only the listed rows, each open until saved again in this browser session
    started = st.session_state.setdefault("focus_started",
                                          datetime.now(timezone.utc).isoformat(timespec="seconds"))
    missing = set(FOCUS) - set(rows["review_key"])
    rows = rows[rows["review_key"].isin(FOCUS)].copy()
    rows["needs_review"] = 1
    rows["verdict"] = rows["review_key"].map(
        lambda k: reviews[k]["verdict"] if k in reviews and reviews[k]["reviewed_at"] >= started else None)
flagged = rows[rows["needs_review"] == 1]

with st.sidebar:
    st.title("🔍 OCR review")
    if FOCUS:
        st.info(f"**Focus mode:** {len(FOCUS)} rows to correct. Each counts as done once you save it.", icon="🎯")
        if missing:
            st.warning(f"Not found in the parsed data: {', '.join(sorted(missing))}")
    reviewer = st.selectbox("Reviewer", TEAM, index=None, placeholder="Who are you?")
    only_flagged = st.toggle("Flagged rows only", value=True,
                             help="Turn off to step through every row of the document. "
                                  "OCR misreads that slipped past the checks are only found that way.")
    done = flagged["verdict"].notna().sum()
    st.progress(done / max(len(flagged), 1), text=f"{done} of {len(flagged)} flagged rows reviewed")

    per_doc = (rows.assign(open=(rows["needs_review"] == 1) & rows["verdict"].isna(),
                           flag=rows["needs_review"] == 1)
               .groupby("source_path").agg(year=("year", "first"), flag=("flag", "sum"), open=("open", "sum"),
                                           ocr=("extraction", lambda s: (s == "ocr").any())))
    # Options and labels must not change between reruns: Streamlit treats a selectbox
    # whose options change as a new widget and resets it to the first entry, which
    # threw you back to another document after every save. So: fixed order, and the
    # live counts go in a caption, not in the labels.
    per_doc = (per_doc[(per_doc["flag"] > 0) | per_doc["ocr"]].reset_index()
               .sort_values(["year", "source_path"]).set_index("source_path"))
    docs = list(per_doc.index)
    if st.session_state.get("doc") not in docs:
        with_open = [d for d in docs if per_doc.at[d, "open"]]
        st.session_state["doc"] = with_open[0] if with_open else docs[0]
    doc = st.selectbox("Document", docs, key="doc",
                       format_func=lambda p: f"{per_doc.at[p, 'year']} · {Path(p).name}")
    st.caption(f"{'🟠' if per_doc.at[doc, 'open'] else '🟢'} {per_doc.at[doc, 'flag'] - per_doc.at[doc, 'open']} of "
               f"{per_doc.at[doc, 'flag']} flagged rows in this document reviewed")
    with st.expander("Open rows per document"):
        st.dataframe(per_doc.loc[per_doc["open"] > 0, ["year", "open", "flag"]]
                     .rename(index=lambda p: Path(p).name), height=250)
    st.caption("Reviews are saved to `__data_store/__ocr_review/<you>.jsonl`. Commit that file, then run "
               "`uv run python 02_parsing/build_database.py` to apply them.")

doc_rows = rows[rows["source_path"] == doc]
queue = doc_rows[doc_rows["needs_review"] == 1] if only_flagged else doc_rows
if queue.empty:
    st.info("No rows to review in this document with the current filter.")
    st.stop()

qkeys = list(queue["review_key"])
if st.session_state.get("current") not in set(doc_rows["review_key"]):
    open_keys = [k for k, v in zip(queue["review_key"], queue["verdict"]) if v is None]
    st.session_state["current"] = open_keys[0] if open_keys else qkeys[0]
current = st.session_state["current"]
row = doc_rows[doc_rows["review_key"] == current].iloc[0]


def go(key: str) -> None:
    st.session_state["current"] = key


def next_open(after: str) -> str | None:
    i = qkeys.index(after) if after in qkeys else -1
    for k in qkeys[i + 1:] + qkeys[:i + 1]:
        if k != after and pd.isna(queue.loc[queue["review_key"] == k, "verdict"].iloc[0]):
            return k
    return None


def go_doc(path: str) -> None:
    st.session_state["doc"] = path
    st.session_state.pop("current", None)


# ------------------------------------------------------------- navigation
if not (queue["verdict"].isna() & (queue["needs_review"] == 1)).any():
    later = [d for d in docs[docs.index(doc) + 1:] + docs[:docs.index(doc)] if per_doc.at[d, "open"]]
    done_box = st.container(border=True)
    done_box.success("All flagged rows in this document are reviewed.", icon="🎉")
    if later:
        done_box.button(f"Go to next document with open rows: {Path(later[0]).name} ({per_doc.at[later[0], 'open']})",
                        type="primary", on_click=go_doc, args=(later[0],))
    else:
        done_box.markdown("**That was the last one** — every flagged row is reviewed.")

pos = qkeys.index(current) if current in qkeys else None
nav = st.columns([1, 1, 1.4, 5])
nav[0].button("◀ Prev", disabled=not pos, use_container_width=True, on_click=go,
              args=(qkeys[(pos or 0) - 1],))
nav[1].button("Next ▶", disabled=pos is None or pos >= len(qkeys) - 1, use_container_width=True, on_click=go,
              args=(qkeys[min((pos or 0) + 1, len(qkeys) - 1)],))
nxt = next_open(current)
nav[2].button("Next unreviewed ⏭", disabled=nxt is None, use_container_width=True, on_click=go, args=(nxt,))
nav[3].markdown(f"Row **{(pos or 0) + 1}** of {len(qkeys)} in this document" if pos is not None
                else "_(row outside the current filter)_")

review = reviews.get(current)
race = f"{row['event_name']} · " + ("series" if row["race_kind"] == "series" else
                                    f"Race {show(row['race_number']) or '?'}" + (f" ({row['race_name']})"
                                                                                 if pd.notna(row["race_name"]) else ""))
st.subheader(f"{row['vessel_raw']}")
if FOCUS:
    st.error(f"**To fix:** {FOCUS[current]}", icon="🛠️")
st.caption(f"{race} · page {show(row['source_page'])} · read with {row['extraction']}")
if pd.notna(row["review_note"]):
    for note in str(row["review_note"]).split("; "):
        st.warning(note, icon="🚩")
if review:
    changed = ", ".join(f"{LABELS[f]} → {v!r}" for f, v in (review.get("changes") or {}).items())
    st.success(f"{ICON[review['verdict']]} {ocr_review.VERDICTS[review['verdict']]} — {review['reviewer']}, "
               f"{review['reviewed_at'][:16].replace('T', ' ')}" + (f" · {changed}" if changed else "")
               + (f" · “{review['note']}”" if review.get("note") else ""))

# ------------------------------------------------------------------ image
path, page = row["source_path"], int(row["source_page"]) if pd.notna(row["source_page"]) else 1
is_ocr = row["extraction"] == "ocr"
if path.endswith(".csv"):
    st.markdown("**Source row** (CSV saved from the STI news post, no page image)")
    with (DATA / path).open(encoding="utf-8", newline="") as fh:
        lines = [", ".join(r) for r in csv.reader(fh)]
    st.code("\n".join([lines[0], best_line(lines[1:], row["vessel_raw"]) or ""]), language=None)
else:
    ctl = st.columns([3, 2, 2])
    context = ctl[0].slider("Rows of context", 1, 20, 4)
    nudge = ctl[1].number_input("Shift view (rows)", -40, 40, 0,
                                help="If the highlight is on the wrong row, move the window up/down.")
    full = ctl[2].toggle("Whole page")
    ocr_line = best_line(cache_page_lines(path, page), row["vessel_raw"], int(row["occurrence"])) if is_ocr else None
    with st.spinner("Finding the row on the page ..."):
        idx, score = locate.find_row(path, page, row["vessel_raw"], is_ocr, int(row["occurrence"]), ocr_line)
        img = locate.page_image(path, page, is_ocr) if full else locate.crop(path, page, is_ocr, idx, context, nudge)
    if score < 0.6:
        st.info("The row did not match any line on the page well; the highlight may be on the wrong row. "
                "Use “Whole page” or shift the view.")
    st.image(img, width="stretch")
    if is_ocr:
        st.markdown("OCR read this line as:")
        st.code(ocr_line or "(not found)", language=None)

# ------------------------------------------------------------------- form
left, right = st.columns([3, 4])
with left:
    parsed = parsed_values(row)
    start = {**parsed, **(review.get("changes") or {} if review else {})}
    with st.form(f"form-{current}"):
        st.markdown("**Values** — fix anything that differs from the page")
        name = st.text_input(LABELS["vessel_raw"], show(start["vessel_raw"]))
        if row["vessel_raw"].upper().strip() not in known_names:
            close = difflib.get_close_matches(row["vessel_raw"].upper(), known_names, n=3, cutoff=0.6)
            st.caption("⚠️ Not a name seen in any text-layer document."
                       + (f" Closest: {', '.join(close)}" if close else ""))
        c = st.columns(3)
        combined = start["division"] if isinstance(start["division"], str) and "/" in start["division"] else None
        shown = combined or start["cls"] or ""
        cls = c[0].selectbox(LABELS["cls"], CLASSES, index=CLASSES.index(shown) if shown in CLASSES else 0,
                             help="Pick C/D (etc.) when the page prints two classes together")
        impossible = bool(combined) and combined not in CLASSES
        if impossible:
            c[0].caption(f"⚠️ Parsed as **{combined}**, which is not possible. Pick the vessel's real class.")
        status = c[1].selectbox(LABELS["status"], STATUSES, index=STATUSES.index(start["status"]))
        c = st.columns(2)
        pic = c[0].text_input(LABELS["pos_in_class"], show(start["pos_in_class"]))
        poa = c[1].text_input(LABELS["pos_overall"], show(start["pos_overall"]))
        c = st.columns(2)
        fdate = c[0].text_input(LABELS["finish_date"], show(start["finish_date"]), placeholder="YYYY-MM-DD")
        ftime = c[1].text_input(LABELS["finish_time"], show(start["finish_time"]), placeholder="HH:MM:SS")
        c = st.columns(2)
        el = c[0].text_input(LABELS["elapsed_raw"], show(start["elapsed_raw"]), placeholder="01 09 26 40")
        co = c[1].text_input(LABELS["corrected_raw"], show(start["corrected_raw"]), placeholder="01 09 26 40")
        note = st.text_input("Note (optional)", review.get("note") or "" if review else "")
        b = st.columns(3)
        save = b[0].form_submit_button("✅ Save", type="primary", use_container_width=True,
                                       help="Saves as 'matches page' if nothing was changed, else as corrected")
        drop = b[1].form_submit_button("🗑️ Not a real row", use_container_width=True)
        unsure = b[2].form_submit_button("❓ Can't read it", use_container_width=True)

    if save or drop or unsure:
        if not reviewer:
            st.error("Pick your name in the sidebar first.")
        else:
            try:
                entered = {"vessel_raw": re.sub(r"\s+", " ", name.upper()).strip() or row["vessel_raw"],
                           "cls": None if "/" in cls else (cls or None),
                           # keep a non-combined division ("A & B", 2009) when the class changes
                           "division": cls if "/" in cls else (None if combined else parsed["division"]),
                           "status": status,
                           "pos_in_class": norm_pos(pic), "pos_overall": norm_pos(poa),
                           "finish_date": norm_date(fdate), "finish_time": norm_time(ftime),
                           "elapsed_raw": norm_duration(el, "elapsed"),
                           "corrected_raw": norm_duration(co, "corrected")}
                if impossible and save and not cls:
                    raise ValueError(f"{combined} is not a valid class: pick the vessel's class before saving "
                                     "(or use “Can't read it”)")
                if entered["status"] != "finished":
                    entered["pos_in_class"] = entered["pos_overall"] = None
                elif entered["corrected_raw"] is None and save:
                    st.warning("Saved a finisher without a corrected time; the row stays flagged.")
            except ValueError as e:
                st.error(str(e))
            else:
                changes = {f: v for f, v in entered.items() if v != parsed[f]}
                verdict = "drop" if drop else "unsure" if unsure else ("fixed" if changes else "ok")
                ocr_review.save_review(reviewer, current, verdict, changes, note.strip())
                st.session_state["current"] = next_open(current) or current
                st.toast(f"{ICON[verdict]} saved {row['vessel_raw']}")
                st.rerun()

# -------------------------------------------------------------- neighbours
with right:
    st.markdown("**Same race and page** — check positions and times against neighbours; click a row to jump")
    nb = doc_rows[(doc_rows["race_key"] == row["race_key"]) & (doc_rows["source_page"] == row["source_page"])]
    table = pd.DataFrame({
        "": ["👉" if k == current else "" for k in nb["review_key"]],
        "vessel": nb["vessel_raw"], "cls": nb["cls"].fillna(nb["division"]),
        "in cls": nb["pos_in_class"].astype("Int64"), "overall": nb["pos_overall"].astype("Int64"),
        "elapsed": nb["elapsed_raw"], "corrected": nb["corrected_raw"],
        "flag": ["🚩" if f else "" for f in nb["needs_review"]],
        "review": [ICON.get(v, "") if v else "" for v in nb["verdict"]],
    })
    pick = st.dataframe(table, hide_index=True, height=520, on_select="rerun", selection_mode="single-row",
                        key=f"nb-{current}")
    if pick.selection.rows:
        target = nb["review_key"].iloc[pick.selection.rows[0]]
        if target != current:
            st.session_state["current"] = target
            st.rerun()
