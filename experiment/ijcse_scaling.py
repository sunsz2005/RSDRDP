"""Reproduce the IJCSE paired time comparison from the archived scaling runs."""
import argparse
import csv
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--results-root", type=Path, default=root / "results")
parser.add_argument("--local-batch", default="cycles-and-local")
args = parser.parse_args()
with (args.results_root / args.local_batch / "scale.csv").open(newline="") as file:
    rows = list(csv.DictReader(file))
assert len(rows) == len({(r["instance"], r["budget"]) for r in rows}) == 228
assert all(r["status"] == "optimal" for r in rows)


def time_ratio(row):
    def elapsed(method):
        return float(row[method + "_build"]) + float(row[method + "_solve"])
    return elapsed("local") / elapsed("compact")


table = []
for budget in ("1", "2", "3"):
    entry = [budget]
    for fewer in (True, False):
        group = [r for r in rows if r["budget"] == budget and
                 (int(r["local_rows"]) <= int(r["compact_rows"])) == fewer]
        ratios = [time_ratio(r) for r in group]
        entry.extend([str(len(group)), str(sum(x > 1 for x in ratios)), f"{median(ratios):.2f}"])
    table.append(" & ".join(entry) + chr(92)*2)
target = root.parent / "RSDRDP_IJCSE/tables/paired_time.tex"
target.write_text("\n".join(table) + "\n", encoding="ascii")

by_tree = {}
for r in rows:
    if r["budget"] == "3":
        tree, q = r["instance"].rsplit("-q", 1)
        by_tree.setdefault(tree, {})[int(q)] = r
matched = [g for g in by_tree.values() if 5 in g and 100 in g]
for q in (5, 100):
    group = [g[q] for g in matched]
    print(q, len(group), median(time_ratio(r) for r in group),
          median(int(r["local_rows"])/int(r["compact_rows"]) for r in group))
