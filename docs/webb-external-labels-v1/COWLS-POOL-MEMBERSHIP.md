# Full COWLS catalogue buffer audit of the unassigned COSMOS cohort

The original [20,000-image engineering cohort](COSMOS-UNASSIGNED-20000.md) was built with a 30″ buffer around 170 specified source rows. That was not a buffer around the entire COWLS catalogue. This audit reopens the checksum-pinned **index**, not the images, and tests all 440 corrected COWLS source-code positions.

| Maximum center separation | Distinct cohort files | Distinct COWLS codes | File–code pairs |
|---:|---:|---:|---:|
| 3″ | 41 | 36 | 42 |
| 5″ | 103 | 81 | 104 |
| 10″ | 357 | 165 | 367 |
| 30″ | 2,824 | 211 | 3,182 |

A proposed 30″ screen would flag 2,824 of 20,000 rows (14.12%), leaving 17,176 outside **this one screen**. Nothing was removed or reassigned. Neither side of the screen proves physical identity, that native footprints overlap, that a file is a lens or non-lens, or that remaining files are independent. The 30″ radius reproduces the cohort builder's original engineering rule, not a measured image footprint or science threshold.

## The original buffer still passes

A separate replay fetched the exact three inputs used by the cohort builder: 69 Dima catalogue rows, 84 staged rows, and 17 COWLS training-figure references (160 distinct position pairs across the three inputs). None of the 20,000 files is within 30″ of any original anchor. An independent Cartesian-vector calculation recovered the same full-COWLS file–code sets at all four radii, with a maximum separation difference of `1.05 × 10⁻¹⁰″`. The expanded count is a difference in catalogue scope, not a failure of the old exclusion code.

## Follow-through on the four-band COWLS reuse result

- For `COSJ095955+015522` and `COSJ095955+015520`, the earlier [native FITS receipt](COWLS-BALLOT-PROVENANCE.md) demonstrated exact native sample reuse. **0 of 5 shared Dima neighbors, and 0 of 8 distinct Dima files in the two 3″ neighborhoods combined,** occur in the cohort. The pool contains 270 files with the same filename-derived stem `jw01727-o132_t072`; same stem alone does not establish native overlap. The shared COWLS native planes still cannot be treated as independent.
- For the closer pair `COSJ095952+020314` and `COSJ095952+020313`, **1 of 4 shared Dima neighbors**, row `513234`, is present. The earlier exact-native test could not determine whether the two COWLS images overlap. Record the coordinate dependency for split investigation, not a physical-source merge.
- Among 424 [pinned PASSAGE-to-Dima edges](https://github.com/junovhs/gravscope/blob/b218af00f32cdb3d8256537a3e2e4611f61d7d61/docs/webb-external-labels-v1/passage-source-identity/edges.json), none is the nearest Dima file to any COWLS code. One, row `409598` (PASSAGE 2024), appears within 3″ of any COWLS code: 2.131990″ from `COSJ100039+020305`. It is not in the cohort. A nearby spectrum does not identify a COWLS component.

## Reproduction

- [Exact membership and counts](cowls-pool-membership/summary.json), [index auditor](cowls-pool-membership/cowls_pool_membership.py).
- [Original selection code and cohort hashes](COSMOS-UNASSIGNED-20000.md) and [440 corrected COWLS coordinates](cowls-ballot-audit/coordinate_rows.json). The exact-name join on the 831 distinct released files in the COWLS 3″ lists found the same 41 cohort files as the independent coordinate calculation.
- [Independent replay code](cowls-pool-membership/cowls_anchor_replay.py) and [replay result](cowls-pool-membership/anchor-replay.json). It takes the same cohort gzip, the first audit's `radius_edges.json`, and a new output directory. Its unapplied 2,824-file flag manifest has SHA-256 `99f8dd639819ab27be6fb17a97a13d02b9e1c9a879685daebb64cef978474822`.
- Every input has a pinned content hash. The full per-radius edge export SHA-256 is `318f51d380bb020979b96d72683d497e3d71fc88495b329c9f87663ff78cc880`. Run the auditor with the pinned cohort gzip and a new output directory.

**Release gate unchanged:** 10 documented training positives, zero verified training negatives, zero independently labeled final test examples. No images or spectra opened, labels changed, splits applied, model fitted, full release scored, or new lens confirmed.
