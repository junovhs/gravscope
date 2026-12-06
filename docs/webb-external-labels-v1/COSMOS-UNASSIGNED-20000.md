# 20,000 reproducible, unassigned COSMOS Webb inputs

**Verified December 6, 2026, at 11:37 a.m. PST.** This is a new unlabeled engineering cohort, not Dima’s historical active-learning sample, not a verified non-lens set, and not an admitted training split. It preserves the original author RGB bytes without re-rendering. No cutout was visually evaluated for science.

| Step | Count |
|---|---:|
| Exact release metadata rows | 614,015 |
| Not in the declared COSMOS catalogue/program scope | 314,449 |
| Exact-name exclusions in that scope | 90 |
| Additional centers within 30″ of a pinned author, staged-pack or COWLS position | 21,541 |
| Eligible center records before drawing | 277,935 |
| Selected and verified (ZIP CRC, PNG structure, full 224×224 RGB decode and SHA-256) | 20,000 |
| Distinct exact image hashes | 20,000 |
| New scientific labels / split assignments | 0 / 0 |

The draw restricts inputs to COSMOS catalogue, JWST program 01727, RA 149–151°, Dec +1–+3°. The box is a sanity guard, not a demonstrated survey footprint. The draw uses SHA-256 order with the fixed seed in the receipt and skips centers within 1″ of a previously selected center (173 skipped before hitting the quota). Reversing input order produced the same selection. The result spans 89 different filename-derived parent stems. Stems are not verified per-band parent products. The coordinate buffers protect listed anchors, not every physical system or full cutout overlap. Other fields were not sampled or decoded by this preparation.

Homebox verified 2,047 pinned blocks in the already-cached archive. PNG bytes represented in the manifest sum to 1,343,093,440. No new whole-archive transfer or uploaded image copies. The output is a compact per-image index with exact filenames, coordinates, archive offsets, content hashes and empty label/split fields. Full native overlap, test exclusions, ground truth and representation checks are still required before using it in training.

- [Machine-readable receipt](cosmos-unassigned-20000.json), SHA-256 `51d8de62107b0167edcc2529c04162c2aae8ad203c200cafd640d2ada4d3737f`.
- CSV SHA-256 `4c29a4c8652e15a97522a0af3d31e8f4f6b59242e465dcb7f49f1cfe7bf5f3e1`; deterministic gzip SHA-256 `5c7ac9ceceb702984352f88c0b8a516b2ee66464d68c4c349e9ba593ce823560` (1,796,888 bytes).
- Reproduce from [the cohort builder](cosmos-pool/prepare_cosmos_pool.py) and its colocated pinned constraints and reader. It requires Python, `pyarrow==20.0.0`, `pillow==11.3.0`, the already-verified official archive, and the [pinned block manifest receipt](../webb-author-intake-2130/archive-shared-stream.md). It does not load or fit any model.

**Unchanged:** 10 documented training positives, zero verified training negatives, zero independently labeled final test examples. Neither model training nor full-release scoring was run.
