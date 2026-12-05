# Exact image bytes must not count as multiple physical systems

11:30 a.m. PST, December 5, 2026.

The standalone external evidence gate already rejected conflicting labels for the same digest and exact images used in separate splits. It could still accept two evidence-backed rows in the same split with identical bytes and the same label but different physical-system IDs, inflating the count of independently labeled systems.

The revised gate reports `image_digest_multiple_physical_system_ids` and suppresses counts from the implicated systems, including their other renders. It does not merge identities or change science labels. Two independently hashed system inputs still count separately; two alias rows with the same hash and confirmed system ID count once in this gate. The canonical pack's existing, stricter unique-digest check is unchanged.

- **Before:** 12 of 13 unit tests passed. The targeted same-label alias fixture failed: the old gate let the conflicting identities through.
- **After:** 13 of 13 passed. The related fixtures cover valid distinct digests and same-system aliases, and the unrelated test split remains intact.
- **Existing corpus:** 84 manifest rows, 84 distinct image hashes, all assigned to train. Zero match the [source exclusion or duplicate groups](../webb-author-intake-2130/archive-intake-constraints.json) by canonical, archive or local basename or exact hash. No assets or labels were changed.

[Gate](external_label_gate.py) · [Tests](test_external_label_gate.py) · [Counts](exact-image-system-identity-result.json). This is a structural evidence check, not an end-to-end archive intake guard. Apply the release-specific exclusion and choose one duplicate representative before any future bulk sampling or re-encoding. Training remains blocked on zero verified training negatives and zero independently labeled test examples.
