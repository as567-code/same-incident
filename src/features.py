"""For each new report: what do we already know nearby? Uses only facts available at that moment."""
import math
from collections import defaultdict

FAMILIES = {
    "hydrant": ("hydrant running", "hydrant leaking", "hydrant defective"),
    "leak": ("leak", "water main break"),
    "no water": ("no water", "low water pressure", "low pressure"),
    "dirty water": ("dirty water", "rusty", "cloudy"),
    "pothole": ("pothole",),
}
REACH = 300.0       # metres
WINDOW = 30 * 24.0  # hours

def family(what):
    w = what.lower()
    for name, words in FAMILIES.items():
        if any(k in w for k in words):
            return name
    return None

NAMES = ["none nearby", "log distance", "log hours", "same place", "same wording", "still open",
         "reports 24h 100m", "reports 7d 100m", "reports 24h 300m", "distance x hours"]

def nearest_facts(r, earlier):
    """earlier: same-family reports before r, within REACH and WINDOW. Returns (features, best match)."""
    if not earlier:
        return [1.0] + [0.0] * (len(NAMES) - 1), None
    best = None
    d24 = d7 = far24 = 0
    for q in earlier:
        dist = math.hypot(r["x"] - q["x"], r["y"] - q["y"])
        gap = r["t"] - q["t"]
        is_open = q["closed"] is None or q["closed"] > r["t"]
        # Closest in space, with a penalty for age and for having been closed already.
        cost = math.log1p(dist / 10) + 0.5 * math.log1p(gap / 24) + (0 if is_open else 0.7)
        if best is None or cost < best[0]:
            best = (cost, q, dist, gap, is_open)
        if dist <= 100:
            d24 += gap <= 24
            d7 += gap <= 168
        far24 += gap <= 24
    _, q, dist, gap, is_open = best
    ld, lh = math.log1p(dist / 10), math.log1p(gap)
    f = [0.0, ld, lh, float(dist < 1), float(q["what"] == r["what"]), float(is_open),
         math.log1p(d24), math.log1p(d7), math.log1p(far24), ld * lh]
    return f, best

def build(reports):
    """Yields (report, features, best match) in time order for reports in a known family."""
    cells = defaultdict(list)
    for r in reports:
        fam = family(r["what"])
        if fam is None:
            continue
        gx, gy = int(r["x"] // REACH), int(r["y"] // REACH)
        earlier = []
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                cell = cells[(fam, gx + a, gy + b)]
                while cell and r["t"] - cell[0]["t"] > WINDOW:
                    cell.pop(0)
                for q in cell:
                    if math.hypot(r["x"] - q["x"], r["y"] - q["y"]) <= REACH:
                        earlier.append(q)
        f, best = nearest_facts(r, earlier)
        yield {**r, "family": fam}, f, best
        cells[(fam, gx, gy)].append(r)
