"""Streamlit app for annotating vessel attributes: LOA, sail area, GT, displacement and rig.

Run from the repo root:
    uv run --project 05_annotation streamlit run 05_annotation/app.py

Each annotator gets random vessels from their own share of the pool, so two
people never work on the same ship. Saved annotations go to
__data_store/__annotations/<annotator>.jsonl -- commit and push that file.
"""

from __future__ import annotations

import os
import re

import pandas as pd
import streamlit as st
from PIL import Image
from streamlit_paste_button import paste_image_button

import rig_tree
import store

st.set_page_config(page_title="Vessel annotation", page_icon="⛵", layout="wide")
URL = re.compile(r"^https?://\S+$")


@st.cache_data
def load_pool() -> pd.DataFrame:
    return store.load_pool()


def clean(value):
    """NaN from the CSV -> None, so widgets show an empty field."""
    return None if value is None or pd.isna(value) else value


# --------------------------------------------------------------- sidebar
pool = load_pool()
annotations = store.read_annotations()

with st.sidebar:
    st.header("Annotator")
    saved = st.query_params.get("annotator")
    annotator = st.selectbox("Who is annotating?", store.TEAM,
                             index=store.TEAM.index(saved) if saved in store.TEAM else None,
                             placeholder="Select your name")
    if annotator is None:
        st.info("Select your name to start.")
        st.stop()
    st.query_params["annotator"] = annotator
    whole_pool = st.toggle("Draw from the whole pool", help="Off: only your share of the vessels. "
                           "Turn on when your share is done and you want to help the others.")

    done = annotations[annotations["status"] == "done"]
    n_done = pool["name"].isin(done["vessel_name"]).sum()
    my_share = pool[pool["owner"] == annotator]
    my_left = (~my_share["name"].isin(done["vessel_name"])).sum()
    st.metric("Vessels done (team)", f"{n_done} / {len(pool)}")
    st.progress(n_done / len(pool))
    my_priority = my_share[my_share["class"].isin(store.PRIORITY_CLASSES)]
    st.metric("Left in your share", int(my_left),
              help="Class A/B vessels are drawn first, then C/D.")
    st.caption(f"Class A/B left: {int((~my_priority['name'].isin(done['vessel_name'])).sum())} "
               f"of {len(my_priority)}")
    st.caption(f"You have saved {(done['annotator'] == annotator).sum()} annotations. "
               f"Commit `{os.path.relpath(store.annotation_file(annotator), store.ROOT)}` and push to share them.")

    if st.button("Draw another vessel", width="stretch"):
        st.session_state.vessel = store.pick_vessel(pool, annotations, annotator, whole_pool,
                                                    exclude=st.session_state.get("vessel"))

    # The vessels this annotator saved or skipped, oldest first, read from their file so it
    # survives a page reload. Back/forward step through it; a fresh draw sits after the end.
    mine = annotations[annotations["annotator"] == annotator].sort_values("timestamp")
    history = mine.drop_duplicates("vessel_name", keep="last")["vessel_name"].tolist()
    current = st.session_state.get("vessel")
    pos = history.index(current) if current in history else len(history)

    def go_to(vessel_name: str):
        st.session_state.vessel = vessel_name

    back, forward = st.columns(2)
    back.button("← Previous", width="stretch", disabled=pos == 0, on_click=go_to,
                args=(history[pos - 1] if pos > 0 else None,), help="Go back to a vessel you already did")
    forward.button("Next →", width="stretch", disabled=pos >= len(history) - 1, on_click=go_to,
                   args=(history[pos + 1] if pos < len(history) - 1 else None,))

if st.session_state.get("vessel") is None or st.session_state.get("vessel_for") != annotator:
    st.session_state.vessel = store.pick_vessel(pool, annotations, annotator, whole_pool)
    st.session_state.vessel_for = annotator
if st.session_state.vessel is None:
    st.success("Nothing left to annotate here. Turn on 'Draw from the whole pool' in the sidebar to help others.")
    st.stop()

vessel = pool.set_index("name").loc[st.session_state.vessel]
name = st.session_state.vessel
key = store.slug(name)  # widget keys are per vessel, so drawing a new one starts with a clean form


def next_vessel():
    st.session_state.vessel = None


# ----------------------------------------------------------------- header
st.title(f"⛵ {name}")
st.caption(f"Class {vessel['class']} · {vessel['races']} race entries · share of {vessel['owner']}")
query = name.replace(" ", "+")
links = [f"[Google](https://www.google.com/search?q={query}+tall+ship)",
         f"[Images](https://www.google.com/search?tbm=isch&q={query}+tall+ship)",
         f"[Wikipedia search](https://en.wikipedia.org/w/index.php?search={query}+ship)"]
