"""Train on January-July, choose cut-offs on August, report on September-November.
Usage: uv run scripts/train.py   (writes results/model.json and results/test.json)"""
import json, sys, time
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
sys.path.insert(0, "src")
from cache import cached_rows
from features import FAMILIES, NAMES

t0 = time.time()
rows = cached_rows()
X = np.array([f for _, f, _ in rows])
y = np.array([r["dup"] for r, _, _ in rows])
t = np.array([r["t"] for r, _, _ in rows])
fam = np.array([list(FAMILIES).index(r["family"]) for r, _, _ in rows])
AUG, SEP, DEC = 212 * 24, 243 * 24, 334 * 24
train, tune, test = t < AUG, (t >= AUG) & (t < SEP), (t >= SEP) & (t < DEC)
# One weight set per problem type: potholes and burst mains behave differently.
onehot = np.eye(len(FAMILIES))[fam]
Z = np.concatenate([onehot[:, [k]] * np.c_[np.ones(len(X)), X] for k in range(len(FAMILIES))], axis=1)
mu, sd = Z[train].mean(0), Z[train].std(0) + 1e-9
model = LogisticRegression(max_iter=3000).fit((Z[train] - mu) / sd, y[train])
p_lr = model.predict_proba((Z - mu) / sd)[:, 1]
boost = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.08, random_state=0).fit(np.c_[X, fam][train], y[train])
p_gb = boost.predict_proba(np.c_[X, fam])[:, 1]

# Simple rules. The tuned one gets its best distance and time per problem type from January-July.
dist = np.array([b[2] if b else 1e9 for _, _, b in rows])
gap = np.array([b[3] if b else 1e9 for _, _, b in rows])
is_open = np.array([bool(b and b[4]) for _, _, b in rows])
def f1(pred, truth):
    tp = (pred & truth).sum()
    return 2 * tp / max(1, pred.sum() + truth.sum())
tuned, chosen = np.zeros(len(rows), bool), {}
for k, name in enumerate(FAMILIES):
    here = fam == k
    grid = [(f1(((dist <= d) & (gap <= h) & (is_open | (not need)))[here & train], y[here & train]), d, h, bool(need))
            for d in (1, 15, 30, 60, 100, 150, 250) for h in (6, 24, 72, 168, 336, 720) for need in (False, True)]
    _, d, h, need = max(grid)
    chosen[name] = {"metres": d, "hours": h, "mustBeOpen": need}
    tuned |= here & (dist <= d) & (gap <= h) & (is_open | (not need))
same_address = (dist < 1) & is_open

def cut_for(p, precision):
    """Lowest cut-off on August that reaches the wanted precision."""
    order = np.argsort(-p[tune]); hits = np.cumsum(y[tune][order]); prec = hits / np.arange(1, len(order) + 1)
    ok = np.where(prec >= precision)[0]
    return float(p[tune][order][ok[-1]]) if len(ok) else 1.0
def best_cut(p):
    c = np.quantile(p[tune], np.linspace(0.3, 0.98, 120))
    return float(c[np.argmax([f1(p[tune] >= v, y[tune]) for v in c])])

rng = np.random.default_rng(0)
day = (t // 24).astype(int)
def score(pred, mask):
    out = {}
    a, b, d = pred[mask], y[mask], day[mask]
    days = np.unique(d); idx = np.searchsorted(days, d)
    tp, pp, tt = (np.bincount(idx, w, len(days)) for w in ((a & b).astype(float), a.astype(float), b.astype(float)))
    draws = rng.integers(0, len(days), (1000, len(days)))
    for name, num, den in (("precision", tp, pp), ("recall", tp, tt)):
        s = num[draws].sum(1) / np.maximum(1, den[draws].sum(1))
        out[name] = [round(float(num.sum() / max(1, den.sum())), 4), *(round(float(v), 4) for v in np.quantile(s, (0.025, 0.975)))]
    out["f1"] = round(float(f1(a, b)), 4); out["flagged"] = int(a.sum()); out["duplicates"] = int(b.sum()); out["reports"] = int(mask.sum())
    return out

cuts = {"balanced": best_cut(p_lr), "careful": cut_for(p_lr, 0.9)}
methods = {"same address, still open": same_address, "tuned distance and time rule": tuned,
           "model, balanced": p_lr >= cuts["balanced"], "model, careful": p_lr >= cuts["careful"],
           "boosted trees, balanced": p_gb >= best_cut(p_gb), "boosted trees, careful": p_gb >= cut_for(p_gb, 0.9)}
res = {"source": "NYC 311 Service Requests, 2026 (NYC Open Data)", "split": "train Jan-Jul, cut-offs Aug, test Sep-Nov",
       "counts": {n: int(m.sum()) for n, m in (("train", train), ("tune", tune), ("test", test))}, "tunedRule": chosen,
       "test": {n: score(m, test) for n, m in methods.items()},
       "byType": {name: {n: score(m, test & (fam == k)) for n, m in methods.items()} for k, name in enumerate(FAMILIES)}}
bins = np.linspace(0, 1, 11); which = np.clip(np.digitize(p_lr[test], bins) - 1, 0, 9)
res["calibration"] = [{"said": round(float(p_lr[test][which == i].mean()), 3), "was": round(float(y[test][which == i].mean()), 3), "n": int((which == i).sum())} for i in range(10) if (which == i).any()]
w = (model.coef_[0] / sd); c0 = model.intercept_[0] - (mu * w).sum(); size = len(NAMES) + 1
weights = {name: [round(float(v), 6) for v in (w[k * size: (k + 1) * size] + np.r_[c0, np.zeros(size - 1)])] for k, name in enumerate(FAMILIES)}
json.dump({"features": ["constant", *NAMES], "weights": weights, "cuts": cuts}, open("results/model.json", "w"), indent=1)
json.dump(res, open("results/test.json", "w"), indent=1)
print(res["counts"], chosen)
for n, s in res["test"].items(): print(f"{n:32} precision {s['precision'][0]:.3f} [{s['precision'][1]:.3f},{s['precision'][2]:.3f}]  recall {s['recall'][0]:.3f} [{s['recall'][1]:.3f},{s['recall'][2]:.3f}]  f1 {s['f1']:.3f}")
for name in FAMILIES: print(name, {n: (s["precision"][0], s["recall"][0], s["duplicates"]) for n, s in res["byType"][name].items() if "boost" not in n})
print("calibration", [(c["said"], c["was"], c["n"]) for c in res["calibration"]]); print(f"{time.time() - t0:.1f}s")
