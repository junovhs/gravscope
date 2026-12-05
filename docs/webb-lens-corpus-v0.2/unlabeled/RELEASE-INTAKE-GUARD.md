# Pinned release constraints for new author-metadata draws

12:30 p.m. PST, December 5, 2026.

The coordinate-only exclusion option on the unlabeled sampler did not understand the archive ledger and could silently ignore it. `freeze_unlabeled.py` now requires a separate `--intake-ledger` pointing to the [exact Zenodo release ledger](../../webb-author-intake-2130/archive-intake-constraints.json). The sampler verifies the ledger digest, handoff digest, exact cutout-metadata digest and one metadata match for each of the 19 known names. Passing the ledger via `--exclusions` is rejected.

The malformed file is removed before candidate selection. The sampler retains its original deterministic ordering and coordinate guards, counts at most one eligible representative per duplicate group toward the requested quota, and records both original aliases and the common SHA-256 without changing either source name. A spacing-rejected alias does not reserve its group. Unfilled quota is reported rather than padded with duplicates. The archive inventory's supplied fields cannot overwrite selection provenance.

```text
python3 freeze_unlabeled.py HANDOFF.zip ZIP_MEMBERS.jsonl NEW_MANIFEST.json --intake-ledger ../../webb-author-intake-2130/archive-intake-constraints.json --count 64
python3 -m unittest -v test_archive_intake_guard.py
```

**Tested:** Five fixture tests against the actual pinned ledger pass: all exact names, malformed/duplicate rows and a near-match filename, spacing rejection, tampered ledger, and an empty draw with a recorded shortfall. The integrated sampler compiles; it has not run against the full catalogue with its separate required input inventory. Previous frozen manifests are unchanged.

This guards exact duplicate identity within a new draw. Multiple draws or splits still need to carry forward the group identity and pass the corpus-wide checks. Inventory offsets still need verification against the original archive bytes before use. No new sample, assets, labels, training or scores were produced.
