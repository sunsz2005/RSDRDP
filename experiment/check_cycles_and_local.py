"""Verify six cycle optima and run local scenario enumeration on archived inputs."""
import json
import argparse
import hashlib
from itertools import combinations
from pathlib import Path
from statistics import median
from run import solve, store, csv_output

root = Path(__file__).resolve().parent / "results"
base = root / "scale-full-5445b24cccb8"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, default=root / "cycles-and-local",
                    help="Use a new directory to repeat all optimizations from scratch.")
out = parser.parse_args().out
protocol = json.loads((base/"protocol.json").read_text())
digest = hashlib.sha256()
for source in (Path(__file__), root.parent / "models.py", root.parent / "run.py"):
    digest.update(source.read_bytes())
prior = out / "protocol.json"
if prior.exists() and json.loads(prior.read_text()).get("source_sha256") not in (None, digest.hexdigest()):
    raise ValueError("Source changed. Specify a new directory with --out.")
store(out/"protocol.json", dict(protocol, baseline=base.name, suite="cycles-and-local",
      baseline_source_sha256=protocol["source_sha256"], source_sha256=digest.hexdigest(),
      compact_times="archived; separate batch"))


def verify(name, n, edges, candidates, b, method, optimum):
    path = out / "jobs" / (name+".json")
    if path.exists():
        result = json.loads(path.read_text())
    else:
        result = solve(n, edges, candidates, b, method, protocol["seconds"],
                       protocol["max_rows"], protocol["solver_seed"])
        store(path, result)
    if result["status"] == "optimal" and result["objective"] != optimum:
        raise AssertionError((name, result, optimum))
    return result


for n in (24,27,30):
    edges = [(i,i+1) for i in range(n-1)] + [(0,n-1)]
    candidates = sorted(set(combinations(range(n),2))-set(edges))
    for b in (0,2):
        result = verify(f"C{n}-b{b}", n, edges, candidates, b, "compact", n if b else n//3)
        print("cycle", n, b, result["status"], result["objective"], flush=True)

rows = []
for path in sorted((base/"jobs").glob("*.json")):
    job = json.loads(path.read_text())
    compact = next(r for r in job["models"] if r["method"]=="compact")
    result = verify(path.stem, job["n"], job["edges"], job["candidates"], job["budget"],
                    "local", compact["objective"])
    rows.append(dict(instance=job["id"], budget=job["budget"], status=result["status"],
                     objective=result["objective"], bound=result["bound"],
                     local_rows=result["planned_rows"], compact_rows=compact["rows"],
                     local_build=result["build_s"], compact_build=compact["build_s"],
                     local_solve=result["solve_s"], compact_solve=compact["solve_s"]))
csv_output(out/"scale.csv",rows)
for b in range(4):
    paired = [r for r in rows if r["budget"]==b and r["status"]=="optimal"]
    print(b,len(paired),[round(1000*median(r[key] for r in paired),1)
                         for key in ("compact_build","local_build","compact_solve","local_solve")])
