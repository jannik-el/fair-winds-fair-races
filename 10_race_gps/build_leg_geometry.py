"""Make one table with the course and the course distance of each race leg in tallships.db.

Usage: python 10_race_gps/build_leg_geometry.py

The course distance follows STI rule 20.3: the sum of the great-circle distances
start -> waypoint 1 -> ... -> finish. It is not the distance between the ports.

Inputs:
- __data_store/__database/tallships.db                 the legs (race.kind = 'leg')
- __data_store/__race_courses/leg_ports.csv            start and finish port of each leg (from PR #17)
- __data_store/__race_courses/document_marks.csv       marks from STI documents, news and ship logs
- __data_store/__yb_tracking/index.csv                 YB races and their point counts
- __data_store/__yb_tracking/course_marks.csv          marks from the YB race setups
- __data_store/__yb_tracking/raw/<id>/RaceSetup.json   YB course length (km), used as a check

Output: __data_store/__race_courses/leg_geometry.csv
"""
import csv, gzip, json, math, os, sqlite3
from collections import Counter, defaultdict

DS = "__data_store"
OUT = f"{DS}/__race_courses/leg_geometry.csv"
DB_KINDS = ("db_leg", "db_series_part")
QUALITY = ["yb_setup", "high", "high_draft", "medium", "analog", "rule", "low", "port"]  # best to worst


def nm(a, b):
    """Great-circle distance in nautical miles between two (lat, lon) points."""
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 3440.065 * math.asin(math.sqrt(h))


def worst(qs):
    return max(qs, key=QUALITY.index) if qs else ""


db = sqlite3.connect(f"{DS}/__database/tallships.db")
legs = db.execute("""select r.race_id, e.year, e.name, r.name from race r join event e using (event_id)
                     where r.kind = 'leg' order by e.year, r.race_id""").fetchall()
ports = {r["race_id"]: r for r in csv.DictReader(open(f"{DS}/__race_courses/leg_ports.csv"))}

yb = defaultdict(list)  # race_id -> YB races; more than one for a series row (2011)
for r in csv.DictReader(open(f"{DS}/__yb_tracking/index.csv")):
    if r["kind"] in DB_KINDS:
        for rid in r["db_race_id"].split(";"):
            yb[rid].append(r)

yb_marks = defaultdict(list)  # yb_race -> marks
for r in csv.DictReader(open(f"{DS}/__yb_tracking/course_marks.csv")):
    yb_marks[r["yb_race"]].append(r)

doc_marks = defaultdict(list)
for r in csv.DictReader(open(f"{DS}/__race_courses/document_marks.csv")):
    if r["lat"] and r["lon"]:
        doc_marks[r["race_id"]].append(r)


def yb_course(yb_race):
    """Ordered course of one YB race: every node of the course line, plus the drawn start or
    finish line when the course line does not begin or end with one.

    All nodes count for the distance. Most unnamed nodes only draw the great circle between two
    marks (they add nothing), but some are real turns of the course (2012 Race 2, 2024 Race 2).
    Unnamed nodes get the label "" and are left out of course_points."""
    setup = json.loads(open(f"{DS}/__yb_tracking/raw/{yb_race}/RaceSetup.json", encoding="latin-1").read())
    nodes = (setup.get("course") or {}).get("nodes") or []
    pts = [((n.get("name") or "").strip().strip("."), n["lat"], n["lon"]) for n in nodes]
    if pts:
        pts[0] = (pts[0][0] or "start", *pts[0][1:])
        pts[-1] = (pts[-1][0] or "finish", *pts[-1][1:])
    marks = yb_marks.get(yb_race, [])
    lines = {m["role"]: m for m in marks if m["source"] == "poi_line" and m["role"] in ("start", "finish")}
    first_is_start = bool(pts) and "start" in pts[0][0].lower()
    last_is_finish = bool(pts) and "finish" in pts[-1][0].lower()
    if lines.get("start") and not first_is_start:
        pts.insert(0, ("start line", float(lines["start"]["lat"]), float(lines["start"]["lon"])))
    if lines.get("finish") and not last_is_finish:
        pts.append(("finish line", float(lines["finish"]["lat"]), float(lines["finish"]["lon"])))
    return pts


def yb_length_nm(yb_race):
    path = f"{DS}/__yb_tracking/raw/{yb_race}/RaceSetup.json"
    if not os.path.exists(path):
        return None
    d = (json.loads(open(path, encoding="latin-1").read()).get("course") or {}).get("distance")
    return d / 1.852 if d else None  # YB stores the course length in km


def tracks(yb_race):
    """GPS points of each ship inside the race start and stop time (ships with more than 10 points)."""
    setup = json.loads(open(f"{DS}/__yb_tracking/raw/{yb_race}/RaceSetup.json", encoding="latin-1").read())
    t0, t1, out = setup["start"], setup["stop"], defaultdict(list)
    for r in csv.DictReader(gzip.open(f"{DS}/__yb_tracking/positions/{yb_race}.csv.gz", "rt")):
        if t0 <= int(r["unix_time"]) <= t1:
            out[r["team_id"]].append((float(r["lat"]), float(r["lon"])))
    return [v for v in out.values() if len(v) > 10]


