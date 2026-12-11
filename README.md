# Robust signed double Roman domination under edge additions

Experiment code for *The cost of robustness in signed double Roman domination under edge additions*. The models minimise the weight of a single vertex labelling that remains feasible under every permitted set of edge additions. The code includes a compact integer programme, global and local scenario enumeration, and independent feasibility checks.

## Quick start

Use Python 3.11 in a fresh environment. From the repository root:

```sh
cd experiment
python -m pip install -r requirements.txt
python check_partial_star.py
python run.py validate --profile smoke
```

The first check compares exhaustive enumeration and three integer programming formulations on a small star. It exits silently on success. The smoke run writes its protocol, per-instance records and summaries under `experiment/results/`. Both checks generate their own graphs. Keep `check_small_graphs.py` at the repository root.

## Computational experiments

Run the commands below from `experiment/`. The solver is HiGHS as bundled with SciPy 1.11.4. Use the same environment and run timing experiments sequentially when comparing formulations.

| Experiment | Entry point |
|---|---|
| Verify small graphs against exhaustive enumeration | `python run.py validate --profile full` |
| Measure additive cost across graph families | `python run.py cost --profile full` |
| Compare compact and explicit model scaling | `python run.py scale --profile full` |
| Solve the school diary network | `python highschool.py` |
| Evaluate school duration thresholds and refine bounds | After the school run: `python ijcse_contact_duration.py` and `python refine_school_bounds.py` |
| Solve and audit the wedding network | `python ijcse_wedding.py ../wedding/temporal_edge_list.csv`, then `python ijcse_wedding_audit.py` |
| Draw the cycle labellings | `python plot_cycle_window.py` |

### Contact data

- **School.** Place [the diary network](https://sociopatterns.org/assets/data/HighSchool2013_contactdiaries_network.csv.gz) and [the sensor records](https://sociopatterns.org/assets/data/HighSchool2013_proximity_net.csv.gz) in `experiment/`, keeping their filenames. The [SocioPatterns dataset page](https://sociopatterns.org/datasets/high-school-contact-and-friendship-networks/) gives the file formats, use terms and citation.
- **Wedding.** Obtain `temporal_edge_list.csv` from the [Zenodo data record](https://doi.org/10.5281/zenodo.20430824) and place it in `wedding/`. The manuscript uses version 1.1.0. See the [time-split and audit protocol](experiment/WEDDING_PROTOCOL.md).

### Reproducing archived tables, figures and timings

The manuscript supplement `RSDRDP-reproduction.zip` provides the archived solver records. To regenerate the published exhibits, extract its `experiment/results/` subtree into this repository at the same path. Several post-processing scripts read the original batch names; new runs produce names that depend on the machine, dependencies and source fingerprint.

From `experiment/`, run `python rebuild_tables.py` and `python ijcse_scaling.py` for the tables, and `python plot_cost_by_order.py --ijcse` for the cost figure. Outputs are written under `RSDRDP_IJCSE/`. Additional scripts reproduce the extended cost solves (`extend_cost.py`), cycle and local enumeration checks (`check_cycles_and_local.py`), and the cycle boundary, diary labelling and matrix-size checks (`ijcse_additional_checks.py`). To repeat paired timings on the archived trees, run `python repeat_paired_timing.py my-paired-timing.json`.

The archived records document the original validation, cost and scaling runs. Their original source snapshot is unavailable. The code is from the release used for the paired timing repeat. A spelling correction in a comment in `run.py` changes the byte-level source fingerprint.
