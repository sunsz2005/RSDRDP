"""Fit signed double Roman labels to the December 5 diary/sensor graph."""
import argparse
import gzip
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import scipy
from run import csv_output, solve, store
from check_small_graphs import feasible, neighborhoods

HERE = Path(__file__).resolve().parent
FILES = ["HighSchool2013_contactdiaries_network.csv.gz", "HighSchool2013_proximity_net.csv.gz"]
ORIGIN = "https://sociopatterns.org/assets/data/"


def build(inputs):
    reports = set()
    reporters = set()
    with gzip.open(inputs / FILES[0], "rt") as source:
        for line in source:
            i, j, duration = map(int, line.split())
            assert i != j and 1 <= duration <= 4
            reporters.add(i)
            reports.add(tuple(sorted((i, j))))
    contacts = set()
    local = timezone(timedelta(hours=1))  # Marseille, December 2013
    start = int(datetime(2013, 12, 5, tzinfo=local).timestamp())
    with gzip.open(inputs / FILES[1], "rt") as source:
        for line in source:
            t, i, j, _, _ = line.split()
            if start <= int(t) - 20 and int(t) <= start + 86400:
                contacts.add(tuple(sorted((int(i), int(j)))))
    active = {i for edge in contacts for i in edge}
    ids = sorted(reporters & active)
    index = {i: k for k, i in enumerate(ids)}

    def induced(edges):
        return {(index[i], index[j]) for i, j in edges if i in index and j in index}

    base, sensor = induced(reports), induced(contacts)
    assert base and sensor - base
    return dict(ids=ids, diary_edges=sorted(base), additions=sorted(sensor - base),
                diary_reporters=len(reporters), active_sensor_ids=len(active),
                shared_edges=len(base & sensor), sensor_edges=len(sensor))


def audit(labels, graph, budget):
    edges, additions = graph["diary_edges"], graph["additions"]
    n = len(labels)
    base = neighborhoods(n, edges)
    assert feasible(labels, base)
    candidates = neighborhoods(n, additions)
    sums = [labels[i] + sum(labels[j] for j in ns) for i, ns in enumerate(base)]
    for i, ns in enumerate(candidates):
        assert sums[i] - min(budget, sum(labels[j] == -1 for j in ns)) >= 1
    single = [edge for edge in additions if not feasible(labels, neighborhoods(n, [*edges, edge]))]
    union = neighborhoods(n, [*edges, *additions])
    failed = [i for i, ns in enumerate(union) if labels[i] + sum(labels[j] for j in ns) < 1]
    assert feasible(labels, union) == (not failed)
    return dict(single_edge_failures=single, union_failed_vertices=failed)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inputs", type=Path, default=HERE)
    p.add_argument("--out", type=Path, default=HERE / "results/highschool-diary")
    p.add_argument("--seconds", type=int, default=60)
    args = p.parse_args()
    assert args.seconds > 0
    graph = build(args.inputs)
    config = dict(day="2013-12-05", timezone="UTC+01:00", cohort="diary source IDs intersect same-day sensor endpoints",
                  source=ORIGIN, doi="10.1371/journal.pone.0136497", scipy=scipy.__version__,
                  sha256={f: hashlib.sha256((args.inputs/f).read_bytes()).hexdigest() for f in FILES},
                  code_sha256={f: hashlib.sha256((HERE/f).read_bytes()).hexdigest()
                               for f in ("highschool.py","models.py","../check_small_graphs.py")},
                  seconds=args.seconds, seed=0, threads=1, max_rows=50000, budgets=[0,1,2,3])
    protocol = args.out / "protocol.json"
    if protocol.exists() and json.loads(protocol.read_text()) != config:
        raise ValueError("Use a new --out directory for a different protocol.")
    store(protocol, config)
    store(args.out / "graph.json", graph)
    n = len(graph["ids"])
    print("vertices, diary edges, eligible additions:", n, len(graph["diary_edges"]), len(graph["additions"]), flush=True)
    summary = []
    for b in config["budgets"]:
        file = args.out / f"b{b}.json"
        if file.exists():
            result = json.loads(file.read_text())["model"]
        else:
            result = solve(n, graph["diary_edges"], graph["additions"], b, "compact", args.seconds, 50000, 0)
        checks = audit(result["labels"], graph, b) if result["labels"] is not None else None
        store(file, dict(budget=b, model=result, checks=checks))
        summary.append(dict(budget=b,status=result["status"],lower=result["bound"],upper=result["objective"],
                            solve_s=result["solve_s"],
                            single_failures=len(checks["single_edge_failures"]) if checks else None,
                            union_failed_vertices=len(checks["union_failed_vertices"]) if checks else None))
        csv_output(args.out / "summary.csv", summary)
        print(summary[-1], flush=True)


if __name__ == "__main__":
    main()
