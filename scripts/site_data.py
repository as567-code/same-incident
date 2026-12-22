"""Writes docs/data.json: three real incidents to replay, the model, and the test results.
House numbers are never included. Usage: uv run scripts/site_data.py"""
import json, math, sys
sys.path.insert(0, "src")
from cache import cached_rows
from data import LAT0, LON0, M_LAT, M_LON

M, T = json.load(open("results/model.json")), json.load(open("results/test.json"))
EVENTS = [("a", "70577054", "Snyder Avenue, Brooklyn", 168), ("b", "70673623", "7 Avenue, Brooklyn", 168), ("c", "70356018", "Lincoln Place, Brooklyn", 120)]

def prob(fam, f):
    w = M["weights"][fam]
    return 1 / (1 + math.exp(-(w[0] + sum(a * b for a, b in zip(w[1:], f)))))

def plain(what):
    w = what.lower()
    for key, name in (("main break", "Possible main break"), ("running full", "Hydrant running full"), ("hydrant running", "Hydrant running"),
                      ("hydrant leaking", "Hydrant leaking"), ("hydrant", "Hydrant"), ("leak", "Water leak")):
        if key in w:
            return name
    return what.split("(")[0].strip()

rows = cached_rows()
events = []
for key, first, title, hours in EVENTS:
    r0 = next(r for r, _, _ in rows if r["id"] == first)
    cx, cy, t0, fam = r0["x"], r0["y"], r0["t"], r0["family"]
    local = lambda r: (round(r["x"] - cx, 1), round(r["y"] - cy, 1))
    # Everything the model could have looked at: same type, 30 days back, up to 600 m away.
    kept = [(r, f) for r, f, _ in rows if r["family"] == fam and t0 - 720 <= r["t"] <= t0 + hours and math.hypot(r["x"] - cx, r["y"] - cy) <= 600]
    wording = sorted({r["what"] for r, _ in kept})
    reports = []
    for r, f in kept:
        x, y = local(r)
        # Exact values so the browser reproduces the Python probability.
        reports.append({"h": round(r["t"] - t0, 4), "x": x, "y": y, "closed": None if r["closed"] is None else round(r["closed"] - t0, 4),
                        "what": wording.index(r["what"]), "street": r["street"].title(), "staff": r["dup"], "p": round(prob(fam, f), 4),
                        "show": r["t"] >= t0 and math.hypot(x, y) <= 300})
    streets = []
    for s in json.load(open(f"data-raw/streets_{key}.json")):
        for line in s["the_geom"]["coordinates"]:
            pts = [(round((lo - LON0) * M_LON - cx), round((la - LAT0) * M_LAT - cy)) for lo, la in line]
            name = (s.get("stname_label") or s.get("full_street_name") or s.get("street_name") or "").title()
            streets.append([name, int(float(s.get("streetwidth") or 30)), pts])
    shown = [r for r in reports if r["show"]]
    events.append({"title": title, "family": fam, "wording": [plain(w) for w in wording], "rawWording": wording, "hours": hours, "reports": reports, "streets": streets})
    linked = sum(r["p"] >= M["cuts"]["careful"] for r in shown)
    print(title, fam, f"{len(shown)} reports shown, {linked} linked, staff marked {sum(r['staff'] for r in shown)}, both {sum(r['staff'] and r['p'] >= M['cuts']['careful'] for r in shown)}")
json.dump({"model": M, "test": T, "events": events}, open("docs/data.json", "w"), separators=(",", ":"))
print("cuts", M["cuts"]); print([k for k in json.load(open("data-raw/streets_a.json"))[0] if "name" in k or "st" in k][:20])
