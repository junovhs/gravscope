# Webb Corpus v3: exploratory review sheet

[Open the five-page contact sheet](https://junovhs.github.io/gravscope/webb-production-v3/review/) · [Download the rank-only PDF](gravscope-contact-sheet-v3.pdf) · [Verification receipt](verification-receipt.json)

Homebox verified **614,014 scores across 150 chunks** and produced **75 new review tiles** at 5:08 p.m. PST on December 8, 2026. The source release contains 614,015 rows; one publisher PNG had no image data or end marker. The 614,014 valid rows contain 614,005 distinct image hashes. These are observed JWST cutouts in model rank order. **The sheet is not a list of lens detections, and rank is not lens probability.**

## What changed since Corpus v2?

| Matched measure | Corpus v2 | Corpus v3 |
| --- | ---: | ---: |
| ASTRODEEP filename prefix | 61/75 (81.3%) | 67/75 (89.3%) |
| Strong elongation among measurable tiles (display-axis ratio ≤0.55) | 31/71 (43.7%) | 15/73 (20.5%) |
| Median display-axis ratio among measurable tiles | 0.590 | 0.741 |
| First-page strongly elongated tiles | 9/15 total | 4/15 total |

Filename-prefix concentration **increased**. The same display-image measurement found fewer strongly elongated central sources, but it does not establish a disk classification or orientation. These are non-overlapping review queues with different exclusions, so the comparison cannot isolate training effects or measure sky-field performance. The measurement was applied to all 150 tiles; four v2 and two v3 sources were unresolved or ambiguous at the baseline settings. See the [method and sensitivity checks](comparison.md).

The selector inspected the highest-ranked 177 rows. Before taking 75, it excluded 59 coordinate-buffer matches to pinned catalogs or prior uses, 24 basename matches, four repeated sky neighborhoods, and 15 image-QC failures. None of the selected 75 repeat a release index, image hash or basename from the 225 previous selections. We also checked that none are within 30 arcseconds of those prior selections. These filters rule out specified overlaps, not all published identifications. No lens classifications are made here. Calibrated four-band follow-up is tracked separately.

## Source and reuse

Observed imagery: Dima et al., [AnomalyMatch JWST release](https://doi.org/10.5281/zenodo.19147582), CC BY 4.0. Public pages replace original sheet captions with ranks only. No edits to the cutout pixels before ordinary display compression. Numeric scores, coordinates, file identifiers and the original ranked export are withheld.
