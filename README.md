# seal-team
repo for project work

## todo
- [ ] parse pdf data (joao & jannik)
    - [ ] 2025 - 2015 (joao)
    - [ ] 2015 - 2004 (jannik)
- [ ] read wikipedia data (martin & cosmo)
- [ ] download ship images (adam)

- [ ] create data schemas 


# Tasks
1. Repo
2. Data Sources
 - result pdf
 - Ship attributes(wiki)
 - ship images
 - Locations
 - yb - tracker(GPS)
 - weather data(wind speed, waves)

## Research Question
1. Handicap Bias?
  - Type(A, B. C)
  - Nationality
  - Host?
  - Rig Type
    
2. Predict Handicap
 - How change?
 - Reverse Engineer? Variable importance

3. Order of ships in a race?

## Results database (for EDA)

All race results (2004–2025) are loaded into one SQLite file. It is a build artifact and not committed, so build your own copy:

```bash
uv sync
uv run python 02_parsing/build_database.py   # -> __data_store/__database/tallships.db, about a minute
```

Then query it from a notebook:

```python
import sqlite3, pandas as pd
con = sqlite3.connect("../__data_store/__database/tallships.db")
entries = pd.read_sql("SELECT * FROM v_entries", con)     # every entry, every status
handicap = pd.read_sql("SELECT * FROM v_handicap", con)   # finished race legs with both times
```

Things to know before analysing:
- `extraction = 'ocr'` rows (2010–2019) come from scanned PDFs. Anything the OCR could not read unambiguously has `needs_review = 1` and a `review_note` explaining why. Filter on these to choose how much to trust.
- `race_kind = 'series'` rows (2018, 2022–2025) are race-series totals, not single legs.
- `finished_at_time_limit = 1` means the ship was timed out, not that it sailed to the finish.

Pipeline (in `02_parsing/`): `ocr_pdfs.py` OCRs the scans once into `__data_store/__ocr_text/` (committed, so you don't need to re-run it). `results_parser.py` parses the text and OCR output into rows, and `build_database.py` loads them using `__data_store/__database/schema.sql`. To add a new results PDF, add one entry to `SOURCES` in `results_parser.py`. `02_parsing/race-pdf-results/01_pdf_overview.ipynb` gives an overview of everything that's loaded.

## data-sources

- past race results and prizes: https://www.sailonboard.com/trophies-awards-prize-winners/ 
    - individual 2026 results: https://sailtraininginternational.org/yb-tracking-2026/ 
- list of tallships on wikipedia: https://en.wikipedia.org/wiki/Tall_ship
    - note on different vessel classes: https://sailtraininginternational.org/vessels/choose-right-vessel/ 
    - examples of indivual ships: https://en.wikipedia.org/wiki/Alexander_von_Humboldt_II , https://en.wikipedia.org/wiki/Fryderyk_Chopin_(ship)

