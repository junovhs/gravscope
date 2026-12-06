# Full public Euclid-to-Webb catalogue join

Matched every one of **26,662 Euclid ECLIPSE DR1 expert-graded objects** against all **614,015 released Webb cutout centers** from Dima et al. Both release files matched their pinned SHA-256 hashes. This is a coordinate-metadata join, not detector scoring or an imaging-overlap claim.

| ECLIPSE expert grade | Rows | Closest Webb center | Matches within 60″ |
| --- | ---: | ---: | ---: |
| A | 6,073 | 6139.06″ | 0 |
| B | 8,999 | 6874.22″ | 0 |
| C | 9,010 | 5759.93″ | 0 |
| X | 2,580 | 5958.72″ | 0 |

There were no associations within **1″, 5″, 10″ or 60″**, including none for the **2,580 grade-X rows**. The nearest X center is about **1.655°** away. The [spectroscopically associated ring and companion](https://arxiv.org/html/2611.15883v1#A3) mentioned separately in Appendix C are not a close match to a released Webb center either. This rules out using these Euclid rows as direct counterpart labels for the specific released Webb catalogue, not the existence of JWST observations outside that release. The ECLIPSE search excluded the Euclid deep fields, per its [data selection](https://arxiv.org/html/2611.15883v1#S2).

**Label caveat:** ECLIPSE grades reflect expert assessments of Euclid images, not binary ground truth on Webb images. Even a coordinate association would require separately verifying the image content and label scope. No images opened, labels added, model trained, or pixels scored.

## Reproduce

Inputs are the published [Euclid object catalogue](https://zenodo.org/records/19654904/files/ECLIPSE_object_catalogue.zip) and [Webb metadata](https://zenodo.org/records/19147582/files/all_cutouts_df.parquet). Run [the reproducer](eclipse_dima_catalogue_join.py) from an empty output directory using NumPy, SciPy and PyArrow. It calculates great-circle separations from unit vectors and verifies the neighbor lookup on exact matches and at the right ascension wrap. The [receipt](eclipse-dima-catalogue-join.json) includes the full cutoff grid, closest rows, exact inputs and hashes.
