"""When and where each race leg was sailed: the window to pull the weather for.

The database has no start dates, but most finishes carry a finish timestamp (finish_utc) and an
elapsed time, so start = finish - elapsed. The classes start separately (usually minutes to an
hour apart), and a few rows are parse errors, so the start of a class is the median over its
finishes, and the leg starts with the earliest class. The leg ends with its latest finish; on a
leg with a time limit that is the limit, since ships still at sea are scored there.

Start and finish coordinates come from legs.csv (copied from 08_leg_distances/legs.csv on the
leg-distances branch, hand-checked per leg).

Writes race_windows.csv: race_id, year, ports and coordinates, start_utc, end_utc, hours, and
the number of finish timestamps behind the window.

    uv run --project 10_race_weather python 10_race_weather/race_windows.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
DB = HERE.parent / "__data_store" / "__database" / "tallships.db"


def main() -> None:
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    e = pd.read_sql("""
        SELECT e.race_id, e.class, e.finish_utc, e.elapsed_s
        FROM race_entry e JOIN race r USING (race_id)
        WHERE r.kind = 'leg' AND e.status = 'finished' AND e.finish_utc IS NOT NULL
          AND e.elapsed_s > 0 AND e.needs_review = 0
    """, con)
    con.close()
    e["finish"] = pd.to_datetime(e.finish_utc)
    e["start"] = e.finish - pd.to_timedelta(e.elapsed_s, unit="s")

    class_start = e.groupby(["race_id", "class"]).start.median()
    windows = pd.DataFrame({
        "start_utc": class_start.groupby(level=0).min().dt.floor("h"),
        "end_utc": e.groupby("race_id").finish.max().dt.ceil("h"),
        "n_finishes": e.groupby("race_id").size(),
    })
    windows["hours"] = (windows.end_utc - windows.start_utc).dt.total_seconds() / 3600

    legs = pd.read_csv(HERE / "legs.csv")
    out = legs[["race_id", "year", "race_name", "start_port", "start_lat", "start_lon",
                "finish_port", "finish_lat", "finish_lon"]].merge(
        windows, left_on="race_id", right_index=True, how="left")
    out.to_csv(HERE / "race_windows.csv", index=False)

    usable = out.dropna(subset=["start_lat", "start_utc"])
    print(f"{len(out)} legs; {len(usable)} with both coordinates and a time window")
    print(f"window length: median {usable.hours.median():.0f} h, "
          f"{usable.hours.min():.0f}-{usable.hours.max():.0f} h")
    missing = out[out.start_utc.isna() | out.start_lat.isna()]
    if len(missing):
        print("no window:", ", ".join(f"{r.race_id} ({r.race_name})" for r in missing.itertuples()))


if __name__ == "__main__":
    main()
