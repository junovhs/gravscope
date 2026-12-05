# Verified the complete published Webb image archive

At **8:55 p.m. PST on December 4, 2026**, the Linux staging run finished verifying all four downloaded release inputs against the [public Zenodo record](https://zenodo.org/records/19147582). The [sanitized completion receipt](archive-staging-verified.json) reports the official MD5 and a computed SHA-256 for each file.

- `training_images.zip`: 40,792,004,415 bytes, official MD5 `4c43d1b50c308eb9ff18a00882977ffa`, computed SHA-256 `1433fc5ce2c9c6a30a3fa728fb4f9e93aea3b44c30b0b8799741be3a6a61eb4d`.
- Central directory: 614,030 total entries, 614,029 PNGs, one directory. The [published membership audit](archive-table-join.json) separates the 614,015 catalogue images from 14 extra ZIP members.
- **Zero files extracted by the staging job. No model trained, no full-dataset scoring.** The [current label gate](../webb-external-labels-v1/staged-v0.3-conflict-gate.json) still reports ten accepted training positives, zero verified training negatives and no independently labeled test examples. None of the unlabeled images was relabeled.

The original transfer reached its job limit; the continuation completed without a new full download. No additional transfer is needed for this milestone.
