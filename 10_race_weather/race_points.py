"""Where each race leg started and finished at sea: the points to pull the weather for.

The start and finish lines are set off the port, not in it. route() in 08_leg_distances/route.py
(leg-distances branch, PR #17) already finds them: the first and last points of the routed course
OFFSHORE_NM from land, or OFFSHORE_NM along the course where a port's approach is coastal (an
archipelago such as Turku's). Here OFFSHORE_NM is set to 10 nm instead of its 5 nm default, so
the points sit clear of the coast and on sea cells of the ERA5 grids (0.25° wind, 0.5° waves).

The time columns come from race_windows.csv (start_utc, end_utc = last finish) plus the first
finish of each leg, read from the database with the same filter as race_windows.py. They define
the start phase (start_utc to start_utc + START_PHASE_H) and the finish phase (first to last
finish) that fetch_point_weather.py marks on its rows.

Writes race_points.csv: one row per leg, with start and finish points, coastal flags and times.

    uv run --project 10_race_weather python 10_race_weather/race_points.py
"""

from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DB = ROOT / "__data_store" / "__database" / "tallships.db"
ROUTE_PY = ROOT / "08_leg_distances" / "route.py"
OFFSHORE_NM = 10


def load_route():
    """route.py as a module, with its start/finish line distance set to OFFSHORE_NM."""
    if not ROUTE_PY.exists():
        raise SystemExit(f"{ROUTE_PY} not found: it comes from the leg-distances branch (PR #17)")
    spec = importlib.util.spec_from_file_location("route", ROUTE_PY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.OFFSHORE_NM = OFFSHORE_NM  # read by route() at call time
    return module


def first_finishes() -> pd.Series:
    """Earliest finish per leg, from the same rows race_windows.py uses for the last one."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    e = pd.read_sql("""
        SELECT e.race_id, e.finish_utc
        FROM race_entry e JOIN race r USING (race_id)
        WHERE r.kind = 'leg' AND e.status = 'finished' AND e.finish_utc IS NOT NULL
          AND e.elapsed_s > 0 AND e.needs_review = 0
    """, con)
    con.close()
    return pd.to_datetime(e.finish_utc).groupby(e.race_id).min().dt.floor("h").rename("first_finish_utc")


def main() -> None:
    route = load_route()
    legs = pd.read_csv(HERE / "legs.csv").dropna(subset=["start_lat"])
    rows = []
    for leg in legs.itertuples():
        _, info = route.route(leg.start_lat, leg.start_lon, leg.finish_lat, leg.finish_lon)
        (s_lat, s_lon), (f_lat, f_lon) = info["start_line"], info["finish_line"]
        rows.append({"race_id": leg.race_id, "start_point_lat": round(float(s_lat), 4),
                     "start_point_lon": round(float(s_lon), 4), "finish_point_lat": round(float(f_lat), 4),
                     "finish_point_lon": round(float(f_lon), 4), "coastal_start": info["coastal_start"],
                     "coastal_finish": info["coastal_finish"]})
        print(f"{leg.race_id:>3} {leg.year} {leg.start_port:>14} → {leg.finish_port:<14} "
              f"start ({float(s_lat):.2f}, {float(s_lon):.2f})  finish ({float(f_lat):.2f}, {float(f_lon):.2f})"
              f"{'  coastal start' if info['coastal_start'] else ''}"
              f"{'  coastal finish' if info['coastal_finish'] else ''}")

    windows = pd.read_csv(HERE / "race_windows.csv")
    out = (windows[["race_id", "year", "race_name", "start_port", "finish_port", "start_utc", "end_utc"]]
           .merge(pd.DataFrame(rows), on="race_id")
           .merge(first_finishes(), left_on="race_id", right_index=True, how="left"))
    out.to_csv(HERE / "race_points.csv", index=False)
    print(f"wrote race_points.csv: {len(out)} legs, {out.start_utc.notna().sum()} with a time window")


if __name__ == "__main__":
    main()
