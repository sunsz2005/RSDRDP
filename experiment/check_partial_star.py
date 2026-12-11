"""Regression for a half-candidate star outside the complete-candidate theorem."""
from run import enumerate_small, solve

edges = [(0, v) for v in range(1, 5)]
candidates = [(1, 2), (1, 3), (2, 3)]
assert enumerate_small(5, edges, candidates, 2)["objective"] == 1
for method in ("compact", "local", "explicit"):
    result = solve(5, edges, candidates, 2, method, 60, 50000, 0)
    assert result["status"] == "optimal" and result["objective"] == 1
