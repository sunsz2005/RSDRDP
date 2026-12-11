"""Reproduce the three RSDRDP experiments. See README.md for commands."""
import argparse
import csv
import hashlib
import json
import os
import platform
import random
import sys
from itertools import combinations
from pathlib import Path

import networkx as nx
import numpy as np
import scipy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from models import enumerate_small, solve


def graph_data(graph, seed):
    g = nx.convert_node_labels_to_integers(graph, ordering="sorted")
    edges = sorted(tuple(sorted(e)) for e in g.edges)
    missing = sorted(set(combinations(range(len(g)), 2)) - set(edges))
    random.Random(seed).shuffle(missing)
    return len(g), edges, missing


def designs(suite, full):
    """Return family, instance ID, graph, candidate seed, and candidate size targets."""
    if suite == "validate":
        for i, g in enumerate(nx.graph_atlas_g()):
            if 1 <= len(g) <= (5 if full else 3):
                yield "atlas", f"atlas{i}", g, 3100+i, ["all", "half"]
        for name, g in [("twoP3", nx.disjoint_union(nx.path_graph(3), nx.path_graph(3))),
                        ("star4", nx.star_graph(4)), ("star6", nx.star_graph(6))]:
            yield "examples", name, g, 802, ["all", "half"]
    elif suite == "cost":
        for n in ([6, 8, 10, 12, 16, 20, 32] if full else [6, 8]):
            for name, g in [("path", nx.path_graph(n)), ("cycle", nx.cycle_graph(n)),
                            ("prism", nx.circular_ladder_graph(n//2))]:
                yield name, f"{name}{n}", g, n, ["all"]
            # Use n+1 to obtain an even number of leaves for the exact theorem.
            yield "star", f"star{n}", nx.star_graph(n), n, ["all"]
            for i in range(5 if full else 1):
                seed = 42000+100*n+i
                # Uniform labeled tree from a uniformly sampled Pruefer sequence.
                rng = random.Random(seed)
                g = nx.from_prufer_sequence([rng.randrange(n) for _ in range(n-2)])
                yield "tree", f"tree{n}s{seed}", g, seed, ["all"]
                gs = seed
                while True:
                    g = nx.random_regular_graph(3, n, seed=gs)
                    if nx.is_connected(g):
                        break
                    gs += 100000
                yield "cubic", f"cubic{n}s{gs}", g, gs, ["all"]
            # Same-order trees for direct comparison with the (n+1)-vertex star.
            for i in range(5 if full else 1):
                seed = 52000+100*n+i
                rng = random.Random(seed)
                g = nx.from_prufer_sequence([rng.randrange(n+1) for _ in range(n-1)])
                yield "tree", f"tree{n+1}s{seed}", g, seed, ["all"]
    else:
        for n in ([10, 16, 24, 32] if full else [8]):
            for i in range(3 if full else 1):
                seed = 61000+100*n+i
                rng = random.Random(seed)
                g = nx.from_prufer_sequence([rng.randrange(n) for _ in range(n-2)])
                yield "tree", f"tree{n}s{seed}", g, seed, ([5, 10, 20, 40, 100] if full else [3, 8])


def store(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def csv_output(path, data):
    if not data:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def cost_report(out, jobs):
    curves = {}
    for j in jobs:
        curves.setdefault(j["id"], {})[j["budget"]] = j
    rows = []
    for curve in curves.values():
        nominal = curve[0]["models"][0]
        first = None
        prefix_flat = True
        previous = None
        for b, j in sorted(curve.items()):
            r = j["models"][0]
            exact = r["status"] == nominal["status"] == "optimal"
            delta = r["objective"]-nominal["objective"] if exact else None
            if exact:
                if previous is not None and r["objective"] < previous:
                    raise AssertionError(("nonmonotone optimum", j["id"], b))
                previous = r["objective"]
            if prefix_flat and exact and delta > 0:
                first = b
            prefix_flat = prefix_flat and exact and delta == 0
            rows.append(dict(instance=j["id"], family=j["family"], n=j["n"], budget=b,
                             status=r["status"], optimum=r["objective"] if exact else None,
                             delta=delta))
        assessment = str(first) if first is not None else (
            f">{max(curve)}" if prefix_flat else "undetermined")
        for row in rows[-len(curve):]:
            row["first_increase"] = assessment
    csv_output(out/"cost_by_graph.csv", rows)
    grouped = {}
    for row in rows:
        grouped.setdefault((row["family"], row["budget"]), []).append(row)
    summary = []
    for (family,b), entries in sorted(grouped.items()):
        deltas = [r["delta"] for r in entries if r["delta"] is not None]
        summary.append(dict(family=family, budget=b, attempted=len(entries), certified=len(deltas),
                            positive=sum(d>0 for d in deltas),
                            mean_delta=float(np.mean(deltas)) if deltas else None))
    csv_output(out/"cost_summary.csv", summary)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 5))
    for family in sorted({r["family"] for r in summary}):
        points = [r for r in summary if r["family"] == family]
        ax.plot([r["budget"] for r in points],
                [np.nan if r["mean_delta"] is None else r["mean_delta"] for r in points],
                marker="o", label=family)
    ax.set(xlabel="Edge-addition budget", ylabel="Mean certified additive cost",
           xticks=sorted({r["budget"] for r in summary}))
    ax.legend()
    fig.tight_layout()
    fig.savefig(out/"cost_by_budget.pdf")
    plt.close(fig)


def reports(out, suite, jobs):
    flat = []
    for j in jobs:
        for r in j["models"]:
            row = {k:j[k] for k in ("id","family","n","q","budget")}
            row.update({k:r[k] for k in ("method","status","objective","bound","variables",
                                         "planned_rows","rows","nnz","scenarios","build_s","solve_s")})
            row["oracle_optimum"] = j.get("oracle",{}).get("objective")
            flat.append(row)
    csv_output(out/"runs.csv", flat)
    if suite == "cost":
        cost_report(out, jobs)
        return
    grouped = {}
    for row in flat:
        key = ((row["n"], row["budget"], row["method"]) if suite == "validate" else
               (row["q"], row["budget"], row["method"]))
        grouped.setdefault(key, []).append(row)
    summary = []
    for (size, b, m), group in sorted(grouped.items()):
        built = [r for r in group if r["rows"] is not None]
        solved = [r for r in group if r["status"]=="optimal"]
        summary.append({("n" if suite=="validate" else "q"):size, "budget":b, "method":m,
                        "attempted":len(group), "built":len(built), "optimal":len(solved),
                        "row_limit":sum(r["status"]=="row_limit" for r in group),
                        "build_timeout":sum(r["status"]=="build_timeout" for r in group),
                        "solve_limit":sum(r["status"]=="limit" for r in group),
                        "mean_build_s_completed":float(np.mean([r["build_s"] for r in built])) if built else None,
                        "mean_solve_s_optimal":float(np.mean([r["solve_s"] for r in solved])) if solved else None})
    csv_output(out/"summary.csv", summary)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("suite", choices=["validate","cost","scale"])
    p.add_argument("--profile", choices=["smoke","full"], default="smoke")
    p.add_argument("--seconds", type=float, default=60, help="model build plus solver budget per formulation")
    p.add_argument("--max-rows", type=int, default=50000)
    p.add_argument("--out", type=Path, default=HERE/"results")
    args = p.parse_args()
    if args.seconds <= 0 or not np.isfinite(args.seconds) or args.max_rows < 1:
        p.error("seconds and max-rows must be positive and finite")
    source = hashlib.sha256()
    for file in (Path(__file__), HERE/"models.py", HERE.parent/"check_small_graphs.py"):
        source.update(file.read_bytes())
    config = dict(suite=args.suite, profile=args.profile, seconds=args.seconds,
                  max_rows=args.max_rows, python=sys.version, scipy=scipy.__version__,
                  networkx=nx.__version__, numpy=np.__version__, host=platform.node(),
                  platform=platform.platform(), threads=1, solver="SciPy bundled HiGHS",
                  solver_seed=0, source_sha256=source.hexdigest())
    signature = hashlib.sha256(json.dumps(config,sort_keys=True).encode()).hexdigest()[:12]
    out = args.out / f"{args.suite}-{args.profile}-{signature}"
    store(out/"protocol.json", config)
    jobs = []
    budgets = range(3 if args.suite=="validate" else 4)
    for family, name, graph, seed, sizes in designs(args.suite,args.profile=="full"):
        n, edges, missing = graph_data(graph, seed)
        seen = set()
        for size in sizes:
            q = len(missing) if size=="all" else (len(missing)//2 if size=="half" else min(size,len(missing)))
            if q in seen:
                continue
            seen.add(q)
            candidates = sorted(missing[:q])
            instance = f"{name}-q{q}"
            for b in budgets:
                path = out/"jobs"/f"{instance}-b{b}.json"
                if path.exists():
                    jobs.append(json.loads(path.read_text(encoding="utf-8")))
                    continue
                job = dict(id=instance, family=family, n=n, q=q, budget=b, seed=seed,
                           edges=edges, candidates=candidates, models=[])
                methods = ["compact"] if args.suite=="cost" else ["compact","explicit"]
                if (b+seed)%2:
                    methods.reverse()
                if args.suite=="validate":
                    job["oracle"] = enumerate_small(n, edges, candidates, b)
                optima = set()
                if "oracle" in job:
                    optima.add(job["oracle"]["objective"])
                if family=="star" and q == len(missing):
                    optima.add(1 if b < 2 else n-2)
                if family=="prism" and b==0:
                    m = n//2
                    optima.add(m + (0 if m%2==0 else 1 if m%4==3 else 2))
                for method in methods:
                    r = solve(n, edges, candidates, b, method, args.seconds, args.max_rows, 0)
                    job["models"].append(r)
                    if r["status"]=="optimal":
                        optima.add(r["objective"])
                    if args.suite=="validate" and r["labels"] is not None:
                        from models import scenarios, neighborhoods, feasible
                        for extra in scenarios(candidates,b):
                            if not feasible(r["labels"],neighborhoods(n,edges+list(extra))):
                                raise AssertionError(("invalid solver labeling",instance,b,extra))
                if len(optima)>1:
                    raise AssertionError(("optimization mismatch",instance,b,optima))
                store(path,job)
                jobs.append(job)
        print(f"{args.suite}: {name} ({len(jobs)} configurations)", flush=True)
    reports(out,args.suite,jobs)
    print(out)


if __name__=="__main__":
    main()
