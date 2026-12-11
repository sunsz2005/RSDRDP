"""Exhaustive scenario and local-certificate checks for the manuscript examples."""
from itertools import combinations, product


def neighborhoods(n, edges):
    rows = [set() for _ in range(n)]
    for u, v in edges:
        rows[u].add(v)
        rows[v].add(u)
    return rows


def feasible(labels, rows):
    for v, neighbors in enumerate(rows):
        values = [labels[u] for u in neighbors]
        if labels[v] + sum(values) < 1:
            return False
        if labels[v] == -1 and 3 not in values and values.count(2) < 2:
            return False
        if labels[v] == 1 and not any(value >= 2 for value in values):
            return False
    return True


def verify(n, edges):
    missing = sorted(set(combinations(range(n), 2)) - set(edges))
    nominal = neighborhoods(n, edges)
    candidates = neighborhoods(n, missing)
    scenarios = [[neighborhoods(n, edges + list(extra))
                  for extra in combinations(missing, budget)] for budget in range(3)]
    best = [3 * n] * 3
    for labels in product((-1, 1, 2, 3), repeat=n):
        if not feasible(labels, nominal):
            continue
        sums = [labels[v] + sum(labels[u] for u in row)
                for v, row in enumerate(nominal)]
        counts = [sum(labels[u] == -1 for u in row) for row in candidates]
        survives = True
        for budget, graphs in enumerate(scenarios):
            survives = survives and all(feasible(labels, graph) for graph in graphs)
            certificate = all(s - min(budget, a) >= 1 for s, a in zip(sums, counts))
            if survives != certificate:
                raise AssertionError((labels, budget, survives, certificate))
            if survives:
                best[budget] = min(best[budget], sum(labels))
    return best


if __name__ == "__main__":
    for name, n, edges in [
        ("Two disjoint three-vertex paths", 6, [(0, 1), (0, 2), (3, 4), (3, 5)]),
        ("Star with four leaves", 5, [(0, i) for i in range(1, 5)]),
        ("Star with six leaves", 7, [(0, i) for i in range(1, 7)]),
    ]:
        print(name, verify(n, edges))
