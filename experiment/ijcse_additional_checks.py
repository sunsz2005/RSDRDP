"""Check cycle boundary cases, archived diary labels and paired matrix sizes."""
import json
from itertools import combinations
from pathlib import Path
from statistics import median

from run import solve, store
from check_small_graphs import feasible, neighborhoods

root = Path(__file__).resolve().parent / "results"
out = root / "ijcse-additional-checks"


def load(path):
    return json.loads(path.read_text())


def school():
    graph = load(root / "highschool-diary/graph.json")
    nominal = load(root / "highschool-diary/b0.json")["model"]["labels"]
    rows = []
    for seconds in (300, 900):
        case = load(root / f"highschool-duration/duration-{seconds}.json")
        for name, labels in (("diary", nominal), ("reoptimised", case["model"]["labels"])):
            failures = []
            tested = 0
            for k in range(3):
                for extra in combinations(case["additions"], k):
                    tested += 1
                    edges = [*graph["diary_edges"], *extra]
                    if not feasible(labels, neighborhoods(len(labels), edges)):
                        failures.append(extra)
            if name == "reoptimised":
                assert not failures
            rows.append(dict(seconds=seconds, solution=name, weight=sum(labels),
                             tested=tested, failed=len(failures), failures=failures))
            print(seconds, name, sum(labels), tested, len(failures), flush=True)
    store(out / "school.json", rows)


def scaling():
    base = root / "scale-full-5445b24cccb8/jobs"
    trees = sorted(p.name.split("-q")[0] for p in base.glob("*-q100-b3.json"))
    assert len(set(trees)) == len(trees) == 9
    rows = []
    for q in (5, 100):
        for tree in trees:
            name = f"{tree}-q{q}-b3.json"
            compact = next(m for m in load(base / name)["models"] if m["method"] == "compact")
            local = load(root / "cycles-and-local/jobs" / name)
            rows.append(dict(tree=tree, q=q, compact_rows=compact["rows"], local_rows=local["rows"],
                             compact_nnz=compact["nnz"], local_nnz=local["nnz"]))
        print(q, {k: median(r[k] for r in rows if r["q"] == q)
                  for k in ("compact_rows", "local_rows", "compact_nnz", "local_nnz")}, flush=True)
    store(out / "scaling.json", rows)


def cycles():
    for n in range(3, 22, 3):
        edges = [(i, i+1) for i in range(n-1)] + [(0,n-1)]
        missing = sorted(set(combinations(range(n), 2)) - set(edges))
        for b in (0, 2):
            model = solve(n, edges, missing, b, "compact", 60, 50000, 0)
            assert model["status"] == "optimal" and abs(model["objective"] - model["bound"]) < 1e-6
            store(out / f"C{n}-b{b}.json", model)
            print(n, b, model["objective"], flush=True)


if __name__ == "__main__":
    school()
    scaling()
    cycles()
