# Gravscope corpus packing gate, 8:30 a.m. PST

The exact v0.2 Staging Pack contains 84 authentic author PNGs (5,853,175 bytes), all restricted to the COSMOS/Web/PRIMER-COSMOS training side: 10 model-backed source positives, 26 provisional nominal comparisons, 2 provisional hard comparisons, 46 unlabeled. SHA-256, ZIP CRC32, file length, decoded 224×224 RGB and unique image hashes were reverified on all 84 persisted bytes. Their cohort label and binary label are separate: only model-backed positives have binary label 1. No numerically encoded negative labels were manufactured. Nonselected raw rows remain in the source manifests and were not admitted or silently dropped from active sums.

The packing pass is a staging pass only. The production fit gate failed closed with exit 3: no verified angular extents, no complete validated per-image parent products, provisional comparison labels, and no admitted independent positive/nominal test cases. Unlabeled rows participate in train-side split and overlap auditing. The positive aliases remain grouped, including confirmed row 38. Proxy half-diagonals in screening/QA are not certified image footprints. Filename-derived observation associations are retained as hints only. Unknown physical system identities remain null, not fabricated source IDs. Fixing CLI semantics prevents an empty, raw, or ineffective manifest from exiting as a geometry pass.

Descriptive border-only RGB pixels differ: in the 36-pixel outer frame, median per-image neighbor delta grouped across nine COWLS-lineage positives was 2.667 ADU, versus 1.333 for the 26 ordinary and 2 hard comparison images, and 1.000 for the 46 unlabeled. Nine of ten positives are COWLS-jwst-17 lineage, while no comparison/unlabeled images are. Astronomical field differences, object scale, noise, PSF and normalization are all plausible confounders; this is not a train/test result or causation claim. Same-parent native renders for each role are the most informative next audit.

## Reproduce

Copy the pinned v0.2 field and system policy CSVs next to the patched verify_split.py. The command below verifies all bytes and generates the exact canonical JSONL before rejecting fit mode. Remove --require-fit-ready only for receipt staging, never for model fitting. Paths below reflect the checkpoint workspace staging names; for reproduction outside it, point to reconstructed archives using the source dataset card.

```sh
python -B canonical_pack.py \
 --positive /path/to/positive-per-image.csv \
 --comparison /path/to/comparison-manifest.csv \
 --unlabeled /path/to/unlabeled-reviewed.json \
 --positive-zip /path/to/train-positive-exact-pngs.zip \
 --comparison-dir /path/to/exact-comparison-pngs \
 --unlabeled-dir /path/to/exact-unlabeled-pngs \
 --policy-dir /path/to/this-directory \
 --manifest canonical-v02.jsonl --report fit-gate.json --require-fit-ready
```

Expected manifest SHA-256: `c47e0892d6166b8f2316d0e6b01e4eefc1bdf92ef693f6f1e068a564a765d9c6`. Output paths must not exist; the writer does not overwrite old artifacts. Run `python -B -m unittest -v test_corpus_packing.py` (set `GRAVSCOPE_RAW_POSITIVE_CSV` for the extra exact raw CSV nonzero test). Eleven gate tests passed; these include a usable synthetic fixture and explicit failure on empty/raw manifests and an unlabeled train vs held-out footprint overlap. Reproduce the edge-only audit with `python -B lineage_edge_check.py canonical-v02.jsonl /path/to/train-positive-exact-pngs.zip /path/to/exact-comparison-pngs /path/to/exact-unlabeled-pngs`.
