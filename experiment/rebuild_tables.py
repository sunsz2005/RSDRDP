"""Rebuild the manuscript tables from the archived run records."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--results-root", type=Path, default=root / "results")
parser.add_argument("--local-batch", default="cycles-and-local")
parser.add_argument("--validate-batch", default="validate-full-776253e098b4")
parser.add_argument("--cost-batch", default="cost-full-d3f43df1d90d")
parser.add_argument("--scale-batch", default="scale-full-5445b24cccb8")
args = parser.parse_args()
target = root.parent / "RSDRDP_IJCSE" / "tables"
target.mkdir(exist_ok=True)


def read(name):
    with (args.results_root / name).open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def write(name, rows):
    lines = [" & ".join(map(str, row)) + r"\\" for row in rows]
    (target / name).write_text("\n".join(lines) + "\n", encoding="ascii")


def milliseconds(rows, key):
    return f"{1000 * median(float(r[key]) for r in rows):.1f}"


validation = read(Path(args.validate_batch) / "runs.csv")
checks = []
for label, prefix in [("Graph atlas, orders 1--5", "atlas"),
                      ("Two disjoint three-vertex paths", "twoP3"),
                      ("Stars $K_{1,4}$ and $K_{1,6}$", "star"), ("Total", "")]:
    group = [r for r in validation if r["id"].startswith(prefix)]
    count = len({(r["id"], r["budget"]) for r in group})
    certified = [sum(r["method"] == method and r["status"] == "optimal"
                     and r["objective"] == r["oracle_optimum"] for r in group)
                 for method in ("compact", "explicit")]
    checks.append([label, count, *certified])
write("validation.tex", checks)

scale = read(Path(args.scale_batch) / "runs.csv")
local = read(Path(args.local_batch) / "scale.csv")
global_rows, local_rows = [], []
for b in map(str, range(4)):
    models = [{r["id"]: r for r in scale if r["budget"] == b and r["method"] == method}
              for method in ("compact", "explicit")]
    assert models[0].keys() == models[1].keys()
    opt = [{k for k, r in model.items() if r["status"] == "optimal"} for model in models]
    matched = [[m[k] for k in opt[0] & opt[1]] for m in models]
    cap = sum(r["status"] == "row_limit" for r in models[1].values())
    global_rows.append([b, len(opt[0]), len(opt[1]), cap,
                        *(milliseconds(rows, key) for key in ("build_s", "solve_s")
                          for rows in matched)])
    group = [r for r in local if r["budget"] == b and r["status"] == "optimal"]
    assert all(r["instance"] in opt[0] and r["objective"] == models[0][r["instance"]]["objective"]
               for r in group)
    local_rows.append([b, len(group), *(f"{median(int(r[k]) for r in group):g}"
                      for k in ("compact_rows", "local_rows")),
                      *(milliseconds(group, k) for k in ("compact_solve", "local_solve"))])
write("global.tex", global_rows)
write("local.tex", local_rows)

# Only substitute a follow-up optimum for its own uncertified run.
weights = {}
for row in read(Path(args.cost_batch) / "cost_by_graph.csv"):
    instance, b = row["instance"], int(row["budget"])
    if row["status"] == "optimal":
        value = int(row["optimum"])
    else:
        path = args.results_root / "cost-extension-120s" / f"{instance}-b{b}.json"
        job = json.loads(path.read_text())
        model, = job["models"]
        assert (job["id"], job["budget"]) == (instance, b)
        assert model["status"] == "optimal" and abs(model["bound"] - model["objective"]) < 1e-5
        value = model["objective"]
    record = weights.setdefault((row["family"], instance), {})
    assert b not in record
    record[b] = value
assert len(weights) == 133 and all(set(w) == set(range(4)) for w in weights.values())

increments = []
for family, label in [("path", "Paths"), ("cycle", "Cycles"), ("prism", "Prisms"),
                      ("star", "Even-leaf stars"), ("cubic", "Random cubic graphs"),
                      ("tree", "Random trees"), (None, "All instances")]:
    group = [w for (f, _), w in weights.items() if family in (None, f)]
    cells = [label, len(group)]
    for b in (1, 2, 3):
        diff = [w[b] - w[b-1] for w in group]
        assert min(diff) >= 0
        cells.extend([sum(x > 0 for x in diff), f"{sum(diff)/len(group):.2f}"])
    increments.append(cells)
write("increments.tex", increments)

school = read("highschool-diary/summary.csv")
assert [int(r["budget"]) for r in school] == list(range(4))
write("highschool.tex", [[r["budget"], f"{float(r['lower']):g}", r["upper"],
                          r["single_failures"], r["union_failed_vertices"]] for r in school])
