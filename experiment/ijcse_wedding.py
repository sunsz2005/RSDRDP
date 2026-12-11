"""Run the wedding temporal holdout on the published 10-second edge list."""
import argparse
import csv
import hashlib
from pathlib import Path

from run import HERE, solve, store
from check_small_graphs import feasible, neighborhoods
from models import failure

MIDPOINT = 1760
END = 3520


def load_graph(path, columns=None):
    halves = [set(), set()]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = columns or reader.fieldnames
        if not fields or len(fields) != 3 or not set(fields) <= set(reader.fieldnames or []):
            raise ValueError("Supply the timestamp, first ID and second ID headers with --columns.")
        for row in reader:
            stamp, u, v = (row[k].strip() for k in fields)
            time = int(stamp)
            if time % 10 or not 0 <= time <= END or not u or not v or u == v:
                raise ValueError(f"Invalid event at CSV line {reader.line_num}")
            halves[int(time > MIDPOINT)].add(tuple(sorted((u, v))))
    early, late = halves
    if not early or not late:
        raise ValueError("Both halves must contain recorded contacts.")
    ids = sorted({v for edge in early for v in edge})
    index = {v: i for i, v in enumerate(ids)}
    retained = {e for e in late if all(v in index for v in e)}

    def encode(edges):
        return sorted((index[u], index[v]) for u, v in edges)

    return dict(ids=ids, edges=encode(early), candidates=encode(retained - early),
                repeated_late_pairs=len(retained & early), excluded_late_pairs=len(late - retained),
                columns=list(fields))


def audit(labels, edges, candidates):
    n = len(labels)
    rows = neighborhoods(n, edges)
    eligible = neighborhoods(n, candidates)
    if not feasible(labels, rows):
        raise ValueError("Invalid first-half assignment")
    margins = [labels[v] + sum(labels[u] for u in row) for v, row in enumerate(rows)]
    thresholds = [s for v, s in enumerate(margins) if s <= sum(labels[u] == -1 for u in eligible[v])]
    radius = min(thresholds, default=None)
    witness = None
    if radius is not None:
        witness = failure(labels, rows, eligible, radius)
        assert witness and len(witness["edges"]) == radius
        assert not feasible(labels, neighborhoods(n, edges + witness["edges"]))
    return dict(minimum_failing_additions=radius, witness=witness,
                all_later_edges_feasible=feasible(labels, neighborhoods(n, edges + candidates)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--columns", nargs=3, metavar=("TIME", "U", "V"))
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--out", type=Path, default=HERE / "results/wedding-temporal")
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("--seconds must be positive")
    graph = load_graph(args.csv, args.columns)
    n = len(graph["ids"])
    edges, candidates = graph["edges"], graph["candidates"]
    import scipy
    protocol = dict(source="10.5281/zenodo.20430824", sha256=hashlib.sha256(args.csv.read_bytes()).hexdigest(),
                    midpoint_seconds=MIDPOINT, end_seconds=END, time_is_bin_end=True,
                    seconds=args.seconds, seed=0, threads=1, scipy=scipy.__version__,
                    columns=graph["columns"], budgets=[0, 1, 2])
    import json
    protocol_file = args.out / "protocol.json"
    if protocol_file.exists() and json.loads(protocol_file.read_text()) != protocol:
        raise ValueError("Use a separate output directory for changed inputs or settings.")
    store(protocol_file, protocol)
    store(args.out / "graph.json", graph)
    for budget in protocol["budgets"]:
        result = solve(n, edges, candidates, budget, "compact", args.seconds, 50000, 0)
        checked = None
        if result["labels"] is not None:
            checked = audit(result["labels"], edges, candidates)
            radius = checked["minimum_failing_additions"]
            assert radius is None or radius > budget
        store(args.out / f"b{budget}.json", dict(model=result, audit=checked))
        print(budget, result["status"], result["bound"], result["objective"], flush=True)


if __name__ == "__main__":
    main()
