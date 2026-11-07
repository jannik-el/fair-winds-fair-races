# Vessel annotation app

Streamlit app for filling in LOA, sail area, gross tonnage, displacement, beam, draught and rig type
for the 145 most-raced vessels (`__data_store/__vessel_metrics/vessel_metrics.csv`).

```bash
uv run --project 05_annotation streamlit run 05_annotation/app.py
```

## How it works

1. Pick your name in the sidebar. You get a random vessel from **your share** of the pool
   (the vessels are split evenly and deterministically across the team, so nobody does the
   same ship twice). Class A/B vessels are drawn first, and every share has the same number
   of them. Turn on "Draw from the whole pool" once your share is empty.
2. **Dimensions**: LOA and sail area are required; GT, displacement, beam and draught are optional.
   Use metric units. Each value needs a source URL. Scraped values are pre-filled, so
   check them against the source.
3. **Image**: images are read from `__data_store/__vessel_images/<slug>.jpg` (also
   `<slug>_2.jpg`, ...). The slug is the lowercase, ASCII name with hyphens:
   `Dar Młodzieży` → `dar-mlodziezy` (`store.slug`). If there is no image, add one by
   URL, file upload or clipboard paste. It is saved when you save the annotation.
4. **Rig**: choose a rig type. If you're unsure, answer the questions in the tree
   (`rig_tree.py`) and accept its suggestion.
5. **Save** or **Skip**. A skipped vessel goes to the back of your queue.
6. **← Previous / Next →** in the sidebar step back through the vessels you saved or skipped.
   A saved vessel opens with its annotation filled in. Saving it again adds a new version,
   and the latest version is the one used in the database.

## Where the data goes

Each save is one JSON line in `__data_store/__annotations/<your-name>.jsonl`. **Commit and
push that file.** There is one file per person, so pulls never conflict.

`02_parsing/build_database.py` loads these into the `vessel_annotation` table, which keeps
every annotation with its sources. It also copies the latest annotation per vessel onto
`vessel` (`rig`, `loa_m`, `sail_area_m2`, `gt`, `displacement_t`, `beam_m`, `draught_m`, `image_path`).
Annotations are matched to vessels by name, not by `vessel_id`.

## Reviewing the annotations

`06_annotation_review/annotation_review.ipynb` reads the `.jsonl` files directly (no database rebuild needed) and
shows progress per annotator and class, skipped vessels, re-annotations, missing sources,
values that disagree with the scraped ones or look implausible, rig vs class, and the
distributions of every annotated field.