def marks_check(pts, ships, radius=10):
    """For each named mark: the share of ships whose track passed within `radius` nm of it.
    Start and finish lines are long, and ships pass anywhere on them, so 10 nm is generous."""
    out = []
    for lab, la, lo in pts:
        if lab and ships:
            n = sum(1 for v in ships if min(nm((la, lo), q) for q in v) <= radius)
            out.append((lab, n / len(ships)))
    return out


def doc_segments(rid):
    """Document marks in order, split where the fleet stopped racing (finish_part1 -> start_part2)."""
    segs, cur = [], []
    for m in sorted(doc_marks.get(rid, []), key=lambda m: float(m["order"] or 0)):
        if m["point"].startswith("start") and cur:
            segs.append(cur)
            cur = []
        cur.append(m)
    return segs + ([cur] if cur else [])


fields = ["race_id", "year", "event", "leg", "start_port", "finish_port",
          "start_port_lat", "start_port_lon", "finish_port_lat", "finish_port_lon",
          "yb_race", "gps_ships", "gps_points",
          "course_source", "course_points", "course_nm", "course_complete", "course_quality", "course_verified",
          "yb_course_nm", "official_nm", "marks_min_ship_share", "marks_check", "port_to_port_straight_nm", "best_data", "note"]
rows = []
for race_id, year, event, leg in legs:
    rid = str(race_id)
    p = ports.get(rid, {})
    ys = yb.get(rid, [])
    row = dict(race_id=rid, year=year, event=event, leg=leg,
               start_port=p.get("start_port", ""), finish_port=p.get("finish_port", ""),
               start_port_lat=p.get("start_lat", ""), start_port_lon=p.get("start_lon", ""),
               finish_port_lat=p.get("finish_lat", ""), finish_port_lon=p.get("finish_lon", ""),
               yb_race=";".join(y["yb_race"] for y in ys),
               gps_ships=max((int(y["ships_with_points"] or 0) for y in ys), default=""),
               gps_points=sum(int(y["gps_points"] or 0) for y in ys) if ys else "",
               note=p.get("note", ""))
    port_a = (float(p["start_lat"]), float(p["start_lon"])) if p.get("start_lat") else None
    port_b = (float(p["finish_lat"]), float(p["finish_lon"])) if p.get("finish_lat") else None
    if port_a and port_b:
        row["port_to_port_straight_nm"] = round(nm(port_a, port_b))

    # Segments: (points [(label, lat, lon)], quality, complete). A series row has one per race.
    segments, sources = [], []
    docs = doc_segments(rid)
    if ys:
        yb_segs = [(yb_course(y["yb_race"]), "yb_setup", True) for y in ys]
        # A series row (2011) also uses the documents, for the race that YB does not have.
        docs_used = docs if len(ys) > 1 else []
        sources.append("yb_setup")
    else:
        yb_segs, docs_used = [], docs
    for seg in docs_used:
        pts = [(m["point"], float(m["lat"]), float(m["lon"])) for m in seg]
        q = [m["confidence"] for m in seg]
        complete = seg[0]["point"].startswith("start") and seg[-1]["point"].startswith("finish")
        if not complete and port_a and not seg[0]["point"].startswith("start") and seg is docs_used[0]:
            pts.insert(0, ("start port (no start mark)", *port_a))
            q.append("port")
        if not complete and port_b and not seg[-1]["point"].startswith("finish") and seg is docs_used[-1]:
            pts.append(("finish port (no finish mark)", *port_b))
            q.append("port")
        segments.append((pts, worst(q), complete))
        sources.append("document")
    segments += yb_segs

    if segments:
        row["course_source"] = "+".join(dict.fromkeys(sources))
        row["course_points"] = " | ".join(" > ".join(f"{lab} ({la:.3f},{lo:.3f})" for lab, la, lo in pts if lab)
                                          for pts, _, _ in segments)
        row["course_nm"] = round(sum(nm(a[1:], b[1:]) for pts, _, _ in segments for a, b in zip(pts, pts[1:])), 1)
        row["course_complete"] = int(all(c for _, _, c in segments))
        row["course_quality"] = worst([q for _, q, _ in segments])
    checks = [c for y, (pts, _, _) in zip(ys, yb_segs) for c in marks_check(pts, tracks(y["yb_race"]))]
    if checks:
        row["marks_min_ship_share"] = round(min(sh for _, sh in checks), 2)
        row["marks_check"] = "; ".join(f"{lab}: {sh:.0%}" for lab, sh in checks)
    yb_len = [yb_length_nm(y["yb_race"]) for y in ys]
    if yb_len and all(yb_len):
        row["yb_course_nm"] = round(sum(yb_len), 1)
    row["official_nm"] = next((m["official_nm"] for m in doc_marks.get(rid, []) if m.get("official_nm")), "")

    # The course is verified when it comes from YB (the course that was sailed) and the GPS
    # tracks pass its marks. Series row 28 is left out: its Race 1 is only in documents.
    row["course_verified"] = int(len(ys) == 1 and bool(checks))
    if ys and sum(int(y["gps_points"] or 0) for y in ys) > 0:
        row["best_data"] = "gps_tracks"
    elif segments:
        row["best_data"] = "course_marks"
    elif port_a:
        row["best_data"] = "ports_only"
    else:
        row["best_data"] = "none"
    rows.append(row)

with open(OUT, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(len(rows), "legs", dict(Counter(r["best_data"] for r in rows)),
      "| course_nm for", sum(1 for r in rows if r.get("course_nm")),
      "| complete course for", sum(1 for r in rows if r.get("course_complete") == 1))
