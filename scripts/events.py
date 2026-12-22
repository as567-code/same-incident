"""Finds the most-reported incidents in the test months and saves them for the site.
Reports join an incident when the careful cut-off is met. House numbers are dropped."""
import collections, json, math, sys
sys.path.insert(0, "src")
from cache import cached_rows

M = json.load(open("results/model.json"))
def prob(fam, f):
    w = M["weights"][fam]
    return 1 / (1 + math.exp(-(w[0] + sum(a * b for a, b in zip(w[1:], f)))))
root, members, info = {}, collections.defaultdict(list), {}
for r, f, best in cached_rows():
    if r["t"] < 236 * 24 or r["t"] >= 334 * 24:
        continue
    p = prob(r["family"], f)
    link = best[1]["id"] if best and p >= M["cuts"]["careful"] and best[1]["id"] in root else None
    root[r["id"]] = root[link] if link else r["id"]
    members[root[r["id"]]].append(r["id"])
    info[r["id"]] = (r, p, best)
big = sorted((k for k in members if info[k][0]["t"] >= 243 * 24), key=lambda k: -len(members[k]))
seen, picked = collections.Counter(), []
for k in big:
    fam = info[k][0]["family"]
    if seen[fam] < 3:
        seen[fam] += 1; picked.append(k)
for k in picked[:12]:
    rs = [info[i][0] for i in members[k]]; a = rs[0]
    print(k, a["family"], a["borough"], a["street"], f"{len(rs)} reports over {rs[-1]['t'] - a['t']:.1f} h, staff marked {sum(r['dup'] for r in rs)}", "day", round(a["t"] / 24, 1), "lat", round(a["lat"], 5), "lon", round(a["lon"], 5))
sizes = collections.Counter(min(len(v), 10) for k, v in members.items() if info[k][0]["t"] >= 243 * 24)
print("incident sizes", sorted(sizes.items()))
