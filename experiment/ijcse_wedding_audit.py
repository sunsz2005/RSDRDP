"""Audit the archived wedding solutions by enumerating every one- and two-edge addition."""
import csv
import json
from itertools import combinations
from pathlib import Path

import numpy as np
from run import HERE, store
from check_small_graphs import feasible, neighborhoods


def main():
    directory = HERE / "results/wedding-temporal"
    read = lambda name: json.loads((directory / name).read_text())
    graph = read("graph.json")
    ids = graph["ids"]
    edges, additions = graph["edges"], graph["candidates"]
    with (HERE.parent / "wedding/temporal_edge_list.csv").open(newline="", encoding="utf-8-sig") as file:
        events = {(int(r["t"]), *sorted((r["i"], r["j"]))) for r in csv.DictReader(file)}
    early = {(u,v) for t,u,v in events if t <= 1760}
    late = {(u,v) for t,u,v in events if t > 1760}
    assert early == {(ids[u],ids[v]) for u,v in edges}
    assert {(u,v) for u,v in late-early if u in ids and v in ids} == {(ids[u],ids[v]) for u,v in additions}
    rows = neighborhoods(len(ids), edges)
    scenarios = list(combinations(range(len(additions)), 2))
    changes = np.zeros((len(additions),len(ids)), dtype=np.int16)
    pair_indices = np.array(scenarios).reshape(-1,2)
    checks = []
    for b in range(3):
        model = read(f"b{b}.json")["model"]
        labels = model["labels"]
        if labels is None:
            continue
        assert feasible(labels, rows) and sum(labels) == model["objective"]
        margins = np.array([labels[i]+sum(labels[j] for j in row) for i,row in enumerate(rows)])
        for k,(u,v) in enumerate(additions):
            changes[k,u],changes[k,v] = labels[v],labels[u]
        singles = int(np.any(margins+changes < 1, axis=1).sum())
        doubles = 0
        for offset in range(0,len(pair_indices),2048):
            i,j = pair_indices[offset:offset+2048].T
            doubles += int(np.any(margins+changes[i]+changes[j]<1,axis=1).sum())
        assert b < 1 or singles == 0
        assert b < 2 or doubles == 0
        checks.append(dict(budget=b, weight=sum(labels), single_failures=singles,double_failures=doubles))
    store(directory/"enumeration.json", dict(events=len(events),episodes=sum((t-10,u,v) not in events for t,u,v in events),
          pairs=len(early|late), single_sets=len(additions), double_sets=len(pair_indices), checks=checks))
    print(checks)


if __name__ == "__main__":
    main()
