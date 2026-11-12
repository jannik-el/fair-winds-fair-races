"""Download every YB Tracking race we found (raw setup + raw positions), decode the points and write an index.

Usage: python 10_race_gps/download_all.py __data_store/__yb_tracking
Raw files that are already on disk are not downloaded again. Delete raw/<id>/ to download it again.
Positions go to positions/<id>.csv.gz.
"""
import csv, datetime as dt, gzip, json, os, sys, time, urllib.error, urllib.request
from decode import decode

OUT = sys.argv[1]
UA = {"User-Agent": "Mozilla/5.0"}

# kind: db_leg = a leg in tallships.db; db_series_part = one race of a series row in tallships.db (2011); race_not_in_db; cruise_in_company; port_programme;
#       duplicate = same race under a second ID; fleet_tracking = not a race; empty = no positions published
RACES = {
 "tallships2010r1": ("db_leg", "26"), "tallships2010r2": ("db_leg", "27"),
 "ts_2": ("cruise_in_company", ""), "ts_3": ("db_series_part", "28"), "ts_4": ("db_series_part", "28"),
 "tallshipsleg0": ("db_leg", "29"), "tallshipsleg1": ("db_leg", "30"),
 "tallshipsleg3": ("cruise_in_company", ""), "tallshipsleg4": ("db_leg", "31"), "tallships2013leg1": ("empty", ""), "tallshipsmed_2013": ("empty", ""),
 "blacksea2014": ("db_leg", "34"), "blacksea2014-cc": ("cruise_in_company", ""),
 "blacksea2014-3": ("race_not_in_db", ""), "blacksea2014_3": ("duplicate", ""),
 "tallships2014": ("db_leg", "32"), "tallships2014-leg2": ("cruise_in_company", ""),
 "tallships2014-leg3": ("db_leg", "33"),
 "btsr2015": ("race_not_in_db", ""), "ttsr2015": ("db_leg", "35"), "ttsr2015cinc": ("cruise_in_company", ""),
 "ttsr2015_2": ("db_leg", "36"), "ttsr2015r2": ("duplicate", ""),
 "ttsr2016": ("db_leg", "37"), "ttsr2016_2": ("db_leg", "38"), "ttsr2016_3": ("db_leg", "39"),
 "northsearegatta2016": ("race_not_in_db", ""), "scfbstsr2016": ("race_not_in_db", ""),
 "scfbstsr2016_1": ("race_not_in_db", ""), "scfbstsr2016_2": ("race_not_in_db", ""),
 "rdv2017": ("race_not_in_db", ""), "rdv2017_2": ("race_not_in_db", ""), "rdv2017_3": ("race_not_in_db", ""),
 "rdv2017_4": ("race_not_in_db", ""), "rdv2017_5": ("race_not_in_db", ""), "rdv2017_6": ("race_not_in_db", ""),
 "rdv2017_7": ("port_programme", ""), "rdv2017_8": ("port_programme", ""), "rdv2017_9": ("race_not_in_db", ""),
 "rdv2017_9a": ("race_not_in_db", ""), "rdv2017_10": ("port_programme", ""),
 "tsr2017": ("db_leg", "40"), "tsr2017_2": ("cruise_in_company", ""), "tsr2017_3": ("db_leg", "41"),
 "tsr2017_4": ("db_leg", "42"),
 "tftsr2018": ("db_leg", "43"), "tftsr2018_1": ("db_leg", "44"), "fareast2018": ("db_leg", "45"),
 "tsr2018": ("db_leg", "47"), "tsr2018_2": ("cruise_in_company", ""), "tsr2018_1": ("db_leg", "48"),
 "tsr2019": ("db_leg", "49"), "tsr2019_1": ("cruise_in_company", ""), "tsr2019_2": ("db_leg", "50"),
 "tsrcustom": ("duplicate", ""),
 "tsr2022": ("db_leg", "52"), "tsr2022_2": ("cruise_in_company", ""), "tsr2022_1": ("db_leg", "53"),
 "tsr2023": ("db_leg", "67"), "tsr2023_2": ("db_leg", "54"), "tsr2023_3": ("cruise_in_company", ""),
 "tsr2023_4": ("db_leg", "55;56"),
 "tsr2024": ("db_leg", "59"), "tsr2024_2": ("cruise_in_company", ""), "tsr2024_3": ("db_leg", "60"),
 "tsr2024_4": ("cruise_in_company", ""), "tsr2024_5": ("db_leg", "61"),
 "tsr2025": ("db_leg", "62"), "tsr2025_2": ("db_leg", "63"), "tsr2025_3": ("db_leg", "64"),
 "tsr2025_4": ("db_leg", "65"),
 "tsr2026_1": ("race_not_in_db", ""), "tsr2026_cinc": ("cruise_in_company", ""),
 "tsr2026_2": ("race_not_in_db", ""), "tsr2026": ("race_not_in_db", ""), "tsr2026_5": ("port_programme", ""),
 "dutchtallships": ("fleet_tracking", ""), "tallships": ("fleet_tracking", ""), "tallships26": ("fleet_tracking", ""),
}

