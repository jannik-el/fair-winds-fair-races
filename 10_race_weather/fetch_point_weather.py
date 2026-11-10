"""Hourly wind and waves at the start and finish of each race leg (ERA5), one row per point and hour.

Points come from race_points.csv (race_points.py): the start and finish lines about 10 nm off the
coast. The data is ERA5, read through Open-Meteo instead of the Copernicus CDS: same reanalysis
(checked against a CDS download for leg 1: 10 m wind within 0.1 kn, correlation 1.000), but
answered at once, with no queue and no account.
  - wind (archive-api.open-meteo.com/v1/era5, 0.25° grid): 10 m wind speed, direction and gusts
  - waves (marine-api.open-meteo.com, model era5_ocean, 0.5° grid): significant wave height,
    mean wave direction and period. ERA5's split into wind waves and swell is not served here.

Wave cells are empty over land and near the coast. So the waves come from the nearest of a ring
of candidate points (the point itself, then WAVE_RINGS_DEG around it) that has data;
wave_cell_nm says how far that cell is from the point.

Every hour of the leg is kept at both points. start_phase marks the first START_PHASE_H hours
after the start, finish_phase the hours from the first to the last finish, so either view can
be filtered out of the same file. API answers are cached in openmeteo_cache/.

Writes point_weather.csv.

    uv run --project 10_race_weather python 10_race_weather/fetch_point_weather.py            # test legs
    uv run --project 10_race_weather python 10_race_weather/fetch_point_weather.py --all
    uv run --project 10_race_weather python 10_race_weather/fetch_point_weather.py --legs 1 2
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CACHE = HERE / "openmeteo_cache"
WIND_URL = "https://archive-api.open-meteo.com/v1/era5"
WAVE_URL = "https://marine-api.open-meteo.com/v1/marine"
WIND_VARS = ["wind_speed_10m", "wind_direction_10m", "wind_gusts_10m"]
WAVE_VARS = ["wave_height", "wave_direction", "wave_period"]
WAVE_RINGS_DEG = (0.5, 1.0, 1.5)  # candidate wave cells this far round the point, 8 per ring
START_PHASE_H = 24
DEG_TO_NM = 60.0
PAUSE_S = 0.3  # between uncached calls
RETRIES = 5  # Open-Meteo answers 429 when the free per-minute limit is used up ...
RETRY_WAIT_S = 65  # ... so wait for the next minute and try again
TEST_LEGS = [1, 13, 20, 37]  # North Sea, Irish Sea to Norway, Baltic, Biscay


def get(url: str, params: dict, cache_name: str):
    """GET an Open-Meteo endpoint as JSON, cached on disk by cache_name."""
    path = CACHE / f"{cache_name}.json"
    if path.exists():
        return json.loads(path.read_text())
    query = urllib.parse.urlencode(params, safe=",")
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(f"{url}?{query}", timeout=60) as response:
                data = json.load(response)
            break
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == RETRIES - 1:
                raise
            print(f"  rate limited, waiting {RETRY_WAIT_S} s")
            time.sleep(RETRY_WAIT_S)
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(f"Open-Meteo: {data.get('reason')}")
    path.write_text(json.dumps(data))
    time.sleep(PAUSE_S)
    return data


def hourly(block: dict, names: list[str]) -> pd.DataFrame:
    df = pd.DataFrame({n: block["hourly"][n] for n in names}, dtype=float)
    df.index = pd.to_datetime(block["hourly"]["time"])
    return df


def candidates(lat: float, lon: float) -> list[tuple[float, float]]:
    """The point, then rings of 8 points round it (east-west steps widened for latitude)."""
    pts = [(lat, lon)]
    for r in WAVE_RINGS_DEG:
        for angle in range(0, 360, 45):
            dlat, dlon = r * np.cos(np.radians(angle)), r * np.sin(np.radians(angle)) / np.cos(np.radians(lat))
            pts.append((round(lat + dlat, 3), round(lon + dlon, 3)))
    return pts


def wind(leg, point: str, lat: float, lon: float, dates: dict) -> tuple[pd.DataFrame, dict]:
    data = get(WIND_URL, {"latitude": lat, "longitude": lon, "hourly": ",".join(WIND_VARS),
                          "wind_speed_unit": "kn", "timezone": "GMT", **dates},
               f"{int(leg.race_id)}_{point}_wind")
    return hourly(data, WIND_VARS), data


def waves(leg, point: str, lat: float, lon: float, dates: dict) -> tuple[pd.DataFrame, float, float, float]:
    """Waves at the nearest candidate cell with data: (hourly frame, cell lat, cell lon, distance in nm).

    The point alone first; the rings round it only when its cell has no wave data, since every
    location in a request counts against Open-Meteo's rate limit."""
    params = {"hourly": ",".join(WAVE_VARS), "models": "era5_ocean", "timezone": "GMT", **dates}
    data = get(WAVE_URL, {"latitude": lat, "longitude": lon, **params}, f"{int(leg.race_id)}_{point}_wave")
    if hourly(data, WAVE_VARS).wave_height.isna().all():
        pts = candidates(lat, lon)[1:]
        data = get(WAVE_URL, {"latitude": ",".join(str(p[0]) for p in pts),
                              "longitude": ",".join(str(p[1]) for p in pts), **params},
                   f"{int(leg.race_id)}_{point}_wave_rings")
    best = None
    for block in data if isinstance(data, list) else [data]:
        df = hourly(block, WAVE_VARS)
        if df.wave_height.notna().sum() == 0:
            continue
        nm = DEG_TO_NM * np.hypot(block["latitude"] - lat, (block["longitude"] - lon) * np.cos(np.radians(lat)))
        if best is None or nm < best[3]:
            best = (df, block["latitude"], block["longitude"], nm)
    if best is None:
        empty = pd.DataFrame(columns=WAVE_VARS, dtype=float)
        return empty, np.nan, np.nan, np.nan
    return best


