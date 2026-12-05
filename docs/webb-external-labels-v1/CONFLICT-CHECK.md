# Detect contradictory training labels before counting classes

December 4, 2026, 8:30 p.m. PST. This is a structural data-integrity change, not a lens detector or a scientific result.

The previous gate could count two accepted records with opposite labels for one physical system in a single split, or accept the very same image bytes under opposite labels. The split leakage checks already caught cross-split reuse, but not these cases. The [updated gate](external_label_gate.py) detects both contradictions and removes all implicated systems from the accepted class counts. Repeated images with the same label for a single system still count as one system.

| Check | Original | Patched |
| --- | --- | --- |
| Ten unit tests, including two contradictory-label fixtures | 8 passed, 2 failed as expected | 10 passed |
| Exact 84-row, COWLS-backed manifest | 10 train positives, no train negatives or test labels | Same; gate still exits 2 |

The [rerun receipt](staged-v0.3-conflict-gate.json) fixes the manifest and registry hashes. There were no current conflicts in the live data. All 74 null records remain null. All 84 are current COSMOS train-side; 74 lack physical-system keys, so a future split still needs source and footprint checks. No model fit or scoring was done.

Reproduce the tests from this directory with `python -m unittest -v test_external_label_gate`. The patched gate and test file SHA-256 values are `4e485a8b61a2e7372b66ac4a91cc7bca21a36c87b624d961f28f34774b551ffb` and `96f5c6fdae5f562552e7923252f4357d96cbbb2bc997bfa72faabaa15be115ab`. The [previous gate](https://github.com/junovhs/gravscope/blob/29289b91f702f712e8a7056c85b889d84dfd8981/docs/webb-external-labels-v1/external_label_gate.py) has SHA-256 `f52f5a2e57f502b41e5cf8e55ac55965d58393a4f061e2ee92fe0c613559526c`.

The same-cache Linux archive continuation still reports in progress. No new checkpoint byte count or final archive checksum was available.