def cached(path, url):
    if os.path.exists(path):
        return 200, open(path, "rb").read()
    code, body = get(url)
    if code == 200:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(body)
    return code, body

def get(url, tries=12):
    last = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return 200, r.read()
        except urllib.error.HTTPError as e:
            last = e.code
            if e.code == 500:
                return 500, b""
        except Exception as e:
            last = str(e)
        time.sleep(min(2 * (i + 1), 15))
    return last, b""

iso = lambda x: dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if x else ""
os.makedirs(f"{OUT}/raw", exist_ok=True); os.makedirs(f"{OUT}/positions", exist_ok=True)
index = []
for rid, (kind, db_ids) in RACES.items():
    row = dict(yb_race=rid, kind=kind, db_race_id=db_ids, viewer_url=f"https://yb.tl/{rid}", title="",
               race_start_utc="", race_stop_utc="", ships_in_setup=0, ships_with_points=0, gps_points=0,
               first_fix_utc="", last_fix_utc="", min_lat="", max_lat="", min_lon="", max_lon="",
               setup_http="", positions_http="")
    code, body = cached(f"{OUT}/raw/{rid}/RaceSetup.json", f"https://cf.yb.tl/JSON/{rid}/RaceSetup")
    row["setup_http"] = code
    if code == 200:
        setup = json.loads(body.decode("latin-1"))
        teams = {t["id"]: t for t in setup.get("teams") or []}
        row.update(title=setup.get("title") or "", race_start_utc=iso(setup.get("start")),
                   race_stop_utc=iso(setup.get("stop")), ships_in_setup=len(teams))
        pcode, pbody = cached(f"{OUT}/raw/{rid}/AllPositions3.bin", f"https://cf.yb.tl/BIN/{rid}/AllPositions3")
        row["positions_http"] = pcode
        if pcode == 200:
            tracks = decode(pbody)
            pts = []
            with gzip.open(f"{OUT}/positions/{rid}.csv.gz", "wt", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["yb_race", "team_id", "ship_name", "sail_number", "country", "time_utc", "unix_time", "lat", "lon"])
                for tid in sorted(tracks):
                    t = teams.get(tid, {})
                    for ts, la, lo in sorted(tracks[tid]):
                        assert -90 <= la <= 90 and -180 <= lo <= 180, (rid, tid, la, lo)
                        w.writerow([rid, tid, t.get("name", ""), t.get("sail", ""), t.get("country", ""), iso(ts), ts, la, lo])
                        pts.append((ts, la, lo))
            if pts:
                row.update(ships_with_points=sum(1 for v in tracks.values() if v), gps_points=len(pts),
                           first_fix_utc=iso(min(p[0] for p in pts)), last_fix_utc=iso(max(p[0] for p in pts)),
                           min_lat=min(p[1] for p in pts), max_lat=max(p[1] for p in pts),
                           min_lon=min(p[2] for p in pts), max_lon=max(p[2] for p in pts))
            else:
                os.remove(f"{OUT}/positions/{rid}.csv.gz")
    index.append(row)
    print(rid, kind, row["setup_http"], row["positions_http"], row["ships_with_points"], row["gps_points"], flush=True)
with open(f"{OUT}/index.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(index[0])); w.writeheader(); w.writerows(index)
