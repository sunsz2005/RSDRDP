"""Repeat only the nonoptimal compact runs with a separate 120-second limit."""
import json
from pathlib import Path

from run import solve, store

root = Path(__file__).resolve().parent / "results"
baseline = root / "cost-full-d3f43df1d90d"
out = root / "cost-extension-120s"
protocol = json.loads((baseline / "protocol.json").read_text())
store(out / "protocol.json", dict(protocol, seconds=120, baseline=baseline.name))
for path in sorted((baseline / "jobs").glob("*.json")):
    job = json.loads(path.read_text())
    old = job["models"][0]
    if old["status"] != "limit":
        continue
    result = solve(job["n"], job["edges"], job["candidates"], job["budget"],
                   "compact", 120, protocol["max_rows"], protocol["solver_seed"])
    store(out / path.name, dict(job, models=[result], baseline_bound=old["bound"],
                                baseline_objective=old["objective"]))
    print(job["id"], result["status"], result["bound"], result["objective"], flush=True)
