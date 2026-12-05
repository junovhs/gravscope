# HSC optical inspection grades versus released Webb cutout centers

**Checkpoint: December 4, 2026, 10:30 p.m. PST. No labels admitted.**

The [HOLISMOKES XVI paper, §4.2](https://arxiv.org/html/2503.07733#S4.SS2) defines individual grade zero as a non-lens visual judgment. [Table 2](https://doi.org/10.26093/cds/vizier.36990350) publishes the average visual grade `G` and the number of inspectors. Its 14,152 entries include 9,921 with `G=0`, of which 992 have at least four inspectors. The four-inspector subset is an audit stratum, not a training admission policy.

I joined these HSC centers to **614,015** catalogued [Webb archive](https://doi.org/10.5281/zenodo.19147582) cutout centers in three-dimensional unit-sphere coordinates. A separate declination-window/haversine calculation reproduced the matched-center, multiple-neighbor and distinct-Webb counts for all ten cohort/radius combinations.

| Radius | HSC grade-zero centers matched | Distinct Webb centers | Grade zero with ≥4 inspectors matched |
| --- | ---: | ---: | ---: |
| 0.25″ | 2 | 2 | 0 |
| 0.5″ | 2 | 2 | 0 |
| 1″ | 2 | 3 | 0 |
| 2″ | 2 | 5 | 0 |
| 5″ | 2 | 18 | 0 |

Both close matches are in COSMOS, at 0.04574″ and 0.12005″, with **two** HSC inspectors each. Increasing the radius adds neighboring Webb centers, not new HSC centers. The nearest pair among grade-zero rows with at least four inspectors is 3,034.18″ apart. An optical vote is not an adjudication of the Webb infrared image. This join does not establish matching renderings, survey footprint coverage, physical negatives or test independence.

## Reproduce

1. Retrieve [HSC Table 2 TSV](https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FA%2BA%2F699%2FA350%2Ftable2&-out.max=unlimited) and `all_cutouts_df.parquet` from the [Webb release](https://doi.org/10.5281/zenodo.19147582).
2. With NumPy, SciPy and PyArrow, run `python join_hsc_webb.py table2.tsv all_cutouts_df.parquet`.
3. Compare [the JSON receipt](hsc-webb-overlap.json). The raw TSV SHA-256 can change when VizieR regenerates header timestamps; the script pins the normalized data-row hash and exact Webb Parquet hash.

**Training:** unchanged at 10 admitted train positives, zero verified train negatives, zero independently labeled test examples. No model fit or scores. The complete Webb archive remains checksum-verified; this check used only its public coordinate metadata.
