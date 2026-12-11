"""Exact formulations, a worst-case witness and a direct scenario oracle."""
from itertools import combinations, product
from math import comb, ceil, isfinite
from time import perf_counter
import warnings

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from check_small_graphs import feasible, neighborhoods

LABELS = (-1, 1, 2, 3)


def scenarios(candidates, budget):
    for k in range(min(len(candidates), budget) + 1):
        yield from combinations(candidates, k)


def count_scenarios(q, b):
    return sum(comb(q, k) for k in range(min(q, b) + 1))


def failure(labels, rows, eligible, budget):
    """Return a genuine counterexample or None. Edges are zero-based."""
    if not feasible(labels, rows):
        return {"edges": [], "reason": "nominal"}
    for v, neighbors in enumerate(rows):
        s = labels[v] + sum(labels[u] for u in neighbors)
        negatives = sorted(u for u in eligible[v] if labels[u] == -1)
        if s <= min(budget, len(negatives)):
            return {"vertex": v, "edges": [sorted((v, u)) for u in negatives[:s]]}
    return None


def enumerate_small(n, edges, candidates, budget):
    """Compare the original rules and the certificate for every nominally feasible labeling."""
    rows = neighborhoods(n, edges)
    eligible = neighborhoods(n, candidates)
    completions = [neighborhoods(n, list(edges) + list(extra))
                   for extra in scenarios(candidates, budget)]
    best = None
    checked = 0
    witness_example = None
    for labels in product(LABELS, repeat=n):
        if not feasible(labels, rows):
            continue
        checked += 1
        direct = all(feasible(labels, graph) for graph in completions)
        witness = failure(labels, rows, eligible, budget)
        if direct != (witness is None):
            raise AssertionError(("certificate mismatch", labels, witness))
        if witness and witness_example is None:
            graph = neighborhoods(n, list(edges) + witness["edges"])
            if feasible(labels, graph):
                raise AssertionError(("invalid witness", labels, witness))
            witness_example = dict(labels=labels, **witness)
        if direct and (best is None or sum(labels) < sum(best)):
            best = labels
    return dict(objective=sum(best), labels=best, nominal_checked=checked,
                failure_example=witness_example)


def solve(n, edges, candidates, b, method, seconds, row_limit, seed):
    start = perf_counter()
    compact = method == "compact"
    local = method == "local"
    if method not in ("compact", "local", "explicit"):
        raise ValueError(method)
    variables = (5 if compact else 4) * n
    groups = count_scenarios(len(candidates), b)
    row_count = 5 * n if compact else n + 3 * n * groups
    eligible = neighborhoods(n, candidates)
    if local:
        row_count = 3*n + sum(count_scenarios(len(row), b) for row in eligible)
    record = dict(method=method, variables=variables, planned_rows=row_count,
                  scenarios=groups, objective=None, bound=None, labels=None,
                  build_s=0.0, solve_s=0.0, rows=None, nnz=None)
    if row_count > row_limit:
        return dict(record, status="row_limit")
    rows = neighborhoods(n, edges)
    rr, cc, vv, lo, hi = [], [], [], [], []

    def add(terms, lower, upper=np.inf):
        i = len(lo)
        for column, value in terms:
            if value:
                rr.append(i)
                cc.append(column)
                vv.append(value)
        lo.append(lower)
        hi.append(upper)

    for v in range(n):
        add([(4*v+i, 1) for i in range(4)], 1, 1)

    def vertex_rules(v, neighbors, robust):
        add([(4*v, -2)] + [(4*u+i, coef) for u in neighbors
                            for i, coef in ((2, 1), (3, 2))], 0)
        add([(4*v+1, -1)] + [(4*u+i, 1) for u in neighbors for i in (2, 3)], 0)
        closed = [(4*u+i, value) for u in (*neighbors, v)
                  for i, value in enumerate(LABELS)]
        if robust:
            degree = len(eligible[v])
            z = 4*n + v
            add(closed + [(z, -min(b, degree))], 1)
            add(closed + [(4*u, -1) for u in eligible[v]] + [(z, degree)], 1)
        elif local:
            for added in scenarios(sorted(eligible[v]), b):
                add(closed + [(4*u+i, value) for u in added
                              for i, value in enumerate(LABELS)], 1)
        else:
            add(closed, 1)

    extras = [()] if compact or local else scenarios(candidates, b)
    for extra in extras:
        if perf_counter() - start >= seconds:
            return dict(record, status="build_timeout", build_s=perf_counter()-start)
        graph = neighborhoods(n, list(edges) + list(extra)) if extra else rows
        for v, neighbors in enumerate(graph):
            vertex_rules(v, sorted(neighbors), compact)
    matrix = coo_matrix((vv, (rr, cc)), shape=(len(lo), variables)).tocsc()
    del rr, cc, vv
    obj = np.zeros(variables)
    obj[:4*n] = np.tile(LABELS, n)
    constraints = LinearConstraint(matrix, lo, hi)
    bounds = Bounds(np.zeros(variables), np.ones(variables))
    record.update(rows=len(lo), nnz=matrix.nnz, build_s=perf_counter()-start)
    remaining = seconds - record["build_s"]
    if remaining <= 0:
        return dict(record, status="build_timeout")
    # scipy.optimize.milp forwards these HiGHS-specific options verbatim.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Unrecognized options detected.*", category=RuntimeWarning)
        before = perf_counter()
        result = milp(obj, integrality=np.ones(variables), bounds=bounds,
                      constraints=constraints, options=dict(threads=1, random_seed=seed,
                      time_limit=remaining, mip_rel_gap=0.0))
        record["solve_s"] = perf_counter()-before
    record["status"] = {0:"optimal", 1:"limit", 2:"infeasible", 3:"unbounded"}.get(result.status,"error")
    record["message"] = result.message
    lb = getattr(result, "mip_dual_bound", None)
    if lb is not None and isfinite(lb):
        record["bound"] = float(lb)
    if result.x is not None:
        blocks = result.x[:4*n].reshape(n, 4)
        if np.max(np.abs(blocks - np.rint(blocks))) > 1e-5 or not np.all(np.rint(blocks).sum(axis=1)==1):
            raise AssertionError("nonintegral incumbent")
        labels = [LABELS[i] for i in blocks.argmax(axis=1)]
        witness = failure(labels, rows, eligible, b)
        if witness or abs(sum(labels)-result.fun)>1e-5:
            raise AssertionError((method, labels, witness, result.fun))
        record.update(labels=labels, objective=sum(labels))
    if result.status == 0 and (record["objective"] is None or lb is None or
                              ceil(lb-1e-5) != record["objective"]):
        raise AssertionError(("optimality certificate", record))
    if result.status not in (0, 1):
        raise RuntimeError(record)  # all-2 is always feasible
    return record
