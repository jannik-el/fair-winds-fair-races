"""Make one table with the best position data for each race leg in tallships.db.

Usage: python 10_race_gps/build_leg_geometry.py

Inputs:
- __data_store/__database/tallships.db                 the legs (race.kind = 'leg')
- __data_store/__race_courses/leg_ports.csv            start and finish port of each leg (from PR #17)
- __data_store/__race_courses/document_marks.csv       marks from STI documents, news and ship logs
- __data_store/__yb_tracking/index.csv                 YB races and their point counts
- __data_store/__yb_tracking/course_marks.csv          marks from the YB race setups

Output: __data_store/__race_courses/leg_geometry.csv
"""
import csv, sqlite3
from collections import defaultdict

DS = "__data_store"
OUT = f"{DS}/__race_courses/leg_geometry.csv"

db = sqlite3.connect(f"{DS}/__database/tallships.db")
legs = db.execute("""select r.race_id, e.year, e.name, r.name from race r join event e using (event_id)
                     where r.kind = 'leg' order by e.year, r.race_id""").fetchall()
ports = {r["race_id"]: r for r in csv.DictReader(open(f"{DS}/__race_courses/leg_ports.csv"))}

yb = {}
for r in csv.DictReader(open(f"{DS}/__yb_tracking/index.csv")):
    if r["kind"] == "db_leg":
        for rid in r["db_race_id"].split(";"):
            yb[rid] = r

yb_marks = defaultdict(list)
for r in csv.DictReader(open(f"{DS}/__yb_tracking/course_marks.csv")):
    if r["kind"] == "db_leg":
        for rid in r["db_race_id"].split(";"):
            yb_marks[rid].append(r)

doc_marks = defaultdict(list)
for r in csv.DictReader(open(f"{DS}/__race_courses/document_marks.csv")):
    if r["lat"] and r["lon"]:
        doc_marks[r["race_id"]].append(r)


def first(rows, role_key, role):
    for r in rows:
        if r[role_key] == role:
            return r
    return None


def yb_point(rid, role):
    # prefer the drawn line (its midpoint), then the named course node
    rows = yb_marks.get(rid, [])
    line = [r for r in rows if r["source"] == "poi_line" and r["role"] == role]
    node = [r for r in rows if r["source"] == "course" and r["role"] == role]
    pick = line or (node[:1] if role == "start" else node[-1:])
    return pick[0] if pick else None


fields = ["race_id", "year", "event", "leg", "start_port", "start_port_lat", "start_port_lon",
          "finish_port", "finish_port_lat", "finish_port_lon",
          "yb_race", "gps_ships", "gps_points",
          "course_start_lat", "course_start_lon", "course_finish_lat", "course_finish_lon",
          "course_waypoints", "course_source", "official_nm", "best_data", "note"]
rows = []
for race_id, year, event, leg in legs:
    rid = str(race_id)
    p = ports.get(rid, {})
    y = yb.get(rid)
    row = dict(race_id=rid, year=year, event=event, leg=leg,
               start_port=p.get("start_port", ""), start_port_lat=p.get("start_lat", ""),
               start_port_lon=p.get("start_lon", ""), finish_port=p.get("finish_port", ""),
               finish_port_lat=p.get("finish_lat", ""), finish_port_lon=p.get("finish_lon", ""),
               yb_race=y["yb_race"] if y else "", gps_ships=y["ships_with_points"] if y else "",
               gps_points=y["gps_points"] if y else "", note=p.get("note", ""))

    docs = sorted(doc_marks.get(rid, []), key=lambda r: float(r["order"] or 0))
    d_start, d_finish = first(docs, "point", "start"), first(docs[::-1], "point", "finish")
    s, f = yb_point(rid, "start"), yb_point(rid, "finish")
    if s or f:
        wps = [r for r in yb_marks[rid] if r["role"] == "waypoint"]
        row["course_source"] = "yb_setup"
    else:
        s, f = d_start, d_finish
        wps = [r for r in docs if r["point"] not in ("start", "finish")]
        row["course_source"] = "document" if (s or f or wps) else ""
    if s:
        row.update(course_start_lat=s["lat"], course_start_lon=s["lon"])
    if f:
        row.update(course_finish_lat=f["lat"], course_finish_lon=f["lon"])
    row["course_waypoints"] = len(wps)
    row["official_nm"] = next((r["official_nm"] for r in docs if r.get("official_nm")), "")

    if y and int(y["gps_points"] or 0) > 0:
        row["best_data"] = "gps_tracks"
    elif row["course_source"]:
        row["best_data"] = "course_marks"
    elif row["start_port_lat"]:
        row["best_data"] = "ports_only"
    else:
        row["best_data"] = "none"
    rows.append(row)

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
from collections import Counter
print(len(rows), "legs", Counter(r["best_data"] for r in rows))
