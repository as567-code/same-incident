import copy, json, math
from features import NAMES, build, family, nearest_facts

def report(i, t, x=0.0, y=0.0, what="Leak (Use Comments) (WA2)", closed=None):
    return {"id": str(i), "t": float(t), "x": x, "y": y, "what": what, "closed": closed, "dup": False}

def features(reports):
    return {r["id"]: f for r, f, _ in build(reports)}

def test_problem_types():
    assert family("Possible Water Main Break (Use Comments) (WA1)") == "leak"
    assert family("Hydrant Leaking (WC1)") == "hydrant"
    assert family("Pothole") == "pothole"
    assert family("Cave-in") is None

def test_first_report_has_nothing_nearby():
    f = features([report(1, 0)])["1"]
    assert f == [1.0] + [0.0] * (len(NAMES) - 1)

def test_later_reports_never_change_an_earlier_one():
    base = [report(1, 0), report(2, 5, x=40), report(3, 9, x=80)]
    later = base + [report(4, 10), report(5, 11, x=5)]
    a, b = features(base), features(later)
    assert all(a[k] == b[k] for k in a)

def test_closing_after_the_call_is_not_visible_at_the_call():
    open_forever, closed_later = report(1, 0), report(1, 0, closed=50.0)
    new = report(2, 10, x=20)
    assert features([open_forever, new])["2"] == features([closed_later, new])["2"]
    closed_before = report(1, 0, closed=5.0)
    assert features([closed_before, new])["2"] != features([open_forever, new])["2"]

def test_the_label_is_never_a_feature():
    rows = [report(1, 0), report(2, 3, x=10), report(3, 4, x=12)]
    flipped = copy.deepcopy(rows)
    for r in flipped:
        r["dup"] = True
    assert features(rows) == features(flipped)

def test_far_old_or_different_reports_are_ignored():
    new = report(9, 1000)
    for other in (report(1, 999, x=400), report(1, 100), report(1, 999, what="Pothole")):
        assert features([other, new])["9"][0] == 1.0

def test_distance_and_counts():
    f, best = nearest_facts(report(3, 30), [report(1, 0, x=90), report(2, 29, x=30)])
    assert best[1]["id"] == "2" and math.isclose(f[1], math.log1p(3)) and math.isclose(f[6], math.log1p(1)) and math.isclose(f[7], math.log1p(2))

def test_readme_numbers_match_results():
    t = json.load(open("results/test.json"))
    readme = open("README.md").read()
    for method in ("same address, still open", "tuned distance and time rule", "model, balanced", "model, careful"):
        s = t["test"][method]
        assert f"| {100 * s['precision'][0]:.1f}% | {100 * s['recall'][0]:.1f}% |" in readme, method
    leak = t["byType"]["leak"]["model, careful"]
    assert f"{100 * leak['precision'][0]:.1f}%" in readme and f"{100 * leak['recall'][0]:.1f}%" in readme
    assert f"{t['counts']['test']:,}" in readme
