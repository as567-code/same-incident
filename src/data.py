"""Loads the monthly 311 files into plain records, sorted by time."""
import csv, glob, math
from datetime import datetime

LAT0, LON0 = 40.7, -73.95
M_LAT = 111_132.0
M_LON = 111_320.0 * math.cos(math.radians(LAT0))

def hours(s):
    return (datetime.fromisoformat(s[:19]) - datetime(2026, 1, 1)).total_seconds() / 3600 if s else None

def load(pattern="data-raw/*.csv"):
    out, seen = [], set()
    for f in sorted(glob.glob(pattern)):
        for r in csv.DictReader(open(f, newline="", encoding="utf-8")):
            if r["unique_key"] in seen:
                continue
            seen.add(r["unique_key"])
            out.append({
                "id": r["unique_key"], "t": hours(r["created_date"]), "closed": hours(r["closed_date"]),
                "agency": r["agency"], "type": r["complaint_type"], "what": r["descriptor"].strip(),
                "address": r["incident_address"].strip(),
                "street": r["street_name"].strip() or r["intersection_street_1"].strip(),
                "x": (float(r["longitude"]) - LON0) * M_LON, "y": (float(r["latitude"]) - LAT0) * M_LAT,
                "lat": float(r["latitude"]), "lon": float(r["longitude"]), "borough": r["borough"],
                "dup": "duplicate" in r["resolution_description"].lower(),
            })
    out.sort(key=lambda r: (r["t"], r["id"]))
    return out