def point_rows(leg, point: str) -> pd.DataFrame:
    lat, lon = getattr(leg, f"{point}_point_lat"), getattr(leg, f"{point}_point_lon")
    start, end = pd.Timestamp(leg.start_utc), pd.Timestamp(leg.end_utc)
    dates = {"start_date": f"{start:%Y-%m-%d}", "end_date": f"{end:%Y-%m-%d}"}
    w, w_info = wind(leg, point, lat, lon, dates)
    wv, wv_lat, wv_lon, wv_nm = waves(leg, point, lat, lon, dates)
    df = w.join(wv, how="left").loc[start:end]
    first_finish = pd.Timestamp(leg.first_finish_utc)
    out = pd.DataFrame({
        "race_id": int(leg.race_id), "year": int(leg.year), "race_name": leg.race_name,
        "point": point, "port": getattr(leg, f"{point}_port"), "lat": lat, "lon": lon,
        "time_utc": df.index,
        "hours_from_start": (df.index - start).total_seconds() / 3600,
        "wind_kn": df.wind_speed_10m.values, "wind_from_deg": df.wind_direction_10m.values,
        "gust_kn": df.wind_gusts_10m.values,
        "wave_hs_m": df.wave_height.values, "wave_from_deg": df.wave_direction.values,
        "wave_period_s": df.wave_period.values,
        "era5_lat": round(w_info["latitude"], 3), "era5_lon": round(w_info["longitude"], 3),
        "wave_lat": wv_lat, "wave_lon": wv_lon, "wave_cell_nm": round(wv_nm, 1),
    })
    out["start_phase"] = out.hours_from_start.between(0, START_PHASE_H, inclusive="left")
    out["finish_phase"] = out.time_utc.between(first_finish, end)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--legs", type=int, nargs="*", help="race_ids (default: a few test legs)")
    ap.add_argument("--all", action="store_true", help="every leg with a time window")
    args = ap.parse_args()

    legs = pd.read_csv(HERE / "race_points.csv").dropna(subset=["start_utc", "first_finish_utc"])
    if not args.all:
        legs = legs[legs.race_id.isin(args.legs or TEST_LEGS)]

    CACHE.mkdir(exist_ok=True)
    frames = []
    for leg in legs.itertuples():
        for point in ("start", "finish"):
            frames.append(point_rows(leg, point))
        print(f"leg {int(leg.race_id):>3} {leg.year} {leg.race_name}")
    out = pd.concat(frames)
    path = HERE / "point_weather.csv"
    if path.exists():  # keep legs fetched in earlier runs
        old = pd.read_csv(path, parse_dates=["time_utc"])
        out = pd.concat([old[~old.race_id.isin(out.race_id)], out])
    out = (out.assign(order=out.point.map({"start": 0, "finish": 1}))
           .sort_values(["race_id", "order", "time_utc"]).drop(columns="order"))
    numeric = out.select_dtypes("number").columns
    out[numeric] = out[numeric].round(3)
    out.to_csv(path, index=False)
    print(f"wrote point_weather.csv: {len(out)} rows, {out.race_id.nunique()} legs")
    summary = out.groupby(["race_id", "point"], sort=False).agg(
        hours=("time_utc", "size"), wind_kn=("wind_kn", "mean"), gust_kn=("gust_kn", "max"),
        wave_hs_m=("wave_hs_m", "mean"), wave_cell_nm=("wave_cell_nm", "first"))
    print(summary.round(1).to_string())


if __name__ == "__main__":
    main()
