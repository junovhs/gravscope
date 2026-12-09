# Corpus v2 to v3: display elongation audit

Applied the same measurement to every tile in both run-produced sheets (75 each). This is a reproducible screen of elongated light, not a disk or lens classifier. The published v2 estimate of 40–45 edge-on disks was qualitative and is not the denominator or a target for this test.

## Procedure

Crop the original 224×224-pixel tile at x=28+252×column, y=92+281×row (zero-based). Convert RGB to display luminance (0.2126R + 0.7152G + 0.0722B) and smooth with a Gaussian of sigma 1.5 display pixels. The radius origin is (111.5,111.5). Estimate background b and spread s in 88≤r<104 pixels, using the median and max(1 display level, 1.4826×MAD), respectively. Use all weights max(luminance−b−k×s, 0) inside radius R; there is no component segmentation. Require at least 25 positive-weight pixels, a luminosity centroid within 22 pixels of the tile center, major-axis RMS at least five pixels, and positive minor variance. Compute q as sqrt(minor/major eigenvalue) of the weighted second-moment covariance about that centroid. The reporting threshold is q≤0.55.

## Sensitivity checks

| R (pixels) | k | v2 elongated / measurable | v3 elongated / measurable |
| ---: | ---: | ---: | ---: |
| 50 | 3 | 36/72 | 3/75 |
| 50 | 5 | 42/72 | 7/74 |
| 50 | 7 | 43/73 | 11/74 |
| 66 | 3 | 30/71 | 13/74 |
| 66 | 5 | 31/71 | 15/73 |
| 66 | 7 | 35/71 | 18/73 |
| 82 | 3 | 19/70 | 14/67 |
| 82 | 5 | 21/70 | 15/66 |
| 82 | 7 | 24/70 | 18/67 |

The baseline (R=66, k=5) medians were 0.5902 and 0.7409, respectively. At q thresholds 0.45, 0.50, 0.55, 0.60 and 0.65 the baseline counts were 16, 26, 31, 37, 45 in v2 and 4, 11, 15, 19, 24 in v3. Counts and fractions are descriptive, not an independent model performance or sensitivity estimate. Display stretching, point-spread function, resolution, companions and uncovered pixels can affect these measurements; a calibrated morphology fit may disagree.
