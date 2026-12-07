# Webb production scoring v1

December 7, 2026, Pacific time. This phase uses a **catalog-excluded background class**, not a set of spectroscopically confirmed non-lenses. Review sheets are a workload prioritization tool, not a lens or scientific-anomaly verdict.

## Verified training intake

- All 20,000 original [verified COSMOS cutouts](../webb-external-labels-v1/COSMOS-UNASSIGNED-20000.md) were screened by metadata. The pinned [30″ COWLS buffer](../webb-external-labels-v1/COWLS-POOL-MEMBERSHIP.md), five exact prior-exposure hashes and expanded published anchors excluded **3,102 distinct inputs**, leaving **16,898**. Anchor sources are corrected COWLS, Dima release and paper, LensCat, published Abell 2744 components, and pinned historical positions. The nonmatches do not establish physical ground truth or completeness of the catalogs.
- A fixed hash order evaluated 409 proposals. Among them 10 were too close to another selected input, 74 met an elongated bright-structure veto, and five met a multiple-bright-structure veto. The screen also defines fixed saturation, black support, contrast and ring-sector checks. **320 passed**. These metrics are conservative vetoes, not classifications, and do not guarantee all arcs are removed.
- The Linux preparation froze **10 documented positive examples**, **64 background proxies**, and **256 distinct unlabeled examples**, all on training-side COSMOS sky. No images were visually classified. Each staged image is its exact 224 × 224 RGB archive PNG. The manifest SHA-256 is `565669c49baafb2871a8c833a70670d769cda257574f1adabf017db8ca292146`. Nine of the ten positives come from the archive-only COWLS image family; the backgrounds do not. A model might pick up this image-style difference.
- The fit runs unmodified [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa) once with 24 iterations, seed 26948, batch size 4, unlabeled ratio 2 and pinned ImageNet initialization. This short recipe is a baseline, not a guarantee against overfitting.

## Validation and scoring protocol

Hold the validation files physically apart from training. Verify no SHA/filename match and at least 1° from every training image before fitting. Predeclare a **top-two budget per group**. Report six fixed positive controls in previously rendered long-wave groups, and four exact-release Class A references in separate sky fields, as separate arms. Their respective comparison tracks are catalog or background proxies, not proven non-lenses. These are field-separated with respect to this fit; previous project or publisher exposure means they are **not blind**. A low recovery result makes the archive ranking exploratory rather than a claim of reliable lens retrieval. No tuning on these groups.

Score all usable rows from the pinned release on the authorized Linux runner, using only the trained checkpoint. Track the [one known header-only source file](../webb-author-intake-2130/archive-verified-members.md) separately. Keep duplicate-row scores in the raw accounting and remove exact and closely overlapping entries from the owner review queue. Screen the queue against fixed catalogs, coordinates and exact prior-use records. Generate 75 original-data cutouts, ordered by model score, for human review. Scores are not probabilities of lensing, and neither benchmark measures completeness or purity in the full archive. The fit and fixed controls completed. The first full-release scoring job was dispatched; no full-release scores or shortlist have been verified yet.

## Verified fit and validation result

- Fitted checkpoint: `b73cf127d80a2b457f047d7616cd19cf24c8c727600f4f564b7652dcf2239de5` (40,904,976 bytes, 24 recorded steps).
- All 116 preselected validation cutouts scored. Minimum center separation from any training item: 78.998°. Membership was frozen before fitting.
- **Exact-release arm: 3/4 top-two.** **Legacy long-wave arm: 1/6 top-two.** The legacy arm missed its predeclared minimum of two. The archived ranking is therefore exploratory; the same checkpoint is used without retuning.

| Arm | Reference | Rank |
|---|---|---:|
| Exact release | ABELL2744-25433 | 7/12 |
| Exact release | GOODS-S-14262 | 1/12 |
| Exact release | UDS-49028 | 1/12 |
| Exact release | UDS-50243 | 2/12 |
| Legacy long-wave | EL-GORDO | 6/12 |
| Legacy long-wave | MACS0416-ID14 | 1/10 |
| Legacy long-wave | MACS0416-ID16 | 10/10 |
| Legacy long-wave | SMACS0723SL | 9/12 |
| Legacy long-wave | SPT0418 | 10/12 |
| Legacy long-wave | SPT2147 | 12/12 |

[Exact fit receipt](fit-receipt.json). This describes performance on these small, previously exposed control sets only. It does not validate physical negative labels, scientific recall, or transfer to all rare morphology classes.
