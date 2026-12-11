"""Repeat the archived nine-tree comparison at budget three with the release sources."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
from statistics import median

import scipy
from run import HERE, solve

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("output", type=Path, help="New JSON record for this run")
out = parser.parse_args().output
if out.exists():
    parser.error("Choose a new output file to preserve previous timings.")
jobs = HERE / "results/scale-full-5445b24cccb8/jobs"
rows = []
for index, large in enumerate(sorted(jobs.glob("*-q100-b3.json"))):
    for q in (5, 100):
        case = json.loads(large.with_name(large.name.replace("q100", f"q{q}")).read_text())
        methods = ["compact", "local"]
        if (index + (q == 100)) % 2:
            methods.reverse()
        records = {}
        optimum = next(m["objective"] for m in case["models"] if m["method"] == "compact")
        for method in methods:
            result = solve(case["n"], case["edges"], case["candidates"], 3, method, 60, 50000, 0)
            if result["status"] != "optimal" or result["objective"] != optimum:
                raise RuntimeError((case["id"], method, result))
            records[method] = result
        times = {key: m["build_s"] + m["solve_s"] for key, m in records.items()}
        rows.append(dict(instance=case["id"], q=q, models=records, ratio=times["local"]/times["compact"]))
assert len(rows) == 18
sources = [HERE/"run.py", HERE/"models.py", HERE.parent/"check_small_graphs.py"]
record = dict(source_sha256=hashlib.sha256(b"".join(p.read_bytes() for p in sources)).hexdigest(),
              python=platform.python_version(), scipy=scipy.__version__, platform=platform.platform(),
              budget=3, threads=1, seed=0, seconds=60, row_limit=50000, rows=rows,
              medians={q:median(r["ratio"] for r in rows if r["q"]==q) for q in (5,100)})
out.write_text(json.dumps(record, indent=2))
print(record["source_sha256"], record["medians"])
