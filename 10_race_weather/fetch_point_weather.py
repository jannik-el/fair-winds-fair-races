"""Hourly wind and waves at the start and finish of each race leg (ERA5), one row per point and hour.

Points come from race_points.csv (race_points.py): the start and finish lines about 10 nm off the
coast. For every leg with a time window, two ERA5 requests cover a box round both points, hourly
from the start to the last finish:
  - atmosphere (0.25° grid): 10 m wind u/v and the 10 m gust since the previous hour
  - ocean waves (0.5° grid): significant wave height (wind sea and swell combined), its wind-wave
    and swell parts, mean wave direction and mean wave period
The two parts are separate requests because they sit on different grids. Files land in
era5_points/<race_id>_atmos.nc and <race_id>_wave.nc and are not downloaded again.

At each point the wind is the nearest atmosphere cell. Wave cells are empty over land and near
the coast, so the waves come from the nearest cell that has data; wave_cell_nm says how far
that is.

Every hour of the leg is kept at both points. start_phase marks the first START_PHASE_H hours
after the start, finish_phase the hours from the first to the last finish, so either view can
be filtered out of the same file.

Writes point_weather.csv. Setup as for fetch_era5.py (a CDS account and ~/.cdsapirc).

    uv run --project 10_race_weather python 10_race_weather/fetch_point_weather.py            # test legs
    uv run --project 10_race_weather python 10_race_weather/fetch_point_weather.py --all
    uv run --project 10_race_weather python 10_race_weather/fetch_point_weather.py --legs 1 2
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

HERE = Path(__file__).resolve().parent
OUT = HERE / "era5_points"
DATASET = "reanalysis-era5-single-levels"
MARGIN_DEG = 1.0
START_PHASE_H = 24
MS_TO_KN = 1.943844
DEG_TO_NM = 60.0
TEST_LEGS = [1, 13, 20, 37]  # North Sea, Irish Sea to Norway, Baltic, Biscay

VARIABLES = {
    "atmos": ["10m_u_component_of_wind", "10m_v_component_of_wind",
              "10m_wind_gust_since_previous_post_processing"],
    "wave": ["significant_height_of_combined_wind_waves_and_swell", "significant_height_of_wind_waves",
             "significant_height_of_total_swell", "mean_wave_direction", "mean_wave_period"],
}


def request(leg, part: str) -> dict:
    """The CDS request for one leg and part: hourly, over the race window, box round both points."""
    times = pd.date_range(leg.start_utc, leg.end_utc, freq="h")
    lats = (leg.start_point_lat, leg.finish_point_lat)
    lons = (leg.start_point_lon, leg.finish_point_lon)
    return {
        "product_type": ["reanalysis"],
        "variable": VARIABLES[part],
        "year": sorted({f"{t.year}" for t in times}),
        "month": sorted({f"{t.month:02d}" for t in times}),
        "day": sorted({f"{t.day:02d}" for t in times}),
        "time": [f"{h:02d}:00" for h in range(24)],
        "area": [round(max(lats) + MARGIN_DEG, 2), round(min(lons) - MARGIN_DEG, 2),
                 round(min(lats) - MARGIN_DEG, 2), round(max(lons) + MARGIN_DEG, 2)],
        "data_format": "netcdf",
        "download_format": "unarchived",
    }


def fetch(leg, part: str, client) -> Path:
    target = OUT / f"{int(leg.race_id)}_{part}.nc"
    if not target.exists():
        print(f"leg {int(leg.race_id)} {part}: requesting {leg.start_utc} to {leg.end_utc}")
        client.retrieve(DATASET, request(leg, part), str(target))
    return target


def open_part(path: Path, leg) -> xr.Dataset:
    ds = xr.open_dataset(path)
    ds = ds.rename({k: v for k, v in {"valid_time": "time", "latitude": "lat", "longitude": "lon"}.items()
                    if k in ds.dims or k in ds.coords})
    return ds.sel(time=slice(leg.start_utc, leg.end_utc))


def nearest_cell(ds: xr.Dataset, var: str, lat: float, lon: float) -> tuple[float, float, float]:
    """The cell nearest to (lat, lon) that has data for var at some time: (lat, lon, distance in nm)."""
    has_data = ds[var].notnull().any("time").values
    glat, glon = np.meshgrid(ds.lat.values, ds.lon.values, indexing="ij")
    dist = DEG_TO_NM * np.hypot(glat - lat, (glon - lon) * np.cos(np.radians(lat)))
    dist[~has_data] = np.inf
    i = np.unravel_index(np.argmin(dist), dist.shape)
    return float(glat[i]), float(glon[i]), float(dist[i])


def point_rows(leg, point: str, atmos: xr.Dataset, wave: xr.Dataset) -> pd.DataFrame:
    lat, lon = getattr(leg, f"{point}_point_lat"), getattr(leg, f"{point}_point_lon")
    a_lat, a_lon, _ = nearest_cell(atmos, "u10", lat, lon)
    w_lat, w_lon, w_nm = nearest_cell(wave, "swh", lat, lon)
    a = atmos.sel(lat=a_lat, lon=a_lon)
    w = wave.sel(lat=w_lat, lon=w_lon).reindex(time=a.time)
    u, v = a.u10.values, a.v10.values
    df = pd.DataFrame({
        "time_utc": pd.to_datetime(a.time.values),
        "wind_kn": np.hypot(u, v) * MS_TO_KN,
        "wind_from_deg": (np.degrees(np.arctan2(-u, -v)) + 360) % 360,  # meteorological convention
        "gust_kn": a.i10fg.values * MS_TO_KN,
        "wave_hs_m": w.swh.values, "wind_wave_hs_m": w.shww.values, "swell_hs_m": w.shts.values,
        "wave_from_deg": w.mwd.values, "wave_period_s": w.mwp.values,
    })
    start, first_finish = pd.Timestamp(leg.start_utc), pd.Timestamp(leg.first_finish_utc)
    df.insert(0, "point", point)
    df.insert(1, "port", getattr(leg, f"{point}_port"))
    df.insert(2, "lat", lat)
    df.insert(3, "lon", lon)
    df["era5_lat"], df["era5_lon"] = a_lat, a_lon
    df["wave_lat"], df["wave_lon"], df["wave_cell_nm"] = w_lat, w_lon, round(w_nm, 1)
    df["hours_from_start"] = (df.time_utc - start).dt.total_seconds() / 3600
    df["start_phase"] = df.hours_from_start.between(0, START_PHASE_H, inclusive="left")
    df["finish_phase"] = df.time_utc.between(first_finish, pd.Timestamp(leg.end_utc))
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--legs", type=int, nargs="*", help="race_ids (default: a few test legs)")
    ap.add_argument("--all", action="store_true", help="every leg with a time window")
    args = ap.parse_args()

    legs = pd.read_csv(HERE / "race_points.csv").dropna(subset=["start_utc", "first_finish_utc"])
    if not args.all:
        legs = legs[legs.race_id.isin(args.legs or TEST_LEGS)]

    import cdsapi
    client = cdsapi.Client()
    OUT.mkdir(exist_ok=True)
    frames = []
    for leg in legs.itertuples():
        with open_part(fetch(leg, "atmos", client), leg) as atmos, \
                open_part(fetch(leg, "wave", client), leg) as wave:
            for point in ("start", "finish"):
                df = point_rows(leg, point, atmos, wave)
                df.insert(0, "race_id", int(leg.race_id))
                df.insert(1, "year", int(leg.year))
                df.insert(2, "race_name", leg.race_name)
                frames.append(df)
    out = pd.concat(frames)
    path = HERE / "point_weather.csv"
    if path.exists():  # keep legs fetched in earlier runs
        old = pd.read_csv(path)
        out = pd.concat([old[~old.race_id.isin(out.race_id)], out])
    out["time_utc"] = pd.to_datetime(out.time_utc)
    out = (out.assign(order=out.point.map({"start": 0, "finish": 1}))
           .sort_values(["race_id", "order", "time_utc"]).drop(columns="order"))
    out.round(3).to_csv(path, index=False)
    print(f"wrote point_weather.csv: {len(out)} rows, {out.race_id.nunique()} legs")
    summary = out.groupby(["race_id", "point"]).agg(
        hours=("time_utc", "size"), wind_kn=("wind_kn", "mean"), gust_kn=("gust_kn", "max"),
        wave_hs_m=("wave_hs_m", "mean"), wave_cell_nm=("wave_cell_nm", "first"))
    print(summary.round(1).to_string())


if __name__ == "__main__":
    main()
