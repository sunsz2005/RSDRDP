"""Independently bound the three open school optima by local enumeration."""
import json
from math import ceil
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from highschool import audit
from run import csv_output, solve, store

root = Path(__file__).resolve().parent / "results"
base = root / "highschool-diary"
out = root / "highschool-local-60s"


def refine(budget):
    graph = json.loads((base / "graph.json").read_text())
    old = json.loads((base / f"b{budget}.json").read_text())["model"]
    new = solve(len(graph["ids"]), graph["diary_edges"], graph["additions"],
                budget, "local", 60, 50000, 0)
    if new["labels"] is not None:
        audit(new["labels"], graph, budget)
    best = min((m for m in (old, new) if m["labels"] is not None), key=lambda m: m["objective"])
    lower = max(ceil(m["bound"]-1e-5) for m in (old, new) if m["bound"] is not None)
    assert lower <= best["objective"]
    store(out / f"b{budget}.json", dict(budget=budget, seconds=60, seed=0, baseline=base.name,
          model=new, best_labels=best["labels"], checks=audit(best["labels"], graph, budget)))
    return dict(budget=budget, compact_lower=old["bound"], compact_upper=old["objective"],
                local_lower=new["bound"], local_upper=new["objective"], local_rows=new["planned_rows"],
                combined_lower=lower, combined_upper=best["objective"])


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(refine, (1, 2, 3)))
    csv_output(out / "summary.csv", rows)
    print(rows)
