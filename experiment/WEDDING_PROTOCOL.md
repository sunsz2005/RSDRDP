# Wedding contact network: replication protocol

Source: Stadlan, Kahn and Birkett (2026), Discover Networks, https://doi.org/10.1007/s44354-026-00044-z. Obtain temporal_edge_list.csv from https://doi.org/10.5281/zenodo.20430824. The node-group file is not required.

Use the published 3,520-second observation window and the reported 10-second bin-end timestamps. The first half includes the bin ending at 1,760 seconds. Fix the vertex set to IDs observed in that half. The base graph contains their distinct first-half pairs. Eligible additions are distinct pairs first observed after the midpoint with both endpoints in the fixed set. A repeated observation adds no edge. Report excluded second-half pairs separately.

From experiment/ run:

    python ijcse_wedding.py ../wedding/temporal_edge_list.csv
    python ijcse_wedding_audit.py

The default column order follows the paper (time, first ID, second ID). Inspect the header before running. For a different order use --columns followed by the three actual column names in that order. The default budget is 60 seconds per optimisation, with one HiGHS thread and seed zero, following the school experiment.

Report the vertex count, numbers of base and eligible pairs, and the bound, incumbent weight and status for budgets zero, one and two. Use only a certified optimum as an exact minimum. For the archived first-half incumbent, report the smallest number of eligible additions causing failure and a witness verified against the original feasibility rules. A null threshold denotes feasibility under every eligible subset. A feasibility test on the union of all later edges is also reported separately. Worst-case subsets need not equal a chronological prefix of the observed contacts.

The accompanying edge list and original README are redistributed under CC BY 4.0 with attribution to Joshua Z. Stadlan, Richard B. Kahn and Michelle Birkett. Data release 1.1.0 uses bin ends 10 through 3520. The output graph and aggregate counts are derived from that release. Run the scripts in a fresh extracted copy to retain the archived time-limited incumbents for comparison. The first command is time-limited and different machines can return different labels and bounds. The second command alone checks the archived labels.
