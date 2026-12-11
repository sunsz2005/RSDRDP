"""Re-evaluate budget two on nested duration thresholds with fixed diary vertices."""
import gzip
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from highschool import HERE, FILES, audit, solve, store

base = HERE / "results/highschool-diary"
out = HERE / "results/highschool-duration"
graph = json.loads((base / "graph.json").read_text())
ids = {i: k for k, i in enumerate(graph["ids"])}
eligible = set(map(tuple, graph["additions"]))
start = datetime(2013, 12, 5, tzinfo=timezone(timedelta(hours=1))).timestamp()
counts = Counter()
with gzip.open(HERE / FILES[1], "rt") as source:
    for line in source:
        t, i, j, _, _ = line.split()
        if start <= int(t)-20 and int(t) <= start+86400 and int(i) in ids and int(j) in ids:
            pair = tuple(sorted((ids[int(i)], ids[int(j)])))
            if pair in eligible:
                counts[pair] += 20
assert set(counts) == eligible
for seconds in (300, 900):
    edges = sorted(edge for edge, duration in counts.items() if duration >= seconds)
    model = solve(len(ids), graph["diary_edges"], edges, 2, "compact", 60, 50000, 0)
    checks = audit(model["labels"], dict(graph, additions=edges), 2) if model["labels"] else None
    store(out / f"duration-{seconds}.json", dict(duration_seconds=seconds, budget=2,
          time_limit=60, seed=0, baseline=base.name, additions=edges, model=model, checks=checks))
    print(seconds, len(edges), model["status"], model["bound"], model["objective"], flush=True)
