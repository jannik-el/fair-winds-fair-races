"""Download the wind each race leg was sailed in (ERA5) and summarise it per leg.

ERA5 is ECMWF's hourly reanalysis on a 0.25° grid (about 25 km), 1940 to now, free from the
Copernicus Climate Data Store (CDS). Per leg one request: the 10 m wind components u and v, every
3 hours over the race window from race_windows.csv, in a box around the start and finish ports
(with a margin). Files land in era5/<race_id>.nc and are not downloaded again.

Setup, once: create a CDS account (https://cds.climate.copernicus.eu), accept the ERA5 licence on
the dataset page, and put the API token from your profile into ~/.cdsapirc:

    url: https://cds.climate.copernicus.eu/api
    key: <your-token>

Summary per leg (leg_wind.csv): the wind is sampled at points along the great circle from start
to finish port, at every time step of the window. That is a simplification: the ships were not
at every point at every time, and the course sailed bends round land and marks.
  - wind_kn_mean, wind_kn_p90: wind speed in knots
  - share_upwind / share_reach / share_downwind: share of (point, time) samples where the wind
    comes from within 60° of the course direction, 60-120°, or more than 120° (from behind)
  - mean_twa: mean angle between the course and where the wind comes from (0 = dead ahead)

    uv run --project 10_race_weather python 10_race_weather/fetch_era5.py            # a few legs
    uv run --project 10_race_weather python 10_race_weather/fetch_era5.py --all
    uv run --project 10_race_weather python 10_race_weather/fetch_era5.py --legs 1 2 3
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

HERE = Path(__file__).resolve().parent
OUT = HERE / "era5"
MARGIN_DEG = 1.5
STEP_H = 3
N_POINTS = 25
MS_TO_KN = 1.943844
PROOF_OF_CONCEPT = [1, 2, 3, 13, 20, 37]   # North Sea, Celtic, round Scotland, Baltic, Biscay


def request(row) -> dict:
    """The CDS request for one leg: u and v at 10 m, every STEP_H hours, box round the ports."""
    times = pd.date_range(row.start_utc, row.end_utc, freq=f"{STEP_H}h")
    north = max(row.start_lat, row.finish_lat) + MARGIN_DEG
    south = min(row.start_lat, row.finish_lat) - MARGIN_DEG
    west = min(row.start_lon, row.finish_lon) - MARGIN_DEG
    east = max(row.start_lon, row.finish_lon) + MARGIN_DEG
    return {
        "product_type": ["reanalysis"],
        "variable": ["10m_u_component_of_wind", "10m_v_component_of_wind"],
        "year": sorted({f"{t.year}" for t in times}),
        "month": sorted({f"{t.month:02d}" for t in times}),
        "day": sorted({f"{t.day:02d}" for t in times}),
        "time": [f"{h:02d}:00" for h in range(0, 24, STEP_H)],
        "area": [round(north, 2), round(west, 2), round(south, 2), round(east, 2)],
        "data_format": "netcdf",
        "download_format": "unarchived",
    }


def fetch(row, client) -> Path:
    target = OUT / f"{int(row.race_id)}.nc"
    if not target.exists():
        print(f"leg {int(row.race_id)}: requesting {row.start_utc} to {row.end_utc}")
        client.retrieve("reanalysis-era5-single-levels", request(row), str(target))
    return target


def great_circle(lat1, lon1, lat2, lon2, n):
    """n points from (lat1, lon1) to (lat2, lon2) on the great circle, and the bearing at each."""
    p1, l1, p2, l2 = map(np.radians, (lat1, lon1, lat2, lon2))
    d = 2 * np.arcsin(np.sqrt(np.sin((p2 - p1) / 2) ** 2
                              + np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2))
    f = np.linspace(0, 1, n)
    a, b = np.sin((1 - f) * d) / np.sin(d), np.sin(f * d) / np.sin(d)
    x = a * np.cos(p1) * np.cos(l1) + b * np.cos(p2) * np.cos(l2)
    y = a * np.cos(p1) * np.sin(l1) + b * np.cos(p2) * np.sin(l2)
    z = a * np.sin(p1) + b * np.sin(p2)
    lat, lon = np.arctan2(z, np.hypot(x, y)), np.arctan2(y, x)
    # bearing towards the next point (the last point keeps the previous bearing)
    brg = np.degrees(np.arctan2(np.sin(np.diff(lon)) * np.cos(lat[1:]),
                                np.cos(lat[:-1]) * np.sin(lat[1:])
                                - np.sin(lat[:-1]) * np.cos(lat[1:]) * np.cos(np.diff(lon)))) % 360
    return np.degrees(lat), np.degrees(lon), np.append(brg, brg[-1])


def summarise(row, ds: xr.Dataset) -> dict:
    ds = ds.rename({k: v for k, v in {"valid_time": "time", "latitude": "lat",
                                      "longitude": "lon"}.items() if k in ds.dims or k in ds.coords})
    ds = ds.sel(time=slice(row.start_utc, row.end_utc))
    lat, lon, brg = great_circle(row.start_lat, row.start_lon, row.finish_lat, row.finish_lon,
                                 N_POINTS)
    pts = dict(lat=xr.DataArray(lat, dims="p"), lon=xr.DataArray(lon, dims="p"))
    u = ds.u10.interp(**pts).values          # (time, point); NaN over land at the coast is fine
    v = ds.v10.interp(**pts).values
    speed = np.hypot(u, v) * MS_TO_KN
    wind_from = (np.degrees(np.arctan2(-u, -v)) + 360) % 360     # meteorological convention
    twa = np.abs((wind_from - brg[None, :] + 180) % 360 - 180)   # 0 = wind dead ahead
    ok = np.isfinite(speed)
    return {
        "race_id": int(row.race_id), "n_times": ds.sizes["time"],
        "wind_kn_mean": speed[ok].mean(), "wind_kn_p90": np.percentile(speed[ok], 90),
        "share_upwind": (twa[ok] < 60).mean(), "share_reach": ((twa[ok] >= 60) & (twa[ok] <= 120)).mean(),
        "share_downwind": (twa[ok] > 120).mean(), "mean_twa": twa[ok].mean(),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--legs", type=int, nargs="*", help="race_ids (default: a few test legs)")
    ap.add_argument("--all", action="store_true", help="every leg with a window")
    args = ap.parse_args()

    windows = pd.read_csv(HERE / "race_windows.csv", parse_dates=["start_utc", "end_utc"])
    windows = windows.dropna(subset=["start_lat", "start_utc"])
    if not args.all:
        windows = windows[windows.race_id.isin(args.legs or PROOF_OF_CONCEPT)]

    import cdsapi
    client = cdsapi.Client()
    OUT.mkdir(exist_ok=True)
    rows = []
    for row in windows.itertuples():
        with xr.open_dataset(fetch(row, client)) as ds:
            rows.append(summarise(row, ds))
    out = pd.DataFrame(rows).merge(windows[["race_id", "year", "race_name"]], on="race_id")
    path = HERE / "leg_wind.csv"
    if path.exists():   # keep legs summarised in earlier runs
        old = pd.read_csv(path)
        out = pd.concat([old[~old.race_id.isin(out.race_id)], out]).sort_values("race_id")
    out.round(3).to_csv(path, index=False)
    print(out.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
