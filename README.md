# Fair Winds, Fair Races? A Data-Driven Review of the Tall Ships Races Rating

Project for the course _Data in the Wild_ (MSc Data Science, IT University of Copenhagen), group **seal-team**:
Adam Rosenørn, Cosmin Spânu, Jannik Elsäßer, João Pedro Maia and Martin Andreassen.

**Report:** [07_report/report.pdf](07_report/report.pdf)

## Repository

The project is a pipeline of stages, each in its own numbered folder.

| Folder                                       | Stage                                                                      |
| -------------------------------------------- | -------------------------------------------------------------------------- |
| [01_scraping](01_scraping/)                   | Download the result and prize PDFs, and vessel data from Wikipedia and STI |
| [02_parsing](02_parsing/)                     | Triage, OCR and parse the result PDFs, and build the SQLite database       |
| [03_eda](03_eda/)                             | First exploration of the race results                                      |
| [04_proposal](04_proposal/)                   | Project proposal                                                           |
| [05_annotation](05_annotation/)               | Streamlit app for annotating vessel characteristics and rig type           |
| [06_annotation_review](06_annotation_review/) | Review of the annotations                                                  |
| [07_report](07_report/)                       | The report (Typst), and the scripts that generate its figures and numbers  |
| [08_leg_distances](08_leg_distances/)         | Routing between ports for the leg distances                                |
| [09_ocr_review](09_ocr_review/)               | App for checking the OCR-parsed results against the PDFs                   |
| [09_time_prediction](09_time_prediction/)     | Predicting elapsed time from vessel characteristics                        |
| [10_race_gps](10_race_gps/)                   | YB Tracking GPS tracks, course marks and course distances                  |
| [10_race_weather](10_race_weather/)           | ERA5 wind and wave data for each leg                                       |
| [11_tcf_eval](11_tcf_eval/)                   | Exploration notebooks for the TCF evaluation                               |
| `__data_store`                             | Raw and processed data, including the database `__database/tallships.db` |

## Reproducing the report

The project uses [uv](https://docs.astral.sh/uv/) (Python 3.14) and [Typst](https://typst.app/).
From the repository root:

```bash
uv sync
cd 07_report
make generated   # regenerate all figures and numbers from the database
make             # compile report.pdf
```

`make watch` recompiles the report on every change.

---

# seal-team

repo for project work

## todo

- [X] parse pdf data (joao & jannik)

  - [X] 2025 - 2015 (joao)
  - [X] 2015 - 2004 (jannik)
- [X] read wikipedia data (martin & cosmo)
- [X] download ship images (adam)
- [X] create data schemas
- [X] check 2013 data (martin)

  Our source (sailonboard.com) only has a prize list for 2013, with no times or race legs.
  STI never published result PDFs for 2013, unlike the years before and after.
  Best regards, Martin
- [X] what is rating

  - is the time correction factor (handicap)

  - [X] we can calculate this for not existing by calculating real time / corrected = handicap (also known as rating)

  - officially we will use the term "TCF" (time correction factor)
- [X] why did spaniel switch from b to c?

  - because their rig is modern but the vessel is older
- [X] review ocr data (joao & adam)
- [X] update vessel attributes (jannik)

  - add gross tonnage (where available)
  - annotate rig type
  - add loa (length over all) and sail area
  - add existing metrics into db
- [X] Leg Work, the goal is to find the leg distances between ports.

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

## data-sources

- past race results and prizes: https://www.sailonboard.com/trophies-awards-prize-winners/
  - individual 2026 results: https://sailtraininginternational.org/yb-tracking-2026/
- list of tallships on wikipedia: https://en.wikipedia.org/wiki/Tall_ship
  - note on different vessel classes: https://sailtraininginternational.org/vessels/choose-right-vessel/
  - examples of indivual ships: https://en.wikipedia.org/wiki/Alexander_von_Humboldt_II , https://en.wikipedia.org/wiki/Fryderyk_Chopin_(ship)
