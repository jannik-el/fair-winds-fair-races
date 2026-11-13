"""Extract the course marks that YB Tracking stores in each RaceSetup.json.

Usage: python 10_race_gps/build_course_marks.py __data_store/__yb_tracking

Writes <dir>/course_marks.csv, one row for each mark or line.

Two sources in RaceSetup.json:
- course.nodes: the course line drawn in the viewer. Named nodes are marks (Start, WP1, Finish).
  Unnamed nodes are points YB adds to draw the great circle between marks, so they are skipped,
  except the first and the last node, which are the start and the finish of the course line.
- poi.lines: lines and polygons drawn on the map: start lines, finish lines, gates and
  no-go areas (traffic separation schemes). All their nodes are kept in line_nodes.
"""
import csv, json, os, re, sys

DIR = sys.argv[1]
FIELDS = ["yb_race", "kind", "db_race_id", "source", "order", "name", "role", "lat", "lon", "line_nodes"]


def role(name, polygon=False, first=False, last=False):
    n = name.lower()
    if polygon or re.search(r"no ?go|tss|exclusion|restricted|separation", n):
        return "exclusion_zone"
    if "start" in n:
        return "start"
    if "finish" in n:
        return "finish"
    if re.search(r"\bwp|way ?point|mark|gate|buoy", n):
        return "waypoint"
    if first:
        return "start"
    if last:
        return "finish"
    return "other"


index = {r["yb_race"]: r for r in csv.DictReader(open(f"{DIR}/index.csv"))}
rows = []
for rid, meta in index.items():
    path = f"{DIR}/raw/{rid}/RaceSetup.json"
    if not os.path.exists(path):
        continue
    setup = json.loads(open(path, encoding="latin-1").read())
    base = dict(yb_race=rid, kind=meta["kind"], db_race_id=meta["db_race_id"])

    nodes = (setup.get("course") or {}).get("nodes") or []
    order = 0
    for i, node in enumerate(nodes):
        name = (node.get("name") or "").strip()
        first, last = i == 0, i == len(nodes) - 1
        if not name and not (first or last):
            continue
        if name == ".":  # a placeholder label in tallshipsleg1
            continue
        rows.append(dict(base, source="course", order=order, name=name,
                         role=role(name, first=first, last=last),
                         lat=round(node["lat"], 6), lon=round(node["lon"], 6), line_nodes=""))
        order += 1

    for line in ((setup.get("poi") or {}).get("lines") or []):
        vals = [float(v) for v in str(line.get("nodes") or "").split(",") if v.strip()]
        pts = list(zip(vals[0::2], vals[1::2]))
        if not pts:
            continue
        name = (line.get("name") or "").strip()
        lat = sum(p[0] for p in pts) / len(pts)
        lon = sum(p[1] for p in pts) / len(pts)
        rows.append(dict(base, source="poi_line", order="", name=name,
                         role=role(name, polygon=bool(line.get("polygon"))),
                         lat=round(lat, 6), lon=round(lon, 6),
                         line_nodes=";".join(f"{a},{b}" for a, b in pts)))

with open(f"{DIR}/course_marks.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "rows,", len({r["yb_race"] for r in rows}), "YB races")
