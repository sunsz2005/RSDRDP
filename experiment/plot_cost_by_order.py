"""Reproduce the budget-two manuscript figure from certified full-batch results."""
import csv
import json
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--ijcse", action="store_true", help="Render the IJCSE version with nested markers.")
ijcse = parser.parse_args().ijcse
with (root/"results/cost-full-d3f43df1d90d/cost_by_graph.csv").open() as source:
    rows = list(csv.DictReader(source))
fig, ax = plt.subplots(figsize=(6.1, 3.2), layout="constrained")
for family, name, style in [("star", "Even-leaf stars", "s-"),
                            ("path", "Paths", "o--"), ("cycle", "Cycles", "^:")]:
    points = sorted((int(r["n"]), int(r["delta"])) for r in rows
                    if r["family"] == family and r["budget"] == "2" and r["status"] == "optimal")
    assert len(points) == 7
    size = {"path": 10, "cycle": 4.5, "star": 6}[family] if ijcse else 6
    ax.plot(*zip(*points), style, label=name, markersize=size,
            markerfacecolor="none" if family == "path" else "auto")
extra = []
for n in (24, 27, 30):
    pair = [json.loads((root / "results/cycles-and-local/jobs" / f"C{n}-b{b}.json").read_text())
            for b in (0, 2)]
    assert all(r["status"] == "optimal" and r["objective"] == r["bound"] for r in pair)
    extra.append((n, pair[1]["objective"] - pair[0]["objective"]))
ax.plot(*zip(*extra), "D", markerfacecolor="none", label="Additional cycles")
ax.set(xlabel="Number of vertices", ylabel="Additive cost at budget two", ylim=(-1, 32))
ax.legend(frameon=False)
ax.spines[["right","top"]].set_visible(False)
destination = root.parent/"RSDRDP_IJCSE" if ijcse else root.parent
fig.savefig(destination/"cost_by_order.pdf", metadata={"CreationDate": None})