if isinstance(vessel["sti_url"], str):
    links.insert(0, f"[STI page]({vessel['sti_url']})")
st.markdown(" · ".join(links))

# Coming back to a vessel that was already saved: start from that annotation, not the scrape.
saved_rows = annotations[(annotations["vessel_name"] == name) & (annotations["status"] == "done")]
previous = saved_rows.sort_values("timestamp").iloc[-1] if len(saved_rows) else None
if previous is not None:
    st.info(f"Already annotated by {previous['annotator']} on {previous['timestamp'][:10]}. The form shows "
            "that annotation. Saving again adds a new version, and the latest one is used.")
prefill_from = previous if previous is not None else vessel

# ---------------------------------------------------------------- metrics
st.subheader("1. Dimensions")
st.caption("Metric units only. LOA and sail area are required; GT, displacement, beam and draught only if you find them. "
           "Every value needs the URL you took it from. Pre-filled values were scraped: check them against the source.")

values, sources = {}, {}
for field, label in store.METRICS.items():
    required = field in store.REQUIRED
    left, right = st.columns([1, 2])
    prefill = clean(prefill_from.get(field))
    values[field] = left.number_input(label + (" *" if required else ""), min_value=0.0, step=0.1, format="%.2f",
                                      value=float(prefill) if prefill is not None else None, key=f"{field}_{key}")
    sources[field] = right.text_input(f"Source URL for {label.split(' (')[0]}",
                                      value=clean(prefill_from.get(f"{field}_source")) or "",
                                      placeholder="https://...", key=f"{field}_src_{key}").strip()
    if prefill is not None and previous is None:
        st.caption(f"↑ pre-filled from vessel_metrics.csv: {prefill:g}")

# ----------------------------------------------------------------- images
st.subheader("2. Image")
existing = store.images_for(name)
pending_key = f"pending_{key}"


def offer(image: Image.Image, origin: str, token: str):
    """Make `image` the pending one, unless this exact upload/paste was offered before.

    The uploader and the paste button return their value again on every rerun;
    without this a discarded image would come straight back.
    """
    seen = st.session_state.setdefault(f"seen_{key}", set())
    if token not in seen:
        seen.add(token)
        st.session_state[pending_key] = (image, origin)


def add_image_ui():
    """Three ways to add an image; the result waits in session state until the annotation is saved."""
    by_url, by_upload, by_paste = st.tabs(["Image URL", "Upload file", "Paste from clipboard"])
    with by_url:
        url = st.text_input("Image URL", placeholder="https://...jpg", key=f"img_url_{key}").strip()
        if st.button("Fetch image", key=f"fetch_{key}", disabled=not url):
            try:
                st.session_state[pending_key] = (store.fetch_image(url), url)
            except Exception as error:  # bad URL, not an image, network down: tell the user, don't crash
                st.error(f"Could not load an image from that URL: {error}")
    with by_upload:
        file = st.file_uploader("Image file", type=sorted(e.lstrip(".") for e in store.IMAGE_EXTS),
                                key=f"upload_{key}")
        if file is not None:
            offer(Image.open(file), f"upload: {file.name}", file.file_id)
    with by_paste:
        st.caption("Copy an image (right-click → Copy image, or a screenshot), then click the button.")
        pasted = paste_image_button("📋 Paste image", key=f"paste_{key}")
        if pasted.image_data is not None:
            offer(pasted.image_data, "clipboard paste", str(hash(pasted.image_data.tobytes())))
    image_source = st.text_input("Where is the image from? (page URL)", key=f"img_src_{key}",
                                 help="For uploads and pastes: the page you found the image on.").strip()
    return image_source


if existing:
    cols = st.columns(min(len(existing), 3))
    for i, path in enumerate(existing):
        cols[i % len(cols)].image(str(path), caption=path.name, width="stretch")
    with st.expander("Add another image (optional)"):
        image_page = add_image_ui()
else:
    st.warning("No image for this vessel yet. Add one: it's needed to decide the rig.")
    image_page = add_image_ui()

pending = st.session_state.get(pending_key)
if pending is not None:
    st.image(pending[0], caption=f"New image ({pending[1]}), saved together with the annotation", width=500)
    if st.button("Discard new image", key=f"discard_{key}"):
        del st.session_state[pending_key]
        st.rerun()

# -------------------------------------------------------------------- rig
st.subheader("3. Rig")
rig_key, tree_key = f"rig_{key}", f"tree_{key}"
st.session_state.setdefault(tree_key, [])
if previous is not None and previous["rig"] in rig_tree.RIGS:
    st.session_state.setdefault(rig_key, previous["rig"])
path: list[tuple[str, str]] = st.session_state[tree_key]  # (question node, answer label)


def answer(node: str, label: str):
    st.session_state[tree_key] = path + [(node, label)]


def use_rig(rig: str):
    st.session_state[rig_key] = rig


def current_node() -> str:
    node = rig_tree.ROOT
    for asked, label in path:
        node = dict(rig_tree.TREE[asked]["answers"] + [("I can't tell", rig_tree.UNSURE)])[label]
    return node


with st.expander("Not sure? Answer a few questions about the picture", expanded=not existing and pending is None):
    node = current_node()
    for asked, label in path:
        st.markdown(f"- {rig_tree.TREE[asked]['question']} → **{label}**")
    if rig_tree.is_leaf(node):
        st.success(f"Suggested rig: **{node}**")
        st.button(f"Use “{node}”", key=f"use_{key}", type="primary", on_click=use_rig, args=(node,))
    else:
        spec = rig_tree.TREE[node]
        st.markdown(f"**{spec['question']}**")
        st.caption(spec["help"])
        cols = st.columns(len(spec["answers"]) + 1)
        for col, (label, _) in zip(cols, spec["answers"] + [("I can't tell", None)]):
            col.button(label, key=f"ans_{key}_{node}_{label}", on_click=answer, args=(node, label), width="stretch")
    if path:
        back, restart = st.columns(2)
        back.button("← Back", key=f"back_{key}", on_click=lambda: st.session_state.update({tree_key: path[:-1]}))
        restart.button("Start over", key=f"restart_{key}", on_click=lambda: st.session_state.update({tree_key: []}))
    with st.popover("Show the whole tree"):
        st.graphviz_chart(rig_tree.to_dot([n for n, _ in path] + [node]))

rig = st.selectbox("Rig type *", rig_tree.RIGS, index=None, placeholder="Choose the rig", key=rig_key)
notes = st.text_area("Notes (optional)", key=f"notes_{key}", value=clean(prefill_from.get("notes")) or "",
                     placeholder="Anything odd: conflicting sources, LOA incl. bowsprit, rig changed over the years...")


# ------------------------------------------------------------------- save
def problems() -> list[str]:
    errors = []
    for field, label in store.METRICS.items():
        value, source = values[field], sources[field]
        if field in store.REQUIRED and not value:
            errors.append(f"{label} is required (skip the vessel if you can't find it).")
        if value and not URL.match(source):
            errors.append(f"{label} needs a source URL starting with http(s)://.")
    if rig is None:
        errors.append("Choose a rig type ('Unsure' is allowed).")
    if not existing and pending is None:
        errors.append("Add an image of the vessel.")
    return errors


st.divider()
save_col, skip_col = st.columns([1, 1])
if save_col.button("💾 Save annotation", type="primary", width="stretch"):
    errors = problems()
    if errors:
        for e in errors:
            st.error(e)
    else:
        added = None
        if pending is not None:
            added = str(store.save_image(name, pending[0]))
        suggestion = current_node()
        store.append_annotation({
            "vessel_name": name,
            "vessel_id": int(vessel["vessel_id"]),  # at the time of annotation; match on the name
            "annotator": annotator,
            "status": "done",
            **{f: values[f] or None for f in store.METRICS},
            **{f"{f}_source": sources[f] if values[f] else None for f in store.METRICS},
            "rig": rig,
            "rig_tree_answers": [[rig_tree.TREE[n]["question"], a] for n, a in path],
            "rig_tree_suggestion": suggestion if rig_tree.is_leaf(suggestion) else None,
            "image_files": [str(p.relative_to(store.DATA)) for p in existing] + ([added] if added else []),
            "image_added": added,
            "image_added_source": pending[1] if added else None,  # image URL, or upload/paste
            "image_page_url": (image_page or None) if added else None,
            "notes": notes.strip() or None,
        })
        st.toast(f"Saved {name}")
        next_vessel()
        st.rerun()

with skip_col.popover("⏭ Skip this vessel", width="stretch"):
    reason = st.text_input("Why? (optional)", key=f"skip_reason_{key}", placeholder="e.g. no sail area anywhere")
    if st.button("Skip", key=f"skip_{key}"):
        store.append_annotation({"vessel_name": name, "vessel_id": int(vessel["vessel_id"]),
                                 "annotator": annotator, "status": "skipped", "notes": reason.strip() or None})
        next_vessel()
        st.rerun()
